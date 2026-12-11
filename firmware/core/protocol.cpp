#include "os.h"
#include "vault.h"
#include "studio.h"
#include "remote_pc.h"
#include "wireless.h"
#include <esp_mac.h>
#include <errno.h>
namespace os {
extern char apName[33],apPassword[33];
void reply(Print &out,unsigned id,const char *code,const char *json) {out.printf("{\"v\":1,\"id\":%u,\"ok\":%s,\"code\":\"%s\",\"data\":%s}\n",id,!strcmp(code,"OK")?"true":"false",code,json);}
void dispatch(Print &out,Frame &frame,bool usb,unsigned id,char *cmd,char *a,char *b) {
  struct Syntax {const char *command;unsigned arguments;};
  static constexpr Syntax syntax[]={{"AUTH",1},{"HELLO",1},{"PING",0},{"STATUS",0},{"APPS",0},{"LOGS",0},{"START",1},{"STOP",1},{"SET",2},{"FS_CHECK",0},{"NETKEY",0},{"SAFE",1},{"RESTART",0},{"WDT_TEST",1}};
  for(auto &s:syntax)if(!strcmp(cmd,s.command)) {
    unsigned count=(*a?1:0)+(*b?1:0);
    if(count!=s.arguments){reply(out,id,"E_INPUT");return;}
  }
  if(!usb && !frame.authenticated) {
    uint8_t diff=0;for(unsigned i=0;i<32;i++)diff|=settings.key[i]^(i<strlen(a)?a[i]:0);
    bool ok=!strcmp(cmd,"AUTH")&&strlen(a)==32&&!diff;
    if(!ok)frame.failures++;frame.authenticated=ok;reply(out,id,ok?"OK":"E_AUTH");return;
  }
  if(!strcmp(cmd,"HELLO")) {
    if(strcmp(a,"1")){reply(out,id,"E_VERSION");return;}
    vaultDisconnect(frame);studioDisconnect(frame);frame.session=esp_random();if(!frame.session)frame.session=1;frame.hello=true; uint8_t mac[6];esp_read_mac(mac,ESP_MAC_WIFI_STA);
    char data[600];snprintf(data,sizeof(data),"{\"device\":\"%02x%02x%02x%02x%02x%02x\",\"firmware\":\"2.0.0-dev\",\"protocol\":1,\"max_request\":192,\"max_response\":4096,\"capabilities\":[\"apps\",\"telemetry\",\"logs\",\"settings\",\"filesystem_check\",\"wifi_auth\",\"safe_mode\",\"filevault\",\"chunk64\",\"net_rotation\",\"biosim\",\"pixelforge\",\"asset1536\",\"neural_lab\",\"nn05\",\"image_ai\",\"remote_pc\",\"remote_tick\",\"remote_stream\",\"remote_diag\",\"pixelforge11\",\"pixelforge20\",\"pixel_rle8\"]}",mac[0],mac[1],mac[2],mac[3],mac[4],mac[5]);reply(out,id,"OK",data);return;
  }
  if(!frame.hello){reply(out,id,"E_HANDSHAKE");return;}
  if(remoteCommand(out,frame,usb,id,cmd,a,b)||studioCommand(out,frame,usb,id,cmd,a,b)||vaultCommand(out,frame,usb,id,cmd,a,b)||wirelessCommand(out,usb,id,cmd,a,b))return;
  if(!strcmp(cmd,"PING")){reply(out,id,"OK");return;}
  if(!strcmp(cmd,"STATUS")||!strcmp(cmd,"APPS")||!strcmp(cmd,"LOGS")) {
    out.printf("{\"v\":1,\"id\":%u,\"ok\":true,\"code\":\"OK\",\"data\":",id);
    if(!strcmp(cmd,"STATUS"))telemetry(out);else if(!strcmp(cmd,"APPS"))listApps(out);else logs(out);out.println('}');return;
  }
  if(!strcmp(cmd,"START")||!strcmp(cmd,"STOP")) {
    // A network client cannot tear down its own transport while replying.
    if(!usb&&!strcmp(a,"wifi")){reply(out,id,"E_TRANSPORT");return;}
    for(unsigned i=0;i<appCount;i++)if(!strcmp(a,apps[i].manifest.id)){const char *code=!strcmp(cmd,"START")?start(apps[i]):stop(apps[i]);if(!strcmp(code,"E_RESOURCE")){char data[180];snprintf(data,180,"{\"reason\":\"%s\",\"heap\":%u,\"largest\":%u,\"requested\":%u,\"floor\":%u}",(owners&apps[i].manifest.resources)?"exclusive_resource":"memory_safety_margin",ESP.getFreeHeap(),ESP.getMaxAllocHeap(),apps[i].manifest.bytes,settings.floor);reply(out,id,code,data);}else reply(out,id,code);return;}
    reply(out,id,"E_NOT_FOUND");return;
  }
  if(!strcmp(cmd,"SET")){reply(out,id,configure(a,b)?"OK":"E_VALUE");return;}
  if(!strcmp(cmd,"FS_CHECK")){reply(out,id,fsCheck()?"OK":"E_FS");return;}
  if(!strcmp(cmd,"NETKEY")) { if(!usb){reply(out,id,"E_USB_ONLY");return;} char data[180];snprintf(data,sizeof(data),"{\"token\":\"%s\",\"ssid\":\"%s\",\"password\":\"%s\",\"port\":7341}",settings.key,apName,apPassword);reply(out,id,"OK",data);return; }
  if(!strcmp(cmd,"SAFE")) {
    if(strcmp(a,"CLEAR")&&strcmp(a,"ON")){reply(out,id,"E_VALUE");return;}
    if(!usb || (!strcmp(a,"CLEAR")&&!fsReady)){reply(out,id,"E_USB_ONLY");return;}
    vaultAbort();studioAbort();for(unsigned i=0;i<appCount;i++)if(!strcmp(apps[i].state,"running"))stop(apps[i]);
    Preferences p;bool ok=p.begin("esp-os-core",false);if(ok){ok=p.putBool("safe",!strcmp(a,"ON"))==1;p.end();}if(ok)safeMode=!strcmp(a,"ON");reply(out,id,ok?"OK":"E_NVS");log("safe_mode_changed");return;
  }
  if(!strcmp(cmd,"RESTART")||!strcmp(cmd,"WDT_TEST")) {
    if(!usb){reply(out,id,"E_USB_ONLY");return;}
    if(!strcmp(cmd,"WDT_TEST")&&strcmp(a,"CONFIRM")){reply(out,id,"E_VALUE");return;}
    vaultAbort();studioAbort();for(unsigned i=0;i<appCount;i++)if(!strcmp(apps[i].state,"running"))stop(apps[i]);
    reply(out,id,"OK");Serial.flush();
    if(!strcmp(cmd,"WDT_TEST")){log("watchdog_test_armed");while(true)delay(10);}
    delay(100);ESP.restart();
  }
  reply(out,id,"E_COMMAND");
}
void consume(Stream &channel,Frame &f,bool usb) {
  if((f.used||f.overflow)&&millis()-f.last>1500){f.used=0;f.overflow=false;log("incomplete_frame_discarded");}
  unsigned budget=256;
  while(budget-- && channel.available()) {
    char c=channel.read();f.last=millis();if(c=='\r')continue;
    if(c=='\n') {
      f.text[f.used]=0;unsigned id=0;char idText[12]={},cmd[24]={},a[81]={},b[130]={},extra[2]={};
      int fields=sscanf(f.text,"%11s %23s %80s %129s %1s",idText,cmd,a,b,extra);
      errno=0;char *end=nullptr;unsigned long n=strtoul(idText,&end,10);id=n;
      bool number=isdigit(idText[0])&&end&&!*end&&n>0&&errno!=ERANGE;
      if(f.overflow)reply(channel,number?id:0,"E_FRAME");
      else if(!number||fields<2||fields>4)reply(channel,number?id:0,"E_INPUT");
      else dispatch(channel,f,usb,id,cmd,a,b);
      f.used=0;f.overflow=false;
    } else if(c<32||c>126){f.overflow=true;}
    else if(f.used<FrameMax&&!f.overflow)f.text[f.used++]=c;
    else f.overflow=true;
  }
}
}
