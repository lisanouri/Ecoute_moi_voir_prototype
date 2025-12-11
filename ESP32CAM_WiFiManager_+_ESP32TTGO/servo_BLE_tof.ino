#include <ESP32Servo.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>

// --- CHOIX DU CAPTEUR ---
#define USE_TOF_VL53L0X   
// #define USE_ANALOG_SHARP 

#ifdef USE_TOF_VL53L0X
  #include "Adafruit_VL53L0X.h"
  Adafruit_VL53L0X lox = Adafruit_VL53L0X();
#endif

Servo monServo;

// --- PINS ---
// Pin du Servo (Attention pas 21 si tu utilises le ToF plus tard)
const int pinServo = 13; 
// Pin du Capteur Simple (Sharp ou IR Obstacle)
const int pinCapteurSimple = 34; // Une pin qui accepte l'analogique (ADC1)

// --- VARIABLES ---
bool estOuvert = false; 
int posInitiale = 90;
int posFinale = 45;
bool mainDetectee = false;

// --- CONFIGURATION BLE (UUIDs) ---
#define SERVICE_UUID        "4fafc201-1fb5-459e-8fcc-c5c9c331914b"
#define CHARACTERISTIC_UUID "beb5483e-36e1-4688-b7f5-ea07361b26a8"

BLEServer* pServer = NULL;
BLECharacteristic* pCharacteristic = NULL;
bool deviceConnected = false;

void changerPosition() {
  estOuvert = !estOuvert;
  if (estOuvert) {
    monServo.write(posFinale);
    Serial.println("ACTION : Mouvement vers 45 deg");
  } else {
    monServo.write(posInitiale);
    Serial.println("ACTION : Retour vers 90 deg");
  }
  delay(200);
}

// --- GESTION DU CAPTEUR SIMPLE (SHARP OU IR) ---
void verifierCapteurSimple() {
  int valeur = analogRead(pinCapteurSimple);
  bool detection = (valeur > 2000); 

  if (detection) {
    if (!mainDetectee) {
      Serial.println("Main détectée (Capteur Simple) !");
      changerPosition();
      mainDetectee = true; // Verrouillage
    }
  } else {
    if (valeur < 1000) {
      mainDetectee = false;
    }
  }
}

// --- CALLBACKS BLE ---
class MyServerCallbacks: public BLEServerCallbacks {
    void onConnect(BLEServer* pServer) {
      deviceConnected = true;
      Serial.println("iPhone connecté !");
    };
    void onDisconnect(BLEServer* pServer) {
      deviceConnected = false;
      Serial.println("iPhone déconnecté.");
      BLEDevice::startAdvertising();
    }
};

class MyCallbacks: public BLECharacteristicCallbacks {
    void onWrite(BLECharacteristic *pCharacteristic) {
      String value = pCharacteristic->getValue();
      if (value.length() > 0) {
        if (value[0] == 'T' || value[0] == 84) {
           Serial.println("Commande via Bluetooth reçue");
           changerPosition();
        }
      }
    }
};

void setup() {
  Serial.begin(115200);
  Serial.println("Démarrage Système...");

  monServo.setPeriodHertz(50);    
  monServo.attach(pinServo, 500, 2400); 
  monServo.write(posInitiale);

  #ifdef USE_TOF_VL53L0X
    Serial.println("Démarrage ToF (VL53L0X)...");
    // Wire.begin(21, 22); // Décommenter si l'I2C ne se lance pas tout seul
    if (!lox.begin()) {
      Serial.println(F("ERREUR : Capteur VL53L0X introuvable !"));
      Serial.println(F("Vérifie : SDA sur 21, SCL sur 22, VIN sur 3V3"));
      while(1);
    }
    Serial.println(F("Capteur VL53L0X trouvé et prêt !"));
  #else
    Serial.println("Mode Capteur Simple activé (Pin 34)");
    pinMode(pinCapteurSimple, INPUT);
  #endif

  // Setup BLE
  BLEDevice::init("ESP32_iPhone_Servo"); 
  pServer = BLEDevice::createServer();
  pServer->setCallbacks(new MyServerCallbacks());
  BLEService *pService = pServer->createService(SERVICE_UUID);
  pCharacteristic = pService->createCharacteristic(
                      CHARACTERISTIC_UUID,
                      BLECharacteristic::PROPERTY_READ   |
                      BLECharacteristic::PROPERTY_WRITE  |
                      BLECharacteristic::PROPERTY_WRITE_NR
                    );
  pCharacteristic->setCallbacks(new MyCallbacks());
  pService->start();
  BLEAdvertising *pAdvertising = BLEDevice::getAdvertising();
  pAdvertising->addServiceUUID(SERVICE_UUID);
  pAdvertising->setScanResponse(true);
  pAdvertising->setMinPreferred(0x06); 
  pAdvertising->setMinPreferred(0x12);
  BLEDevice::startAdvertising();
  
  Serial.println("Prêt.");
}

void loop() {
  #ifdef USE_TOF_VL53L0X
    VL53L0X_RangingMeasurementData_t mesure;
    lox.rangingTest(&mesure, false);
    
    // Status 4 = phase failures (hors limite)
    if (mesure.RangeStatus != 4) {
      
      // Si la main est à moins de 10 cm (100mm)
      if (mesure.RangeMilliMeter < 100) {
        
        if (!mainDetectee) {
          Serial.print("Main vue à ");
          Serial.print(mesure.RangeMilliMeter);
          Serial.println(" mm");
          changerPosition();
          mainDetectee = true;
        }
      } 
      // Si la main est partie loin (> 15cm)
      else if (mesure.RangeMilliMeter > 150) {
        mainDetectee = false;
      }
    }
  #else
    // Si on utilise le capteur simple
    verifierCapteurSimple();
  #endif
  
  delay(50);
}