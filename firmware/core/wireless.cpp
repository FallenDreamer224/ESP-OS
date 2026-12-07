#include "wireless.h"
#include "vault.h"
namespace os {
char apName[33]="ESP-OS-Core";
char apPassword[33]{};
static bool validName(const char *s){if(!*s||strlen(s)>32)return false;for(;*s;s++)if(!isalnum(*s)&&*s!='-'&&*s!='_')return false;return true;}
void wirelessLoad(){Preferences p;if(p.begin("esp-os-core",false)){p.getString("ssid","ESP-OS-Core").toCharArray(apName,33);char pair[65]{};p.getString("network","").toCharArray(pair,65);if(strlen(pair)!=64){memcpy(pair,settings.key,32);uint8_t random[16];esp_fill_random(random,16);for(unsigned i=0;i<16;i++)snprintf(pair+32+2*i,3,"%02x",random[i]);p.putString("network",pair);}memcpy(settings.key,pair,32);settings.key[32]=0;memcpy(apPassword,pair+32,32);apPassword[32]=0;p.end();}}
void wirelessInfo(Print &out){out.printf("{\"ssid\":\"%s\",\"active\":%s,\"ip\":\"%s\",\"clients\":%u,\"port\":7341,\"mode\":\"access_point\",\"tls\":false}",apName,(owners&Wifi)?"true":"false",(owners&Wifi)?WiFi.softAPIP().toString().c_str():"",(owners&Wifi)?WiFi.softAPgetStationNum():0);}
bool wirelessCommand(Print &out,bool usb,unsigned id,const char *cmd,const char *a,const char *b){
  if(!strcmp(cmd,"NETINFO")){if(*a||*b){reply(out,id,"E_INPUT");return true;}out.printf("{\"v\":1,\"id\":%u,\"ok\":true,\"code\":\"OK\",\"data\":",id);wirelessInfo(out);out.println('}');return true;}
  if(strcmp(cmd,"NETCONFIG")&&strcmp(cmd,"NETROTATE"))return false;
  if(!usb){reply(out,id,"E_USB_ONLY");return true;}
  if(owners&Wifi||vaultBusy()){reply(out,id,"E_BUSY");return true;}
  if((!strcmp(cmd,"NETCONFIG")&&(!validName(a)||*b))||(!strcmp(cmd,"NETROTATE")&&(strcmp(a,"CONFIRM")||*b))){reply(out,id,"E_VALUE");return true;}
  Preferences p;if(!p.begin("esp-os-core",false)){reply(out,id,"E_NVS");return true;}
  bool ok=false;
  if(!strcmp(cmd,"NETCONFIG")){ok=!strcmp(a,apName)||p.putString("ssid",a)==strlen(a);if(ok)snprintf(apName,33,"%s",a);}
  else {uint8_t random[32];char pair[65];esp_fill_random(random,32);for(unsigned i=0;i<32;i++)snprintf(pair+2*i,3,"%02x",random[i]);ok=p.putString("network",pair)==64;if(ok){memcpy(settings.key,pair,32);settings.key[32]=0;memcpy(apPassword,pair+32,32);apPassword[32]=0;}}
  p.end();log("wireless_configuration_updated");reply(out,id,ok?"OK":"E_NVS");return true;
}
}
