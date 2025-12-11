## 4. Analyse Approfondie des Codes 💻

Cette section détaille l'implémentation logicielle. Chaque script a été conçu pour résoudre une contrainte spécifique (latence, interopérabilité, expérience utilisateur).

### 4.1. Le Contrôleur Hardware (ESP32-TTGO)

**Fichier :** `servo_BLE_tof.ino`<br>
**Rôle :** Cerveau local des lunettes. Il gère les entrées (capteurs/BLE) et les sorties (Servo).

Ce code est le cœur réactif du système. Il a été conçu pour être **non-bloquant** (multitâche simulé) afin de gérer la communication Bluetooth et la lecture des capteurs simultanément.

**A. Modularité et Choix du Capteur**

L'une des forces de ce code est sa capacité à s'adapter au matériel disponible grâce aux directives de préprocesseur.

```ino
// --- CHOIX DU CAPTEUR ---
#define USE_TOF_VL53L0X   
// #define USE_ANALOG_SHARP 
```

- **Explication :** Nous utilisons `#define` comme un "interrupteur" au moment de la compilation.
    - Si `USE_TOF_VL53L0X` est défini, le compilateur inclut la librairie `Adafruit_VL53L0X` et le code spécifique au laser.
    - Si on le commente et qu'on active `USE_ANALOG_SHARP`, le code bascule automatiquement sur la logique du capteur infrarouge analogique.
- **Intérêt :** Cela permet d'avoir un seul fichier source pour deux prototypes matériels différents, facilitant la maintenance et les tests comparatifs.

**B. Configuration Bluetooth Low Energy (BLE)**

Contrairement au Bluetooth classique (série), le BLE est orienté "événements" et économie d'énergie.

```ino
#define SERVICE_UUID        "4fafc201-1fb5-459e-8fcc-c5c9c331914b"
#define CHARACTERISTIC_UUID "beb5483e-36e1-4688-b7f5-ea07361b26a8"
```

- **UUIDs (Universally Unique Identifiers) :** Ces longues chaînes de caractères permettent à l'application mobile d'identifier de manière unique nos lunettes parmi tous les autres appareils Bluetooth environnants.
- **Serveur & Callbacks :**
    - Le code crée un **Serveur BLE** qui diffuse sa présence (Advertising).
    - La classe `MyCallbacks` avec la fonction `onWrite` est cruciale : elle agit comme une interruption. Dès que le téléphone envoie la lettre 'T' (Toggle), la fonction `changerPosition()` est appelée immédiatement, sans attendre que la `loop()` finisse son tour.

**C. Gestion du Servomoteur (Actionneur)**

Le servomoteur incline la caméra. La fonction `changerPosition()` gère la bascule entre deux états pré-définis.

```ino
void changerPosition() {
  estOuvert = !estOuvert; // Bascule l'état (Vrai/Faux)
  if (estOuvert) {
    monServo.write(posFinale); // Angle 45°
  } else {
    monServo.write(posInitiale); // Angle 90°
  }
}
```

- **Variables d'état :** On utilise un booléen `estOuvert` pour mémoriser la position actuelle. Cela évite d'envoyer des commandes inutiles au moteur s'il est déjà à la bonne place.

**D. La Boucle Principale (Logique Capteur)**

C'est ici que réside l'intelligence de détection automatique "Mains Libres".

*Cas du Capteur ToF (Time of Flight) :*

```ino
// Hystérésis logicielle pour la stabilité
if (mesure.RangeMilliMeter < 100) {      // Seuil d'ACTIVATION (10 cm)
  if (!mainDetectee) {
     changerPosition();
     mainDetectee = true; // On verrouille
  }
} 
else if (mesure.RangeMilliMeter > 150) { // Seuil de DÉSACTIVATION (15 cm)
  mainDetectee = false;  // On déverrouille
}
```

- **Le Problème du "Battement" :** Si on utilisait un seul seuil (ex: 10cm), une main tremblant à 9.9cm et 10.1cm ferait osciller le moteur sans arrêt.
- **La Solution (Hystérésis) :** On définit une "zone morte" entre 10cm et 15cm.
    - Pour activer, il faut être très près (< 10cm).
    - Pour réactiver une seconde fois, il faut d'abord s'éloigner franchement (> 15cm).
    - Cela garantit un mouvement franc et net, sans faux positifs.

*Cas du Capteur Analogique (Sharp/IR) :*

La fonction `verifierCapteurSimple` applique une logique similaire mais basée sur la tension analogique (`analogRead`), moins précise que le laser numérique mais fonctionnelle.

