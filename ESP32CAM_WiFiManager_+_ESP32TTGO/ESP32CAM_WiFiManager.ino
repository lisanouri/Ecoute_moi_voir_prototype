#include <WiFiManager.h>
#include "esp_camera.h"

// Sélection du modèle ESP32-CAM AI THINKER
#define CAMERA_MODEL_AI_THINKER
#include "board_config.h"

void startCameraServer();

void setup() {
  Serial.begin(115200);
  delay(2000);

  // ---- Configure la caméra ----
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.frame_size = FRAMESIZE_QVGA;
  config.pixel_format = PIXFORMAT_JPEG;
  config.fb_count = 2;

  if (esp_camera_init(&config) != ESP_OK) {
    Serial.println("Erreur init caméra");
    return;
  }

  // ---- WiFi Manager ----
  WiFiManager wm;

  // Lance un portail de configuration SANS mot de passe visible
  if (!wm.autoConnect("ESP32-CAM-Setup")) {
    Serial.println("Échec de connexion WiFi");
    delay(3000);
    ESP.restart();
  }

  Serial.println("WiFi connecté !");
  Serial.println(WiFi.localIP());

  startCameraServer();
}

void loop() {}
