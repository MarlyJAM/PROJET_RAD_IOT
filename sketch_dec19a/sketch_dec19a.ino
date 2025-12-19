#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

// ------------ CONFIG ------------

const char* SSID = "Galaxy A121839";
const char* PASS = "wdil1507";
const char* SERVER_URL = "http://10.232.110.84:5000/geolocate";

// ---- Paramètres améliorés ----
const int MAX_APS = 20;      // nombre de points envoyés
const int RSSI_MIN = -100;   // accepte tous les APs
const unsigned long SCAN_INTERVAL = 10000; // intervalle entre scans

// ------------ GLOBALS ------------

StaticJsonDocument<2048> doc;  // JSON plus grand pour plus de points
unsigned long lastScan = 0;

// ------------ WIFI ------------

bool connectWiFi() {
  WiFi.begin(SSID, PASS);
  unsigned long start = millis();

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    if (millis() - start > 15000) return false;
  }
  return true;
}

// ------------ SETUP ------------

void setup() {
  Serial.begin(115200);
  WiFi.mode(WIFI_STA);

  if (!connectWiFi()) {
    Serial.println("WiFi non connecté");
  } else {
    Serial.println("WiFi connecté");
  }
}

// ------------ LOOP ------------

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
    delay(2000);
    return;
  }

  if (millis() - lastScan < SCAN_INTERVAL) return;
  lastScan = millis();

  int n = WiFi.scanNetworks();
  if (n <= 0) return;

  doc.clear();
  JsonArray aps = doc.createNestedArray("aps");

  int count = 0;
  Serial.println("📡 AP détectés :");

  for (int i = 0; i < n && count < MAX_APS; i++) {
    int rssi = WiFi.RSSI(i);
    if (rssi < RSSI_MIN) continue;

    String mac = WiFi.BSSIDstr(i);
    Serial.printf("%s  RSSI: %d\n", mac.c_str(), rssi);

    JsonObject ap = aps.createNestedObject();
    ap["mac"] = mac;
    ap["rssi"] = rssi;
    count++;
  }

  if (count == 0) {
    Serial.println("Aucun AP envoyé (RSSI trop faible)");
    return;
  }

  String payload;
  serializeJson(doc, payload);

  HTTPClient http;
  http.setTimeout(5000);
  http.begin(SERVER_URL);
  http.addHeader("Content-Type", "application/json");

  int code = http.POST(payload);
  if (code > 0) {
    Serial.printf("HTTP %d\n", code);
    String response = http.getString();
    Serial.println(response);
  } else {
    Serial.printf("Erreur HTTP: %s\n", http.errorToString(code).c_str());
  }

  http.end();
}