### 4.2. L'Œil Numérique (ESP32-CAM)

**Fichier :** `camera_web_server.ino`<br>
**Rôle :** Configurer le capteur vidéo OV2640, gérer la connexion Wi-Fi et diffuser le flux vidéo sur le réseau local.

Ce programme transforme le module ESP32-CAM en une **caméra IP autonome**. Contrairement à une webcam USB classique, tout le traitement de l'image (capture, compression, mise en paquet réseau) est effectué directement sur la puce avant l'envoi.

Voici les points clés de l'implémentation :

**A. Le Mapping Matériel (Hardware Abstraction)**

L'ESP32-CAM est une carte complexe où chaque broche du capteur caméra doit être reliée à une broche précise du microcontrôleur.

```ino
// Sélection du modèle spécifique
#define CAMERA_MODEL_AI_THINKER
#include "board_config.h"

// ... Configuration manuelle des pins ...
config.pin_d0 = Y2_GPIO_NUM;
config.pin_d1 = Y3_GPIO_NUM;
// ... (suite des broches de données D0-D7)
```
- **Pourquoi ce choix ?** Il existe plusieurs fabricants de cartes ESP32-CAM (Wrover, AI Thinker, M5Stack). Chacun a un câblage différent.
- **Fonctionnement :** La ligne #define CAMERA_MODEL_AI_THINKER est cruciale. Elle charge le fichier board_config.h qui contient la "carte d'identité" de notre modèle. Si on se trompe de modèle ici, la caméra ne s'initialise pas (écran noir ou erreur au démarrage).

**B. La Stratégie de Performance (Optimisation du Flux)**

C'est la partie la plus critique du code. Nous avons dû faire des compromis pour garantir que l'image arrive au PC assez vite pour être traitée par l'IA en temps réel.

```ino
config.xclk_freq_hz = 20000000;         // Vitesse d'horloge : 20 MHz
config.frame_size = FRAMESIZE_QVGA;     // Résolution : 320x240
config.pixel_format = PIXFORMAT_JPEG;   // Format : JPEG Compressé
config.fb_count = 2;                    // Mémoire tampon : Double Buffering
```

1. **Résolution QVGA (320x240) :**
    - *Problème :* Une image HD (1280x720) est lourde à transmettre en Wi-Fi et lente à traiter pour une IA de détection d'objets.
    - *Solution :* Nous avons choisi le QVGA. C'est suffisant pour distinguer une chaise ou une personne, mais c'est surtout beaucoup plus léger, ce qui réduit drastiquement la latence (le "lag").
2. **Compression Matérielle (JPEG) :**
    - L'ESP32 possède un encodeur JPEG matériel. L'image est compressée avant de quitter la puce. Cela économise la bande passante du réseau Wi-Fi.
3. **Le Double Buffering (`fb_count = 2`) :**
    - *Concept* : C'est une technique d'optimisation vidéo. On alloue deux espaces mémoire pour les images.
    - *Avantage* : Pendant que l'ESP32 est occupé à envoyer l'image N°1 sur le réseau, le capteur commence déjà à écrire l'image N°2 dans le second buffer. Cela permet de gagner quelques millisecondes précieuses à chaque image et d'éviter les saccades.

**C. Connectivité et Portabilité (WiFiManager)**

Pour éviter de rendre le projet inutilisable dès qu'on change de salle (et donc de réseau Wi-Fi), nous avons utilisé une gestion intelligente de la connexion.

```ino
WiFiManager wm;

// Tente de se connecter ou crée un point d'accès "ESP32-CAM-Setup"
if (!wm.autoConnect("ESP32-CAM-Setup")) {
    Serial.println("Échec de connexion WiFi");
    delay(3000);
    ESP.restart();
}
```
-   **Le Problème du "Hardcoding" :** Écrire `const char* ssid = "MonBoxInternet"`; dans le code est une mauvaise pratique. Cela oblige à recompiler et téléverser le code à chaque changement de lieu.
-   **La Solution `WiFiManager` :**
    1.  Au démarrage, l'ESP32 tente de se connecter au dernier Wi-Fi connu.
    2. Si ça échoue, il se transforme en borne Wi-Fi nommée "**ESP32-CAM-Setup**".
    3. L'utilisateur s'y connecte avec son téléphone, une page web s'ouvre, et il peut choisir le nouveau réseau Wi-Fi et entrer le mot de passe.
    4. L'ESP32 redémarre et se connecte tout seul. C'est essentiel pour un produit mobile.

