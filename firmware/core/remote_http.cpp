#include "remote_pc.h"
#include "remote_stream.h"
#include <esp_wifi.h>
#include "remote_assets.h"
#include <sys/socket.h>
#include <errno.h>

namespace os { namespace {
WiFiServer server(7342);
WiFiClient client, waiting[3];
uint32_t waitingAt[3]{};
bool waitingWarm[3]{};
bool listening=false;
size_t used=0, expected=0;
uint32_t accepted=0,requestAt=0;
bool warm=false;
const char *assetPending=nullptr;size_t assetSize=0,assetSent=0;uint32_t assetAt=0;bool assetKeep=false;
constexpr const char *Origin="http://192.168.4.1:7342";
struct Metrics {
  uint32_t accepted=0, idleExpired=0, partialExpired=0, requests=0;
  uint32_t rejected=0, sendFailed=0, lastWait=0, lastUs=0, maxUs=0;
  uint32_t waitingExpired=0,activeExpired=0;
  uint16_t lastStatus=0;
  uint8_t lastEndpoint=0, maxSockets=0;
} metrics;

class Output:public Print {
  uint32_t begun=millis();
  uint8_t bytes[256];
  size_t used=0;
  bool failed=false;
  bool drain() {
    size_t sent=0;
    while(sent<used&&!failed) {
      if(millis()-begun>500) {failed=true;break;}
      int n=::send(client.fd(),bytes+sent,used-sent,MSG_DONTWAIT);
      if(n>0)sent+=n;
      else if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK))failed=true;
      else failed=true;
    }
    used=0;
    return !failed;
  }
public:
  size_t write(uint8_t b)override {return write(&b,1);}
  size_t write(const uint8_t *p,size_t n)override {
    size_t copied=0;
    while(copied<n&&!failed) {
      size_t count=std::min(n-copied,sizeof(bytes)-used);
      memcpy(bytes+used,p+copied,count);used+=count;copied+=count;
      if(used==sizeof(bytes))drain();
    }
    return copied;
  }
  bool finish() {drain();if(failed)metrics.sendFailed++;return !failed;}
};

// Response storage uses spare bytes of the existing 6144-byte Remote arena.
// Explicit framing lets the browser finish without waiting for socket teardown.
class Body:public Print {
  char *data;
public:
  size_t used=0;
  bool overflow=false;
  explicit Body(char *p):data(p) {data[0]=0;}
  size_t write(uint8_t b)override {return write(&b,1);}
  size_t write(const uint8_t *p,size_t n)override {
    if(n>2047-used) {overflow=true;return 0;}
    memcpy(data+used,p,n);used+=n;data[used]=0;return n;
  }
};

