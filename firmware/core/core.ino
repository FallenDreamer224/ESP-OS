#include "os.h"
void setup() { Serial.begin(115200); os::boot(); }
void loop() { os::tick(); delay(2); }