**D. Architecture Asynchrone**

```ino
void startCameraServer(); // Appel de la fonction qui lance le serveur web

void loop() {
  // Rien ici !
}
```
- **Pourquoi `loop` est vide ?** Le programme ne fonctionne pas "en boucle". Une fois le serveur web lancé via `startCameraServer()`, l'ESP32 passe en mode "attente d'événements". Le serveur web tourne en tâche de fond. Dès qu'un client (le script Python sur le PC) demande le flux vidéo (via l'URL `/stream`), une interruption se déclenche pour servir les données. Cette architecture libère le processeur quand personne ne regarde la caméra.

### 4.3. Le Pont Vidéo (ROS Node : flux_cam)

**Fichier :** `flux_cam.py`<br>
**Rôle :** Aspirer le flux vidéo brut envoyé par l'ESP32 via le réseau et le transformer en messages ROS standards que l'IA peut comprendre.

C'est un travail de "traduction" technique : on passe d'un flux HTTP continu (Web) à des messages discrets (Robotique).

**A. L'Initialisation et la Structure ROS**

```python
class ESP32CamNode(Node):
    def __init__(self):
        super().__init__('esp32_cam_node')
        # Création du canal de diffusion (Topic)
        self.pub = self.create_publisher(Image, '/camera/image_raw', 10)
        self.bridge = CvBridge()
        self.url = "[http://192.168.1.191:81/stream](http://192.168.1.191:81/stream)"
        # On lance la boucle de récupération 5 fois par seconde
        self.timer = self.create_timer(1/5, self.timer_callback)
```

- **Le Publisher (`self.pub`) :** C'est le porte-voix du nœud. Il va crier "VOICI UNE IMAGE !" sur le topic /camera/image_raw. Les autres nœuds (comme l'IA) s'abonnent à ce topic pour recevoir les images.
- **Le Pont (`CvBridge`) :** ROS utilise son propre format pour les images (sensor_msgs/Image). OpenCV utilise des tableaux Numpy. `CvBridge` est le traducteur officiel entre les deux mondes.
- **Le Timer (`create_timer`) :**
    - *Choix d'architecture* : Plutôt que de faire une boucle `while True` qui bloquerait tout le programme, on utilise un Timer ROS.
    - *Cadence* : `1/5` signifie qu'on essaie de récupérer une image toutes les 0.2 secondes (5 FPS). Cela évite de saturer le réseau si la caméra envoie trop vite.

**B. Le Parsing Manuel du Flux MJPEG (Le Cœur du Code)**

C'est la partie la plus "bidouille" mais la plus ingénieuse du script. L'ESP32 envoie un flux MJPEG (Motion JPEG), c'est-à-dire une suite infinie d'images JPEG collées les unes aux autres.

```python
r = requests.get(self.url, stream=True, timeout=5)
for chunk in r.iter_content(chunk_size=1024):
    self.stream_bytes += chunk
    
    # Recherche des marqueurs magiques JPEG
    a = self.stream_bytes.find(b'\xff\xd8')  # Start of Image (SOI)
    b = self.stream_bytes.find(b'\xff\xd9')  # End of Image (EOI)
```

- **Le problème :** `requests` reçoit un flot continu d'octets. Il ne sait pas où s'arrête une image et où commence la suivante.
- **La solution (Chirurgie Binaire) :**
    - On sait que tous les fichiers JPEG commencent par les octets hexadécimaux `FF D8` et finissent par `FF D9`.
    - Le code accumule les données reçues dans `self.stream_bytes`.
    - À chaque morceau reçu, il scanne la mémoire à la recherche de ces balises.
    - Dès qu'il trouve un début (`a`) et une fin (`b`), il sait qu'il tient une image complète !

**C. Extraction et Conversion**

Une fois l'image repérée entre les balises a et b, il faut la rendre exploitable.

```python 
if a != -1 and b != -1:
    jpg = self.stream_bytes[a:b+2]  # On découpe l'image (+2 pour inclure le FF D9)
    self.stream_bytes = self.stream_bytes[b+2:] # On garde le reste pour la prochaine fois
    
    # Décodage des octets en pixels
    frame = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), cv2.IMREAD_COLOR)
```

1. **Le Découpage (jpg = ...) :** On extrait exactement les octets de l'image.
2. **Le Nettoyage (self.stream_bytes = ...) :** C'est crucial. On supprime l'image qu'on vient de traiter du buffer, mais on garde ce qui suit (car c'est le début de l'image suivante !).
3. **Le Décodage (cv2.imdecode) :** Jusque-là, c'était des données compressées. OpenCV transforme ces octets bruts en une matrice de pixels (bleu, vert, rouge) que l'ordinateur peut analyser.

