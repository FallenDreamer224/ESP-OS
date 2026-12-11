#include "os.h"
#include "vault.h"
#include "studio.h"
#include "remote_pc.h"
#include "wireless.h"
#include <esp_system.h>
#include <esp_mac.h>
#include <esp_task_wdt.h>
#include <esp_heap_caps.h>
namespace os {
Settings settings;
bool safeMode=false, fsReady=false, watchdogReady=false;
uint16_t owners=Filesystem|Usb;
static Log ring[24]; static unsigned logHead=0,logCount=0;
static StaticQueue_t eventControl; static uint8_t eventStorage[16*sizeof(uint32_t)];
QueueHandle_t events=nullptr;
static Frame usbFrame;
void log(const char *message) {
  auto &r=ring[logHead]; r.time=millis(); snprintf(r.message,sizeof(r.message),"%s",message);
  logHead=(logHead+1)%24; if(logCount<24) logCount++;
}
void logs(Print &out) {
  out.print('[');
  unsigned count=min(logCount,12u);
  for(unsigned i=0;i<count;i++) { auto &r=ring[(logHead+24-count+i)%24]; if(i)out.print(','); out.printf("{\"ms\":%u,\"text\":\"%s\"}",r.time,r.message); }
  out.print(']');
}
bool configure(const char *key,const char *value) {
  Preferences p; if(!p.begin("esp-os-core",false)) return false;
  bool ok=false;
  if(!strcmp(key,"label")) { ok=*value && strlen(value)<=32; for(auto c=value;*c;c++)ok=ok && (isalnum(*c)||*c=='_'); if(ok){ok=p.putString("label",value)==strlen(value); if(ok)snprintf(settings.label,33,"%s",value);} }
  else if(!strcmp(key,"floor")||!strcmp(key,"block")) {
    char *end=nullptr; auto n=strtoul(value,&end,10); ok=*value && !*end && n>=(!strcmp(key,"floor")?32768u:16384u) && n<=200000;
    if(ok) { ok=p.putUInt(key,n)==4; if(ok){if(!strcmp(key,"floor"))settings.floor=n; else settings.block=n;} }
  }
  p.end(); if(ok)log("configuration_saved"); return ok;
}
void boot() {
  Preferences p;
  bool opened=p.begin("esp-os-core",false);
  if(opened) {
    settings.boots=p.getUInt("boots",0)+1; p.putUInt("boots",settings.boots);
    settings.floor=p.getUInt("floor",65536); settings.block=p.getUInt("block",32768);
    p.getString("label","ESP32").toCharArray(settings.label,33);
    p.getString("key","").toCharArray(settings.key,33);
    if(strlen(settings.key)!=32) { uint8_t r[16]; esp_fill_random(r,16); for(int i=0;i<16;i++)snprintf(settings.key+2*i,3,"%02x",r[i]); p.putString("key",settings.key); }
    settings.safe=p.getBool("safe",false);
    safeMode=settings.safe || p.getBool("booting",false) || esp_reset_reason()==ESP_RST_TASK_WDT || esp_reset_reason()==ESP_RST_PANIC;
    p.putBool("booting",true);
  } else safeMode=true;
  fsReady=LittleFS.begin(false);
  vaultBoot(); wirelessLoad();
  safeMode=safeMode || !fsReady;
  events=xQueueCreateStatic(16,sizeof(uint32_t),eventStorage,&eventControl);
  esp_task_wdt_config_t config={}; config.timeout_ms=4000; config.idle_core_mask=3; config.trigger_panic=true;
  auto error=esp_task_wdt_reconfigure(&config);
  if(error==ESP_ERR_INVALID_STATE) error=esp_task_wdt_init(&config);
  watchdogReady=error==ESP_OK && esp_task_wdt_add(nullptr)==ESP_OK;
  if(!watchdogReady)safeMode=true;
  if(opened){p.putBool("booting",false);p.end();}
  log(safeMode?"boot_safe_mode":"boot_ready");
  Serial.println("{\"event\":\"boot\",\"firmware\":\"2.0.0-dev\",\"protocol\":1}");
}
bool fsCheck() {
  if(!fsReady||vaultBusy())return false;
  auto f=LittleFS.open("/core-check.tmp","w"); bool ok=f && f.print(settings.label)==strlen(settings.label); f.close();
  auto r=LittleFS.open("/core-check.tmp","r"); ok=ok && r && r.readString()==settings.label; r.close();
  if(ok)ok=LittleFS.rename("/core-check.tmp","/core-state.txt");
  return ok;
}
void telemetry(Print &out) {
  uint32_t high=uxTaskGetStackHighWaterMark(nullptr);
  out.printf("{\"firmware\":\"2.0.0-dev\",\"protocol\":1,\"uptime_ms\":%lu,\"boots\":%u,\"cpu_mhz\":%u,\"cores\":%u,\"model\":\"%s\",\"revision\":%u,\"heap\":%u,\"minimum\":%u,\"largest\":%u,\"heap_total\":%u,\"heap_integrity\":%s,\"flash\":%u,\"fs_total\":%u,\"fs_used\":%u,\"fs_ready\":%s,\"safe_mode\":%s,\"watchdog\":%s,\"reset_reason\":%u,\"tasks\":%u,\"loop_stack_highwater\":%u,\"wifi\":%s,\"bluetooth\":false,\"owners\":%u,\"event_pending\":%u,\"label\":\"%s\",\"floor\":%u,\"block\":%u}",millis(),settings.boots,ESP.getCpuFreqMHz(),ESP.getChipCores(),ESP.getChipModel(),ESP.getChipRevision(),ESP.getFreeHeap(),ESP.getMinFreeHeap(),ESP.getMaxAllocHeap(),ESP.getHeapSize(),heap_caps_check_integrity_all(false)?"true":"false",ESP.getFlashChipSize(),fsReady?LittleFS.totalBytes():0,fsReady?LittleFS.usedBytes():0,fsReady?"true":"false",safeMode?"true":"false",watchdogReady?"true":"false",esp_reset_reason(),uxTaskGetNumberOfTasks(),high,(owners&Wifi)?"true":"false",owners,events?uxQueueMessagesWaiting(events):0,settings.label,settings.floor,settings.block);
}
void tick() {
  if(watchdogReady)esp_task_wdt_reset();
  consume(Serial,usbFrame,true);
  networkTick(); remoteTick(); vaultTick(); studioTick(); appsTick();
  uint32_t event;
  for(unsigned i=0;i<4 && events && xQueueReceive(events,&event,0)==pdTRUE;i++) if(!(event%20))log("application_heartbeat");
}
}
