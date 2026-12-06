#include "diagnostics.h"

// USB serial is the sole command transport. Radios expose no command service.
static char line[128];
static size_t used = 0;
static bool overflow = false;
static uint32_t lastByte = 0;

void setup() {
  Serial.begin(115200);
  storageBoot();
  Serial.println("{\"event\":\"ready\",\"protocol\":1,\"firmware\":\"0.1.0\"}");
}

void loop() {
  if (used && millis() - lastByte > 2000) { used = 0; overflow = false; }
  while (Serial.available()) {
    char c = Serial.read();
    lastByte = millis();
    if (c == '\r') continue;
    if (c == '\n') {
      line[used] = 0;
      unsigned id = 0;
      char command[24] = {}, argument[64] = {};
      int fields = sscanf(line, "%u %23s %63s", &id, command, argument);
      if (overflow || fields < 2) result(id, "protocol", false, "invalid_or_oversized_request");
      else dispatch(id, command, argument);
      Serial.printf("{\"id\":%u,\"event\":\"done\"}\n", id);
      used = 0; overflow = false;
    } else if (used < sizeof(line)-1 && !overflow) line[used++] = c;
    else overflow = true;
  }
  delay(1);
}