**D. Publication vers ROS**

```python
if frame is not None:
    msg = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
    self.pub.publish(msg)
    break # On sort de la boucle pour rendre la main au Timer
```
- Une fois l'image convertie en message ROS (`cv2_to_imgmsg`), on la publie.
- Le `break` est important : on traite **une seule image par appel du timer**. Si on traitait tout le flux d'un coup, on bloquerait les autres fonctionnalités de ROS. On prend une photo, on l'envoie, et on attend le prochain top horloge.

### 4.4. Le Cerveau IA (ROS Node : detection.py)

**Fichier :** detection.py<br>
**Rôle :** Recevoir les images, identifier les objets grâce à un réseau de neurones (YOLOv8) et publier les résultats sous deux formes (Texte JSON pour la voix, Image dessinée pour le debug).

Ce nœud est un exemple classique de traitement d'image en temps réel. Voici les défis techniques que ce code résout :

**A. Paramétrage Dynamique (Flexibilité)**

Plutôt que de "coder en dur" les valeurs, nous utilisons le système de paramètres de ROS 2.

```python 
self.declare_parameter('model', 'yolov8n.pt')   # Modèle Nano (le plus rapide)
self.declare_parameter('conf_threshold', 0.25)  # Seuil de certitude
self.declare_parameter('max_fps', 5.0)          # Limite de vitesse
```
- **Pourquoi ?** Cela permet de modifier le comportement du robot sans toucher au code. Par exemple, si on trouve que le robot parle trop, on peut lancer le nœud avec un seuil de confiance plus élevé (ex: 0.50) directement depuis la ligne de commande ou un fichier de configuration.

**B. Gestion de la Charge CPU (Le "Throttle")**

L'inférence IA est très gourmande. Si on laissait le système tourner à fond, il pourrait essayer de traiter 30 images par seconde, faire surchauffer le PC et créer un énorme décalage (lag).

```python 
# Calcul de l'intervalle minimum entre deux analyses
self._min_interval = 1.0 / max(0.0001, self.max_fps)

# Dans le callback :
if (now - self._last_infer_time) < self._min_interval:
    return # On ignore cette image, on est déjà occupés !
```

- **La Stratégie :** Nous avons implémenté un **limiteur de FPS** (Frames Per Second). On fixe arbitrairement la limite à 5 analyses par seconde.
- **Le Résultat :** On libère du temps processeur pour les autres tâches (comme la synthèse vocale ou le Wi-Fi), garantissant un système globalement plus stable.

**C. Sécurité des Données (Threading & Locks)**

Même si Python gère souvent les threads automatiquement, en robotique, la réception de l'image et son traitement peuvent entrer en conflit (Race Condition).

```python 
from threading import Lock
# ...
with self._frame_lock:
    self._frame = cv_image.copy()
```

- **L'Explication :** Le `Lock` (verrou) est comme un feu rouge.
    1. Quand le robot reçoit une image du Wi-Fi, il met le feu au rouge (`lock`), copie l'image en mémoire, puis remet le vert.
    2. Pendant ce temps, l'IA n'a pas le droit de toucher à l'image.
    - Cela empêche l'IA d'essayer de lire une image qui est à moitié écrasée par la suivante, ce qui provoquerait des bugs visuels ou des crashs.

**D. Le Traitement IA et le Filtrage**

Une fois l'image sécurisée, on la passe dans YOLOv8. Mais l'IA est "bavarde" : elle détecte plein de choses peu probables. Il faut faire le tri.

```python 
# On récupère les boîtes (boxes), les classes (cls) et la confiance (conf)
results = self.model(frame, ...)

for i in range(len(xyxy)):
    # ...
    # Filtrage Draconien
    if conf < 0.4:
        continue # On jette à la poubelle si < 40% sûr
```

