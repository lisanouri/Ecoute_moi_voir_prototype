# Écoute-moi Voir : Quand la Technologie Parle à vos Oreilles 👓🎧

**Lisa Nouri & Robin Meyer - Etudiants à CPE Lyon**

[Vidéo de démonstration](https://www.youtube.com/watch?v=rBegWWgR_Dc)

![img](demo/photo_lunette.jpeg)

## 1. Description du Projet 

### Le Problème : Le monde est muet pour ceux qui ne voient pas

Fermez les yeux une seconde. Essayez d'imaginer traverser une pièce inconnue. Le monde devient instantanément un parcours d'obstacles silencieux.

Aujourd'hui, une canne blanche est un outil formidable pour la sécurité : elle vous dit "Attention, tu vas cogner quelque chose". Mais elle ne vous dit jamais "C'est une chaise vide où tu peux t'asseoir" ou "C'est ton ami Thomas qui te fait signe".
Le manque de vue isole, car il prive de l'information contextuelle.

### 💡 Notre Solution : "Écoute-moi Voir"

Nous nous sommes posé une question un peu folle : "Et si on donnait une voix aux objets ?"

Nous avons créé Écoute-moi Voir, une paire de lunettes connectées qui agit comme un narrateur personnel. L'idée n'est pas de remplacer la canne, mais d'ajouter une couche d'intelligence par-dessus.

**L'expérience utilisateur en 3 temps :**

- Les lunettes regardent 👀 : Une caméra discrète filme ce qui se passe devant vous.
- Le cerveau analyse 🧠 : Une Intelligence Artificielle (déportée sur un ordinateur) comprend la scène en temps réel.
- La voix décrit 🗣️ : Le système chuchote à votre oreille via Bluetooth : "Il y a une personne devant toi", "Une bouteille d'eau est sur la table".

En résumé : C'est comme avoir un ami bienveillant posé sur votre épaule, prêt à vous décrire le monde à la demande.

## 2. Architecture Globale 

Pour faire fonctionner notre solution, on a opté pour une architecture distribuée. On a coupé le système en deux :

- **Le Corps (Les Lunettes) :** Léger, agile, il capture et obéit.
- **L'Esprit (Le PC) :** Puissant, déporté, il fait les gros calculs mathématiques.

### Cheminement complet des données

Voici le cheminement complet des données au sein du système :

1. **Capture Vidéo 👁️** 

Tout commence sur le nez de l'utilisateur. Le module **ESP32-CAM** ouvre son œil électronique et filme la scène. Il ne réfléchit pas, il observe.

2. **Transmission Wi-Fi 📡** 

Pas de câbles qui traînent pour entraver les mouvements ! Les flux vidéo sont ensuite transmis en temps réel via la connexion Wi-Fi de l’ESP32-CAM vers l’ordinateur. Cette transmission sans fil garantit une totale liberté de mouvement pour l’utilisateur.

3. **Traitement sur le PC (ROS) ⚙️** 

L’ordinateur, équipé de ROS (Robot Operating System), centralise et orchestre l’ensemble des traitements :

- **LAnalyse visuelle (IA) :** les images reçues sont traitées par des modèles de vision artificielle capables de détecter et reconnaître différents objets ou éléments dans l’environnement.
- **Synthèse Vocale :** les informations analysées sont converties en messages audio clairs et compréhensibles.

4. **Retour Audio 🎧** 

Le PC envoie la voix synthétisée directement dans les écouteurs Bluetooth de l'utilisateur. La boucle est bouclée : l'image est devenue son.

5. **Assistance de L'App Mobile 📱** 

Et si l'utilisateur veut regarder ses pieds pour éviter un obstacle ? Pas besoin de se tordre le cou ! Une **petite appli mobile** connectée aux lunettes ou alors un **petit capteur** au dessus des lunettes permettent de piloter un petit servomoteur qui incline la caméra vers le bas.

**Schéma du processus**

![alt text](demo/schema_architecture.png)

## 3. Détails Techniques 🛠️

Pour rendre notre solution fonctionnelle, il a fallu faire cohabiter du matériel de bricolage (Maker) avec du logiciel de pointe. Voici la composition technique du système.

### A. Architecture Matérielle des Lunettes (Hardware) 👓

Nous sommes partis d'une simple paire de lunettes de sécurité (solides et larges) que nous avons "augmentées" avec des boîtiers imprimés en 3D sur mesure pour les différents composants. C'est du montage fait maison !

- **L'Œil (ESP32-CAM) :** Ce petit module à bas coût capture le flux vidéo et le balance en Wi-Fi. Il ne réfléchit pas, il transmet.
- **Le Communicant (ESP32-TTGO) :** Il gère le petit écran OLED intégré (pour le debug), il intègre le capteur ToF pour piloter le servomoteur et il discute en Bluetooth (BLE) avec le téléphone de l'utilisateur.
- **Les Cervicales (Servomoteur 9G) :** C'est notre petite astuce mécanique. Ce servomoteur permet d'incliner la caméra de haut en bas.
    - *Pourquoi ?* Pour permettre à l'utilisateur de scanner le sol (obstacles) ou de regarder droit devant.
- **L'Énergie (Power Bank 5V) :** Une batterie externe standard dans la poche, reliée par USB. Simple, efficace, et facile à remplacer.

### B. La Matière Grise (Software & ROS) 🧠

L'intelligence brute ne se trouve pas sur les lunettes, mais sur un PC portable tournant sous Ubuntu avec ROS (Robot Operating System).
ROS joue le rôle d’infrastructure logicielle : Il permet à différents programmes (les "Nœuds") de discuter entre eux sans se marcher dessus.

Nous avons codé trois nœuds principaux :

**1. La Caméra 🕵️ (Nœud `flux_cam`)**

C'est lui qui a les yeux.
- Mission : Il récupère le flux vidéo Wi-Fi.
- Action : Aspire le flux vidéo brut envoyé par l'ESP32 grâce au wifi et le transforme en messages ROS standards pour que l'IA puisse comprendre.
- Résultat : On a le flux vidéo en message ROS qui va servir au nœud "`detection`" .

**2. Le Detecteur d'objet (Nœud `detection`)**

C'est grâce à lui que l'on distingue les objets de la vidéo
- Mission : Il analyse le flux vidéo
- Action : Il passe chaque image dans un réseau de neurones (IA type YOLOv8).
- Résultat : Dès qu'il identifie quelque chose (une chaise, une personne, un clavier), il publie, sur un topic ROS, les coordonnées de l'objet et sa classe (ce que c'est).

**3. Le Conteur 🗣️ (Nœud `description`)**

C'est lui qui a la parole.
- Mission : Il écoute ce que raconte le Détective.
- Action : Il transforme l'alerte brute ("Object: Personne") en une phrase naturelle avec l'objet et sa position (ex : "Personne à droite")
- Résultat : Il utilise un moteur TTS (Text-to-Speech) pour générer le fichier audio et l'envoyer dans le casque.

### C. Application Mobile 📱

Parce qu'on n'a pas toujours envie de laisser l'IA décider où regarder, on a développé une application mobile compagnon.

- Le lien : Elle se connecte au module BLE de l'ESP32 (ça consomme rien !).
- Le pouvoir : Elle sert de télécommande pour piloter le servomoteur.
- L'usage : Un clic sur le téléphone = la caméra regarde les pieds. Un autre clic = la caméra regarde l'horizon. C'est l'utilisateur qui garde le contrôle final.

<div align="center">
    <img src="demo/appli.png" alt="Description" width="200">
</div>

## 4. Analyse Approfondie des Codes 💻

[Cliquez ici pour en savoir plus sur l'implémentation logicielle](approfondissement_codes.md)


## 5. Nos Choix Techniques 🤔

Dans un projet d'ingénierie, on ne choisit pas une technologie juste parce qu'elle est "à la mode", mais parce qu'elle résout un problème. Voici les coulisses de nos décisions.

### 💻 Pourquoi traîner un PC alors que l'ESP32 existe ?

*Le combat : Puissance vs Portabilité.*

L'ESP32 est performante pour le Wi-Fi et la vidéo, mais ses capacités de calcul restent limitées. Exécuter des modèles d’IA modernes directement sur ce microcontrôleur serait irréaliste.

- **Le problème :** Faire tourner un réseau de neurones complexe directement sur les lunettes impacterait la vitesse du traitement d'image et consommerait beaucoup plus d'énergie.
- **Notre choix :** On a préféré déporter le "cerveau". L'ESP32 ne fait que filmer (ce qu'il fait très bien), et on laisse le PC (qui a de gros muscles de calcul) gérer l'IA lourde. Résultat ? Une détection plus fluide et rapide.

### 🧩 Pourquoi utiliser ROS (Robot Operating System) ?

*Le principe : Diviser pour mieux régner.*

On aurait pu faire un gros programme en Python qui fait tout en même temps. Mais c'est le meilleur moyen de créer des bugs impossibles à réparer.

- **L'avantage ROS :**
    - Le noeud "*flux_cam*" ne sait même pas que le module "*detection*" et"*description*" existe. Il se contente de crier "J'AI VU UNE TASSE" dans le vide (sur un Topic).
    - Le noeud "*detection*" va lire le flux caméra et détecter les objets pour les diffuser sur un topic afin que "*description*" puisse les utiliser. 
    - Le module "*description*" écoute et réagit.
- **La conséquence :** Si demain on veut changer notre IA de vision pour une plus performante, on change juste la brique "*detection*". Pas besoin de tout réécrire. C'est propre, modulaire et évolutif.

### 🤖 Pourquoi ajouter un Servomoteur sur les lunettes ?

*L'objectif : Le confort avant tout.*

Essayez de marcher dans la rue en regardant vos pieds, puis l'horizon, puis vos pieds, sans bouger les yeux, juste en bougeant la tête. C'est fatiguant et ça donne le tournis. 😵‍💫

- **L'astuce :** Les yeux humains bougent dans leurs orbites. Nos lunettes devaient faire pareil.
- **Le résultat :** Grâce au petit Servo 9g piloté par l'appli, l'utilisateur peut "baisser le regard" des lunettes pour vérifier s'il y a un obstacle au sol, tout en gardant la tête haute et digne. C'est une petite touche d'ergonomie qui change tout.

## 6. Les Défis et le Futur (Ce qui coince & Ce qu'on rêve de faire) 🚀

Aucun projet n'est parfait du premier coup (sinon, ce n'est pas de la recherche !). Voici les obstacles que nous avons affrontés et comment nous imaginons la suite.

### 🚧 Limitations Actuelles et Défis Techniques

1. **Le "Lag" (Latence) ⏱️** On ne va pas se mentir, il y a un léger décalage. Entre le moment où l'image est capturée, envoyée par Wi-Fi, traitée par le PC, et renvoyée en audio, il se passe quelques centaines de millisecondes.
    - *L'impact* : Pour décrire un paysage immobile, c'est parfait. Pour décrire une voiture qui passe à 50 km/h, c'est un peu juste.
    - *La cause* : Le Wi-Fi n'est pas instantané et l'IA demande du temps de réflexion.
2. **Consommation Énergétique des deux ESP32🔋** Le streaming vidéo en Wi-Fi, c'est gourmand. Très gourmand.
    - *Le constat* : Notre batterie portable tient le coup, mais le module chauffe un peu et l'autonomie n'est pas infinie. On est sur un prototype qui a besoin de sa dose d'énergie régulière.

### 🔮 La Vision du Futur (Vers la V2)

Si on avait plus de temps (et un budget illimité ! 💸), voici à quoi ressemblerait le "Écoute-moi Voir" de nos rêves.

### 1. Couper le cordon avec le PC (Autonomie Totale)

Aujourd'hui, l'utilisateur doit rester à portée Wi-Fi de son ordinateur. C'est génial pour une démo en classe, mais un peu moins pratique pour aller faire ses courses.

- **Le Rêve :** Remplacer notre petit ESP32 par un mini-ordinateur embarqué directement sur la ceinture ou les lunettes.
- **La Solution :** Passer sur un **Raspberry Pi Zero 2** ou, encore mieux, une **NVIDIA Jetson Nano.**
- **Le Défi :** *Oula, ça devient tout de suite plus cher !!!* Mais cela permettrait d'avoir une puissance de calcul suffisante pour faire tourner l'IA sur l'utilisateur. Plus de PC, plus de dépendance au Wi-Fi, juste une liberté totale.

### 2. Ergonomie 

On ne va pas se mentir, notre prototype a un look très... "bricoleur" avec ses fils apparents.

- **Le problème :** La stabilité et le poids sur le nez.
- **L'amélioration :** Concevoir une **coque unique en impression 3D** qui engloberait tout le dispositif (électronique, batterie, fils). L'objectif est de rendre les lunettes plus stables, plus agréables à porter et moins fragiles.

### 3. Un Cerveau Sur-Vitaminé (IA Avancée)

Détecter une "chaise", c'est bien. Comprendre le monde, c'est mieux. Voici les upgrades logicielles qu'on imagine :

- **📖 Le Super-Pouvoir de la Lecture (OCR) :** Intégrer la reconnaissance optique de caractères. Les lunettes pourraient lire les panneaux de rue pour s'orienter ou déchiffrer le menu au restaurant.
- **🙂 "C'est qui ?" (Reconnaissance Faciale) :** Permettre au système de reconnaître les amis et la famille enregistrés.
- **💬 Le Conteur 2.0 (LLM & IA Générative) :** C'est la prochaine grande étape. Au lieu de lister bêtement des mots ("Table... Chaise... Verre"), nous voulons utiliser des modèles de langage légers pour générer du contexte.
    - *Avant* : "Objet détecté : Bureau. Objet détecté : Tasse."
    - *Après* : **"Tu es dans un bureau un peu en désordre, et il y a un café chaud juste devant ta main droite."**

## 6. Guide de Montage et de Lancement 🛠️

Voici la marche à suivre pour assembler le prototype et lancer le système.

### A. Le Câblage (Hardware) 🔌

Attention aux branchements ! Une erreur ici et c'est le court-circuit. Voici le plan de connexion sur la carte ESP32-TTGO :

1. **Le Servomoteur (Mouvement Caméra)**

C'est lui qui permet d'orienter la caméra.

| Couleur Fil | Branchement | Fonction |
| :--- | :--- | :--- |
| Rouge 🔴 | 5V | Alimentation |
| Marron / Noir ⚫ | GND | Masse (Terre) |
| Orange 🟠 | Pin 13 (ESP-TTGO) | Signal de commande (PWM) |

2. **Le Capteur ToF (Time of Flight - Distance)**

C'est le "laser" qui mesure la distance.
| Couleur Fil | Branchement | Fonction |
| :--- | :--- | :--- |
| Blanc ⚪ | 3V | Alimentation (VIN) |
| Noir ⚫ | GND | Masse (Terre) |
| Vert 🟢 | Pin 22 (ESP-TTGO) | SCL (Horloge I2C) |
| Bleu 🔵 | Pin 21 (ESP-TTGO) | SDA (Données I2C) |

### B. Installation Logicielle (Sur le PC) 💻

Le système tourne sous ROS 2 Jazzy. Assurez-vous d'avoir installé les dépendances Python nécessaires, notamment pour la synthèse vocale.

**1. Pré-requis**

Ouvrez un terminal et installez la librairie de voix :
```bash
pip install pyttsx3
```

**2. Compilation du projet**

Placez-vous à la racine de votre workspace ROS et construisez le projet :
```bash
colcon build
source /opt/ros/jazzy/setup.bash
source install/local_setup.bash
```

### C. Lancement du Système 🚀

Il faut lancer les différents "cerveaux" du robot dans des terminaux séparés (ou utiliser screen/tmux).

**Terminal 1 : Le Flux Vidéo** Récupère l'image envoyée par les lunettes.
```bash
ros2 run flux_cam flux_cam
```

**Terminal 2 : La Détection (IA)** Analyse l'image pour trouver les objets.
```bash
ros2 run flux_cam detection
```

**Terminal 3 : La Description Audio** Transforme le résultat en parole pour l'utilisateur.
```bash
ros2 run flux_cam description
```
*Bien entendu, l'idéal pour une version finale serait de créer un launchfile pour lancer tous les nœuds d'un coup, plutôt que d'ouvrir plusieurs terminaux.*

### D. Outils de Debug & Visualisation 🕵️‍♂️

Pour voir ce que "voit" les lunettes et vérifier que tout fonctionne :

**Voir les images (Rviz2)**

Lancez l'outil de visualisation ROS :
```bash
rviz2
```
Puis configurez l'affichage :
1. Cliquez sur **ADD** (en bas à gauche).
2. Allez dans l'onglet **By Topic**.
3. Sélectionnez :
    - `/camera/image_raw/Image` (pour voir le flux brut).
    - `/camera/image_detected/Image` (pour voir les bounding box de détection IA).

**Voir les données brutes (Texte)**

Pour vérifier si les objets sont bien détectés sous forme de texte :
```bash 
ros2 topic echo /vision/objects
```

## Poster de notre Prototype

![poster](demo/poster_proto.png)

