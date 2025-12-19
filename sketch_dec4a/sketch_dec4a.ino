#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

const char* ssid_internet = "Galaxy A121839";
const char* pass_internet = "wdil1507";

const char* server_url = "http://10.232.110.84:5000/geolocate";

void setup() {
  Serial.begin(115200);
  WiFi.begin(ssid_internet, pass_internet);
  while (WiFi.status() != WL_CONNECTED) delay(500);
}

void loop() {
  int n = WiFi.scanNetworks();
  if (n > 0) {
    JsonDocument doc;
    JsonArray aps = doc.createNestedArray("aps");

    // Envoi des 5 meilleurs signaux (le scan est déjà trié par RSSI par défaut)
    for (int i = 0; i < n && i < 5; i++) {
      JsonObject ap = aps.createNestedObject();
      ap["mac"] = WiFi.BSSIDstr(i);
      ap["rssi"] = WiFi.RSSI(i);
    }

    String js; serializeJson(doc, js);
    HTTPClient http;
    http.begin(server_url);
    http.addHeader("Content-Type", "application/json");
    int code = http.POST(js);
    Serial.printf("Code HTTP: %d\n", code);
    http.end();
  }
  delay(10000); // Scan toutes les 10 secondes
}