- **Seuil de Confiance (0.4) :** On a augmenté le seuil par rapport au paramètre par défaut. On préfère que le robot ne dise rien plutôt qu'il dise n'importe quoi ("Une voiture" alors que c'est une ombre).
- **Traduction :** L'IA parle anglais ("Cup"). Nous utilisons un dictionnaire `CLASS_TRANSLATION_FR` pour convertir instantanément en "Tasse" avant l'envoi.

**E. Double Publication (Optimisation de la Bande Passante)**

C'est une astuce d'architecture importante. Le nœud publie deux types de résultats différents :

1. **Pour le nœud Audio (/vision/objects) :**

```python 
msg.data = json.dumps({'detections': detections})
```
On envoie un fichier **JSON (Texte)** très léger. C'est tout ce dont le système vocal a besoin. Rapide et efficace.

2. **Pour l'Humain / Debug (`/camera/image_detected`) :**

```python 
cv2.rectangle(annotated, ...) # On dessine les carrés verts
self.pub_annot.publish(out_msg)
```
On envoie une **Image lourde** annotée.
- *Note* : Le nœud Audio ne s'abonne PAS à cette image. Elle ne sert que si quelqu'un lance rviz2 pour vérifier ce que le robot voit. Si personne ne regarde, cette image est générée mais ne sature pas le réseau inutilement entre les nœuds critiques.

## 4.5. Le Narrateur (ROS Node : description.py)

**Fichier :** `description.py`<br>
**Rôle :** Convertir les données techniques (JSON) en langage naturel et les vocaliser pour l'utilisateur.

Ce nœud est l'interface finale homme-machine. Il ne se contente pas de lire ce qu'il voit, il filtre et humanise l'information pour qu'elle soit agréable à entendre.

**A. Le Choix du Moteur Vocal (100% Hors-Ligne)**

Pour la synthèse vocale, nous n'avons pas utilisé d'API en ligne comme Google TTS, mais une librairie locale.

```python 
import pyttsx3
# ...
self.engine = pyttsx3.init()
self.engine.setProperty('rate', 170) # On accélère un peu le débit
```

- **Pourquoi `pyttsx3` ?**
    1. **Confidentialité :** Aucune donnée n'est envoyée sur le cloud. Tout reste sur le PC.
    2. **Latence Zéro :** Pas besoin d'attendre que le fichier audio soit téléchargé depuis un serveur. La voix est générée instantanément par le processeur.
    3. **Fiabilité :** Le système fonctionne même sans connexion Internet (contrairement à Siri ou Alexa).

**B. Humaniser la Donnée : La Spatialisation**

L'IA nous donne des coordonnées brutes (ex: `x1=50, x2=150`). Dire "Chaise aux pixels 50 à 150" est inutile pour un utilisateur aveugle. Nous avons créé une logique simple pour traduire cela en directions.

```python
def compute_direction(self, bbox):
    # On calcule le centre de l'objet
    center_x = (bbox["x1"] + bbox["x2"]) / 2

    # L'image fait 320px de large (QVGA)
    if center_x < 100:
        return "à gauche"
    elif center_x > 200:
        return "à droite"
    else:
        return "devant"
```

- **L'ingénierie :** On divise l'écran mentalement en trois zones verticales.
- **Le résultat :** Le système ne dit pas juste "Chaise", mais "Chaise... à gauche". Cela permet à l'utilisateur de s'orienter vers l'objet ou de l'éviter.

**C. Le Confort Auditif : L'Anti-Spam**

C'est sans doute la partie la plus importante pour l'acceptabilité du projet.

```python
# anti-répétition
if phrase == self.last_phrase and (now - self.last_time < self.min_interval):
    return

self.last_phrase = phrase
self.last_time = now
```

- **Le Problème :** Le nœud de détection tourne à 5 images par seconde. Sans filtre, si une tasse est sur la table, le robot dirait : "Tasse devant, Tasse devant, Tasse devant, Tasse devant..." jusqu'à rendre l'utilisateur fou.
- **La Solution :**
    1. On mémorise la dernière phrase prononcée (`self.last_phrase`).
    2. Si la nouvelle phrase est identique à la précédente, on regarde le chronomètre.
    3. Si cela fait moins de 2 secondes (`self.min_interval`), on force le silence.
    4. **Résultat :** Le robot parle seulement quand l'information change ou pour faire un rappel discret toutes les quelques secondes.

**D. Réception des Données (JSON)**

Plutôt que de créer un type de message ROS complexe, nous avons choisi la simplicité en faisant transiter du texte JSON sur le topic `/vision/objects`.

```python
def callback_objects(self, msg):
    try:
        data = json.loads(msg.data) # Décodage
    except:
        return
    # ...
```
- **Avantage :** Le JSON est standard. Si demain nous voulons ajouter des informations (ex: la couleur de l'objet ou sa distance), nous n'avons pas besoin de recompiler les messages ROS, juste d'ajouter une clé dans le JSON. C'est une architecture souple.