void headers(Print &out,unsigned status,const char *type,size_t length,bool keep=false) {
  metrics.lastStatus=status;
  out.printf("HTTP/1.1 %u %s\r\nContent-Type: %s\r\nContent-Length: %u\r\nConnection: %s\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\nReferrer-Policy: no-referrer\r\nContent-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self' ws://192.168.4.1:7342; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'\r\nPermissions-Policy: camera=(), microphone=(), geolocation=()\r\n\r\n",status,status==200?"OK":"Rejected",type,unsigned(length),keep?"keep-alive":"close");
}
void reject(unsigned status) {
  metrics.rejected++;
  constexpr const char *body="{\"ok\":false,\"code\":\"E_HTTP\"}";
  Output out;headers(out,status,"application/json",strlen(body));out.print(body);out.finish();
}
bool headerLength(const char *buffer,size_t &length) {
  const char *end=strstr(buffer,"\r\n\r\n");if(!end)return false;
  length=end-buffer+4;return true;
}
bool parseLength(char *buffer,size_t &length) {
  char *p=strstr(buffer,"\r\n");if(!p)return false;p+=2;
  bool found=false;length=0;
  while(*p&&strncmp(p,"\r\n",2)) {
    char *end=strstr(p,"\r\n");if(!end)return false;
    if(!strncasecmp(p,"Content-Length:",15)) {
      if(found)return false;found=true;
      char *v=p+15;while(*v==' ')v++;
      if(!isdigit(*v))return false;
      char *tail;unsigned long n=strtoul(v,&tail,10);
      if(tail!=end||n>160||tail==v)return false;length=n;
    }
    if(!strncasecmp(p,"Transfer-Encoding:",18)||!strncasecmp(p,"Expect:",7))return false;
    p=end+2;
  }
  return true;
}
uint8_t endpoint(const char *path) {
  const char *names[]={"/","/style.css","/app.js","/hello","/pair","/claim","/status","/action","/cancel","/disconnect","/beat","/stream"};
  for(unsigned i=0;i<12;i++)if(!strcmp(path,names[i]))return i+1;
  return 0;
}
bool handle(char *buffer,size_t head,size_t body) {
  metrics.requests++;
  char *end=strstr(buffer,"\r\n");if(!end){reject(400);return false;}*end=0;
  char method[8]{},path[40]{},version[12]{},extra[2]{};
  if(sscanf(buffer,"%7s %39s %11s %1s",method,path,version,extra)!=3||strcmp(version,"HTTP/1.1")||strchr(path,'?')||strchr(path,'#')){reject(400);return false;}
  metrics.lastEndpoint=endpoint(path);
  bool host=false,origin=false,keep=true,upgrade=false,connectionUpgrade=false,streamVersion=false;
  char streamNonce[25]{},protocols[80]{};unsigned upgradeCount=0,connectionCount=0,versionCount=0,nonceCount=0,protocolCount=0;
  char authorization[33]{};
  unsigned hostCount=0,originCount=0,authCount=0;
  char *p=end+2;
  while(*p&&strncmp(p,"\r\n",2)) {
    char *next=strstr(p,"\r\n");if(!next){reject(400);return false;}*next=0;
    char *colon=strchr(p,':');if(!colon||p[0]==' '||p[0]=='\t'){reject(400);return false;}
    *colon++=0;while(*colon==' ')colon++;
    if(!strcasecmp(p,"Host")){host=!strcmp(colon,"192.168.4.1:7342");hostCount++;}
    if(!strcasecmp(p,"Origin")){origin=!strcmp(colon,Origin);originCount++;}
    if(!strcasecmp(p,"Connection")){connectionCount++;char fields[80];strlcpy(fields,colon,sizeof(fields));char *save=nullptr;for(char *q=strtok_r(fields,", ",&save);q;q=strtok_r(nullptr,", ",&save)){if(!strcasecmp(q,"close"))keep=false;if(!strcasecmp(q,"Upgrade"))connectionUpgrade=true;}}
    if(!strcasecmp(p,"Upgrade")){upgradeCount++;upgrade=!strcasecmp(colon,"websocket");}
    if(!strcasecmp(p,"Sec-WebSocket-Version")){versionCount++;streamVersion=!strcmp(colon,"13");}
    if(!strcasecmp(p,"Sec-WebSocket-Key")){nonceCount++;if(strlen(colon)==24)strlcpy(streamNonce,colon,sizeof(streamNonce));}
    if(!strcasecmp(p,"Sec-WebSocket-Protocol")){protocolCount++;if(strlen(colon)<sizeof(protocols))strlcpy(protocols,colon,sizeof(protocols));}
    if(!strcasecmp(p,"Authorization")){authCount++;if(!strncmp(colon,"Bearer ",7)&&strlen(colon+7)==32)strlcpy(authorization,colon+7,33);}
    p=next+2;
  }
  if(!host||hostCount!=1||originCount>1||authCount>1){reject(403);return false;}
  bool get=!strcmp(method,"GET"),post=!strcmp(method,"POST");
  if((!get&&!post)||(post&&(!origin||originCount!=1))||(get&&body)){reject(403);return false;}
  if(get&&!strcmp(path,"/stream")) {
    const char *secret=nullptr;constexpr const char *name="esp-os-remote-v1";size_t length=strlen(name);
    if(!strncmp(protocols,name,length)&&protocols[length]==','){secret=protocols+length+1;while(*secret==' ')secret++;if(strncmp(secret,"auth.",5))secret=nullptr;else secret+=5;}
    if(body||!origin||originCount!=1||authCount||!upgrade||upgradeCount!=1||!connectionUpgrade||connectionCount!=1||!streamVersion||versionCount!=1||nonceCount!=1||protocolCount!=1||!secret||strlen(secret)!=32){reject(403);return false;}
    if(!remoteStreamStart(client,streamNonce,secret,uint32_t(client.remoteIP()))){reject(403);return false;}
    metrics.lastStatus=101;return false;
  }
  if(upgradeCount||nonceCount||versionCount||protocolCount){reject(400);return false;}
  if(get) {
    const char *asset=nullptr,*type="text/plain";
    if(!strcmp(path,"/")){asset=remoteHTML;type="text/html; charset=utf-8";}
    else if(!strcmp(path,"/app.js")){asset=remoteJS;type="text/javascript; charset=utf-8";}
    else if(!strcmp(path,"/style.css")){asset=remoteCSS;type="text/css; charset=utf-8";}
    if(!asset){reject(404);return false;}
    Output out;headers(out,200,type,strlen(asset),keep);if(!out.finish())return false;assetPending=asset;assetSize=strlen(asset);assetSent=0;assetAt=millis();assetKeep=keep;return true;
  } else {
    char *response=remoteHttpBody();Body output(response);
    bool measured=!strcmp(path,"/action")||!strcmp(path,"/beat")||!strcmp(path,"/status")||!strcmp(path,"/cancel")||!strcmp(path,"/disconnect");uint32_t sequence=uint32_t(strtoul(buffer+head,nullptr,10)),began=micros();
    remoteWeb(output,path,authorization,buffer+head,uint32_t(client.remoteIP()));if(measured)remoteTraceReply(sequence,micros()-began);
    if(output.overflow){reject(500);return false;}
    Output out;headers(out,200,"application/json",output.used,keep);out.write(reinterpret_cast<const uint8_t *>(response),output.used);bool sent=out.finish();if(sent&&measured)remoteTraceSent();return sent&&keep;
  }
}
} // namespace

