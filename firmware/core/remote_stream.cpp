#include "remote_stream.h"
#include "remote_pc.h"
#include <SHA1Builder.h>
#include <mbedtls/base64.h>
#include <sys/socket.h>
#include <errno.h>

namespace os { namespace {
WiFiClient peer;
char credential[33]{};
uint32_t ownerIP=0,rxAt=0,txAt=0,rateAt=0;
uint8_t rx[169];
size_t received=0,needed=0,txUsed=0,txSent=0;
unsigned rate=0;
bool closing=false;
struct Metrics {uint32_t opened=0,frames=0,rejected=0,sendFailed=0,partialExpired=0,closed=0;} stats;

void stopPeer() {
  if(peer.fd()>=0){remoteStreamEnded(credential);peer.stop();stats.closed++;}
  credential[0]=0;received=needed=txUsed=txSent=0;closing=false;
}
bool append(const uint8_t *data,size_t count) {
  char *buffer=remoteHttpBody();if(!buffer)return false;
  if(txSent){memmove(buffer,buffer+txSent,txUsed-txSent);txUsed-=txSent;txSent=0;}
  if(count>2048-txUsed)return false;
  if(!txUsed)txAt=millis();
  memcpy(buffer+txUsed,data,count);txUsed+=count;return true;
}
bool frame(uint8_t opcode,const uint8_t *data,size_t count) {
  uint8_t header[4]={uint8_t(0x80|opcode),uint8_t(count),0,0};size_t size=2;
  if(count>=126){header[1]=126;header[2]=count>>8;header[3]=count;size=4;}
  if(count+size>2048-(txUsed-txSent))return false;
  return append(header,size)&&append(data,count);
}
void end(uint16_t code,bool rejected=false,const char *reason=nullptr) {
  if(rejected)stats.rejected++;
  remoteStreamEnded(credential);closing=true;
  uint8_t payload[30]={uint8_t(code>>8),uint8_t(code)};size_t count=2;
  if(reason){size_t length=std::min(size_t(27),strlen(reason));memcpy(payload+2,reason,length);count+=length;}
  if(!frame(8,payload,count))stopPeer();
}
void drain() {
  if(txUsed==txSent)return;
  char *buffer=remoteHttpBody();
  if(!buffer||millis()-txAt>500){stats.sendFailed++;stopPeer();return;}
  int n=::send(peer.fd(),buffer+txSent,std::min(size_t(512),txUsed-txSent),MSG_DONTWAIT);
  if(n>0)txSent+=n;
  else if(n==0||(errno!=EAGAIN&&errno!=EWOULDBLOCK)){stats.sendFailed++;stopPeer();return;}
  if(txSent==txUsed){remoteTraceSent();txUsed=txSent=0;if(closing)stopPeer();}
}
bool utf8(const uint8_t *data,size_t count) {
  uint32_t point=0,minimum=0;unsigned tail=0;
  for(size_t i=0;i<count;i++) {
    uint8_t c=data[i];
    if(tail){if((c&0xc0)!=0x80)return false;point=(point<<6)|(c&63);if(!--tail&&(point<minimum||point>0x10ffff||(point>=0xd800&&point<=0xdfff)))return false;}
    else if(c<128)continue;
    else if(c>=0xc2&&c<=0xdf){tail=1;point=c&31;minimum=128;}
    else if(c>=0xe0&&c<=0xef){tail=2;point=c&15;minimum=2048;}
    else if(c>=0xf0&&c<=0xf4){tail=3;point=c&7;minimum=65536;}
    else return false;
  }
  return !tail;
}
class Reply:public Print {
  char *buffer;
public:
  size_t used=0;bool overflow=false;
  explicit Reply(char *p):buffer(p){}
  size_t write(uint8_t b)override{return write(&b,1);}
  size_t write(const uint8_t *p,size_t count)override {
    if(count>2044-used){overflow=true;return 0;}
    memcpy(buffer+used,p,count);used+=count;return count;
  }
};
void message(uint8_t opcode,uint8_t *data,size_t count) {
  stats.frames++;
  if(millis()-rateAt>=1000){rateAt=millis();rate=0;}
  if(++rate>64){end(1008,true);return;}
  if(opcode==8) {
    if(count==1){end(1002,true);return;}
    uint16_t code=count>=2?(data[0]<<8)|data[1]:1000;
    if(code<1000||code>=5000||code==1004||code==1005||code==1006||code==1015||(code>=1016&&code<3000)||(count>2&&!utf8(data+2,count-2))){end(1002,true);return;}
    end(1000);return;
  }
  if(opcode==9){if(!frame(10,data,count))end(1011,true);return;}
  if(opcode==10)return;
  if(opcode!=1){end(1003,true);return;}
  for(size_t i=0;i<count;i++)if(data[i]<32||data[i]>126){end(1007,true);return;}
  data[count]=0;char *body=reinterpret_cast<char *>(data),*space=strchr(body,' ');
  if(!space||space==body){end(1002,true);return;}
  uint32_t sequence=0;
  for(char *p=body;p<space;p++){if(!isdigit(*p)||sequence>(UINT32_MAX-unsigned(*p-'0'))/10){end(1002,true);return;}sequence=sequence*10+*p-'0';}
  if(!sequence){end(1002,true);return;}
  char *path=space+1,*payload=strchr(path,' '),route[12]{};
  size_t length=payload?size_t(payload-path):strlen(path);
  if(length>=sizeof(route)){end(1002,true);return;}
  memcpy(route,path,length);
  if(strcmp(route,"/action")&&strcmp(route,"/status")&&strcmp(route,"/beat")&&strcmp(route,"/cancel")&&strcmp(route,"/disconnect")){end(1008,true);return;}
  if(payload)memmove(space+1,payload+1,strlen(payload+1)+1);else *space=0;
  // The fixed Core loop stack owns this temporary. The existing 2048-byte HTTP
  // body arena is the TX queue; HTTP yields while that queue contains bytes.
  char output[2048];Reply reply(output);
  reply.printf("{\"n\":%u,\"data\":",sequence);
  uint32_t began=micros();remoteWeb(reply,route,credential,body,ownerIP);reply.print('}');
  if(reply.overflow||!frame(1,reinterpret_cast<uint8_t *>(output),reply.used))end(1011,true);else remoteTraceReply(sequence,micros()-began);
}
} // namespace

bool remoteStreamConnected(){return bool(peer);}
bool remoteStreamPending(){return txUsed>txSent;}
void remoteStreamStop(){stopPeer();}
bool remoteStreamStart(WiFiClient &candidate,const char *nonce,const char *token,uint32_t ip) {
  if(peer||strlen(nonce)!=24||!remoteStreamAuthorized(token,ip))return false;
  uint8_t decoded[18],digest[20],encoded[29];size_t length=0;
  if(mbedtls_base64_decode(decoded,sizeof(decoded),&length,reinterpret_cast<const uint8_t *>(nonce),24)||length!=16)return false;
  SHA1Builder hash;hash.begin();hash.add(nonce);hash.add("258EAFA5-E914-47DA-95CA-C5AB0DC85B11");hash.calculate();hash.getBytes(digest);
  if(mbedtls_base64_encode(encoded,sizeof(encoded),&length,digest,sizeof(digest))||length!=28)return false;
  encoded[28]=0;char response[256];int n=snprintf(response,sizeof(response),"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: %s\r\nSec-WebSocket-Protocol: esp-os-remote-v1\r\nCache-Control: no-store\r\n\r\n",encoded);
  if(n<=0||size_t(n)>=sizeof(response))return false;
  peer=candidate;candidate=WiFiClient();peer.setNoDelay(true);strlcpy(credential,token,sizeof(credential));ownerIP=ip;received=needed=txUsed=txSent=0;closing=false;rate=0;rateAt=millis();
  if(!append(reinterpret_cast<uint8_t *>(response),n)){stopPeer();return false;}
  stats.opened++;return true;
}
void remoteStreamTick() {
  if(peer.fd()<0)return;
  if(!peer){stopPeer();return;}
  if(!closing&&!remoteStreamAuthorized(credential,ownerIP)){char reason[28];remoteStreamReason(reason,sizeof(reason));end(1008,false,reason);}
  drain();if(peer.fd()<0||closing)return;
  if(received&&millis()-rxAt>800){stats.partialExpired++;end(1002,true);return;}
  unsigned budget=256;
  while(budget--&&peer.available()) {
    int c=peer.read();if(c<0)return;
    if(!received)rxAt=millis();
    if(received>=sizeof(rx)-1){end(1009,true);return;}
    rx[received++]=c;
    if(received==2) {
      uint8_t opcode=rx[0]&15,code=rx[1]&127;
      if((rx[0]&0xf0)!=0x80||!(rx[1]&128)||code==127||(opcode!=1&&opcode!=8&&opcode!=9&&opcode!=10)||(opcode>=8&&code>=126)){end(1002,true);return;}
      if(code<126)needed=6+code;
    }
    if(received==4&&(rx[1]&127)==126){unsigned n=(rx[2]<<8)|rx[3];if(n<126||n>160){end(1009,true);return;}needed=8+n;}
    if(needed&&received==needed) {
      size_t prefix=(rx[1]&127)==126?8:6,count=needed-prefix;
      if(count>160){end(1009,true);return;}
      for(size_t i=0;i<count;i++)rx[prefix+i]^=rx[prefix-4+i%4];
      remoteTraceReceive(millis()-rxAt);message(rx[0]&15,rx+prefix,count);received=needed=0;return;
    }
  }
}
void remoteStreamStatus(Print &out) {
  out.printf("{\"active\":%s,\"opened\":%u,\"frames\":%u,\"rejected\":%u,\"send_failed\":%u,\"partial_expired\":%u,\"closed\":%u,\"pending_bytes\":%u}",peer?"true":"false",stats.opened,stats.frames,stats.rejected,stats.sendFailed,stats.partialExpired,stats.closed,unsigned(txUsed-txSent));
}
} // namespace os
