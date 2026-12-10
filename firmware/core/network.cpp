#include "os.h"
#include "vault.h"
#include "studio.h"
#include "wireless.h"
#include <sys/socket.h>
#include <errno.h>
namespace os {
extern char apName[33],apPassword[33];
static WiFiServer server(7341);
static WiFiClient client;
static Frame frame;
static uint32_t accepted=0;

// One request per loop; bounded nonblocking writes without a 4 KiB TX buffer.
// A peer that stops reading cannot hold the Core loop until the watchdog fires.
class BoundedSocket : public Stream {
  bool lineDone=false,failed=false;
  uint32_t firstWrite=0;size_t produced=0,used=0;
  uint8_t pending[256];
  bool drain(){
    if(!used)return !failed;
    if(!firstWrite)firstWrite=millis();
    size_t sent=0;
    while(sent<used&&!failed){
      if(millis()-firstWrite>200){failed=true;break;}
      int count=::send(client.fd(),pending+sent,used-sent,MSG_DONTWAIT);
      if(count>0)sent+=count;
      else if(count<0&&(errno==EAGAIN||errno==EWOULDBLOCK))delay(1);
      else failed=true;
    }
    used=0;return !failed;
  }
public:
  void reset(){lineDone=false;failed=false;firstWrite=0;produced=0;used=0;}
  bool error()const{return failed;}
  void finish(){drain();}
  int available()override{return lineDone?0:client.available();}
  int read()override{int c=client.read();if(c=='\n')lineDone=true;return c;}
  int peek()override{return client.peek();}
  void flush()override{drain();}
  size_t write(uint8_t byte)override{return write(&byte,1);}
  size_t write(const uint8_t *bytes,size_t size)override {
    if(failed)return 0;
    if(size>4096-produced){failed=true;return 0;}
    size_t copied=0;
    while(copied<size){
      size_t n=std::min(size-copied,sizeof(pending)-used);
      memcpy(pending+used,bytes+copied,n);used+=n;copied+=n;
      if(used==sizeof(pending)&&!drain())break;
    }
    produced+=copied;return copied;
  }
};
static BoundedSocket channel;
bool wifiStart(){
  if(strlen(apPassword)!=32||strlen(settings.key)!=32)return false;
  WiFi.persistent(false);bool ok=WiFi.mode(WIFI_AP)&&WiFi.softAP(apName,apPassword,1,false,1);
  // Control traffic needs little bandwidth. Use one 20 MHz channel rather than
  // the SDK's measured 40 MHz AP default; credentials/channel/limits are unchanged.
  if(ok)ok=WiFi.softAPbandwidth(WIFI_BW20);
  if(!ok){WiFi.softAPdisconnect(true);WiFi.mode(WIFI_OFF);return false;}
  server.begin();server.setNoDelay(true);return true;
}
void wifiStop(){vaultDisconnect(frame);studioDisconnect(frame);client.stop();server.end();frame=Frame{};WiFi.softAPdisconnect(true);WiFi.mode(WIFI_OFF);}
void networkTick(){
  if(!(owners&Wifi))return;
  if(!client){
    vaultDisconnect(frame);studioDisconnect(frame);auto next=server.accept();
    if(next){client=next;client.setTimeout(100);client.setNoDelay(true);frame=Frame{};accepted=millis();}
  }
  if(!client){vaultDisconnect(frame);studioDisconnect(frame);return;}
  if((!frame.authenticated&&millis()-accepted>5000)||(frame.last&&millis()-frame.last>15000)||frame.failures>=3){vaultDisconnect(frame);studioDisconnect(frame);client.stop();return;}
  channel.reset();consume(channel,frame,false);channel.finish();
  if(channel.error()){vaultDisconnect(frame);studioDisconnect(frame);client.stop();log("network_send_deadline_or_limit");}
}
}