void remoteRadioStatus(Print &out) {
  uint8_t channel=0;wifi_second_chan_t secondary;wifi_bandwidth_t bandwidth;int8_t power=0;wifi_ps_type_t ps;
  int ch=esp_wifi_get_channel(&channel,&secondary)==ESP_OK?int(channel):-1;
  int bw=esp_wifi_get_bandwidth(WIFI_IF_AP,&bandwidth)==ESP_OK?int(bandwidth):-1;
  int tx=esp_wifi_get_max_tx_power(&power)==ESP_OK?int(power):-1;
  int sleep=esp_wifi_get_ps(&ps)==ESP_OK?int(ps):-1;
  wifi_sta_list_t stations{};int clients=esp_wifi_ap_get_sta_list(&stations)==ESP_OK?int(stations.num):-1;
  out.printf("{\"channel\":%d,\"bandwidth_enum\":%d,\"tx_power_quarter_dbm\":%d,\"station_power_save_enum\":%d,\"clients\":%d,\"client_rssi_dbm\":",ch,bw,tx,sleep,clients);
  if(clients>0)out.print(int(stations.sta[0].rssi));else out.print("null");out.print('}');
}
void remoteHttpStatus(Print &out) {
  unsigned count=bool(client)+remoteStreamConnected();for(auto &peer:waiting)count+=bool(peer);
  out.printf("{\"accepted\":%u,\"idle_expired\":%u,\"partial_expired\":%u,\"requests\":%u,\"rejected\":%u,\"send_failed\":%u,\"last_wait_ms\":%u,\"last_handler_us\":%u,\"max_handler_us\":%u,\"last_status\":%u,\"last_endpoint\":%u,\"sockets\":%u,\"max_sockets\":%u,\"socket_limit\":4,\"waiting_expired\":%u,\"active_idle_expired\":%u,\"stream\":",metrics.accepted,metrics.idleExpired,metrics.partialExpired,metrics.requests,metrics.rejected,metrics.sendFailed,metrics.lastWait,metrics.lastUs,metrics.maxUs,metrics.lastStatus,metrics.lastEndpoint,count,metrics.maxSockets,metrics.waitingExpired,metrics.activeExpired);remoteStreamStatus(out);out.print(",\"radio\":");remoteRadioStatus(out);out.print('}');
}
void remoteHttpStop() {
  remoteStreamStop();client.stop();for(auto &peer:waiting)peer.stop();server.end();
  listening=false;warm=false;assetPending=nullptr;assetSize=assetSent=0;used=expected=0;
}
void remoteHttpTick() {
  char *buffer=remoteHttpBuffer();
  if(!buffer||!(owners&Wifi)||WiFi.getMode()!=WIFI_AP){if(listening)remoteHttpStop();return;}
  if(!listening){server.begin();server.setNoDelay(true);listening=true;}
  if(remoteStreamPending())return; // Shared body arena remains pinned until stream TX completes.
  // Stream static program-Flash assets without blocking USB input polling.
  // One 1024-byte nonblocking attempt per Core tick; finite total lifetime.
  if(assetPending) {
    if(!client||millis()-assetAt>3000){metrics.sendFailed++;client.stop();assetPending=nullptr;return;}
    size_t count=std::min(size_t(1024),assetSize-assetSent);
    int written=::send(client.fd(),assetPending+assetSent,count,MSG_DONTWAIT);
    if(written>0)assetSent+=written;
    else if(written==0||(errno!=EAGAIN&&errno!=EWOULDBLOCK)){metrics.sendFailed++;client.stop();assetPending=nullptr;return;}
    if(assetSent==assetSize){assetPending=nullptr;if(assetKeep){accepted=millis();warm=true;}else client.stop();}
    return;
  }
  // Browsers may pre-open empty sockets. Keep a fixed small pending set and
  // select a socket with bytes, instead of serially waiting 800ms on each idle one.
  unsigned occupied=bool(client)+remoteStreamConnected();for(auto &peer:waiting)occupied+=bool(peer);
  for(unsigned i=0;i<3;i++) {
    if(waiting[i]&&!waiting[i].available()&&millis()-waitingAt[i]>(waitingWarm[i]?3000:800)){waiting[i].stop();metrics.idleExpired++;metrics.waitingExpired++;occupied--;}
    if(!waiting[i]&&occupied<4) {
      waiting[i].stop();auto next=server.accept();
      if(next){waiting[i]=next;waiting[i].setNoDelay(true);waitingAt[i]=millis();waitingWarm[i]=false;metrics.accepted++;occupied++;}
    }
  }
  if(!client) {
    client.stop();
    for(unsigned i=0;i<3;i++)if(waiting[i]&&waiting[i].available()) {
      client=waiting[i];waiting[i]=WiFiClient();accepted=waitingAt[i];warm=waitingWarm[i];waitingWarm[i]=false;used=expected=0;buffer[0]=0;break;
    }
  }
  // An idle persistent client yields to another connection with a ready request.
  // Never switch while a partial request occupies the one bounded parser.
  if(client&&!used&&!client.available()) {
    for(unsigned i=0;i<3;i++)if(waiting[i]&&waiting[i].available()) {
      WiFiClient previous=client;uint32_t previousAt=accepted;bool previousWarm=warm;client=waiting[i];waiting[i]=previous;
      accepted=waitingAt[i];warm=waitingWarm[i];waitingAt[i]=previousAt;waitingWarm[i]=previousWarm;break;
    }
  }
  unsigned sockets=bool(client)+remoteStreamConnected();for(auto &peer:waiting)sockets+=bool(peer);
  metrics.maxSockets=std::max(unsigned(metrics.maxSockets),sockets);
  if(!client)return;
  if((used&&millis()-requestAt>800)||(!used&&!client.available()&&millis()-accepted>(warm?3000:800))){client.stop();if(used)metrics.partialExpired++;else{metrics.idleExpired++;metrics.activeExpired++;}used=0;return;}
  unsigned budget=512;
  while(budget--&&client.available()) {
    int c=client.read();if(c<0)return;if(c==0||used>=1535){reject(413);client.stop();used=0;return;}
    if(!used)requestAt=millis();buffer[used++]=c;buffer[used]=0;
    size_t head;
    if(headerLength(buffer,head)&&!expected) {
      size_t length;
      if(!parseLength(buffer,length)||head>1200||head+length>1535){reject(413);client.stop();used=0;return;}
      expected=head+length;
    }
    if(expected&&used==expected) {
      size_t head;headerLength(buffer,head);metrics.lastWait=millis()-accepted;
      uint32_t start=micros();bool keep=handle(buffer,head,expected-head);
      metrics.lastUs=micros()-start;metrics.maxUs=std::max(metrics.maxUs,metrics.lastUs);
      if(assetPending){used=expected=0;return;}
      if(keep){accepted=millis();warm=true;}else client.stop();used=expected=0;return;
    }
  }
}
} // namespace os
