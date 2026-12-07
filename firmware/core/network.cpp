#include "os.h"
namespace os {
static WiFiServer server(7341); static WiFiClient client;
static Frame frame; static uint32_t accepted=0;static unsigned attempts=0;
bool wifiStart(){WiFi.persistent(false);bool ok=WiFi.mode(WIFI_AP); char password[17];snprintf(password,17,"%.16s",settings.key);ok=ok&&WiFi.softAP("ESP-OS-Core",password,1,false,1);if(ok){server.begin();server.setNoDelay(true);}return ok;}
void wifiStop(){client.stop();server.end();frame=Frame{};WiFi.softAPdisconnect(true);WiFi.mode(WIFI_OFF);}
void networkTick(){
  if(!(owners&Wifi))return;
  if(!client){auto next=server.accept();if(next){client=next;client.setTimeout(100);frame=Frame{};accepted=millis();attempts=0;}}
  if(!client)return;
  if((!frame.authenticated&&millis()-accepted>5000)||(frame.last&&millis()-frame.last>15000)||attempts>=3){client.stop();return;}
  bool had=client.available();consume(client,frame,false);if(had&&!frame.authenticated)attempts++;
}
}
