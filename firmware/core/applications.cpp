#include "os.h"
#include "vault.h"
#include "studio.h"
#include <esp_task_wdt.h>
#include <esp_heap_caps.h>
namespace os {
extern QueueHandle_t events;
App apps[]={
  {{"pulse","Pulse demo",4096,Compute,true}},
  {{"counter","Counter demo",8192,Compute,true}},
  {{"fault-demo","Contained failure demo",4096,Compute,true}},
  {{"oversize-demo","Admission rejection demo",400000,Compute,true}},
  {{"wifi","Local authenticated Wi-Fi",60000,Wifi|Network,true}},
  {{"neural-lab","Neural Lab",4096,Neural,true}}, {{"biosim","BioSim",8192,Bio,true}},
  {{"pixelforge","PixelForge",4096,Pixel,true}}, {{"image-ai","Image AI",2048,ImageAI,true}},
  {{"filevault","FileVault",2048,Vault,true}}, {{"remote-pc","Remote PC",6144,Remote,true}},
  {{"firmware-hub","Firmware Hub",0,Filesystem,false}}, {{"system-center","System Center",0,Usb,false}}
};
const unsigned appCount=sizeof(apps)/sizeof(apps[0]);
bool admit(uint32_t bytes,uint16_t resources) {
  if(resources&Bluetooth || (owners&resources))return false;
  uint32_t extra=((resources&Wifi)&&(owners&(Bio|Pixel|Neural|ImageAI|Remote)))?57344:((resources&(Bio|Pixel|Neural|ImageAI|Remote))&&(owners&Wifi))?49152:0;
  uint32_t needed=bytes+6144+extra; // task stack, TCB, semaphore, allocator allowance
  return needed>=bytes && ESP.getFreeHeap()>needed+settings.floor && ESP.getMaxAllocHeap()>max(bytes,settings.block);
}
static void worker(void *arg) {
  auto &a=*static_cast<App *>(arg);a.observedCore=xPortGetCoreID();
  bool watched=esp_task_wdt_add(nullptr)==ESP_OK;
  while(!a.stop.load()) {
    if(watched)esp_task_wdt_reset();
    if(a.manifest.resources&(Bio|Pixel|Neural|ImageAI|Remote)){studioWork(a);a.highwater=uxTaskGetStackHighWaterMark(nullptr);vTaskDelay(1);continue;}
    uint32_t n=++a.ticks; if(events)xQueueSend(events,&n,0);
    a.highwater=uxTaskGetStackHighWaterMark(nullptr);
    if(!strcmp(a.manifest.id,"fault-demo") && n>=3){a.fault=true;break;}
    vTaskDelay(pdMS_TO_TICKS(50));
  }
  if(watched)esp_task_wdt_delete(nullptr);
  xSemaphoreGive(a.done); vTaskDelete(nullptr);
}
const char *stop(App &a) {
  if(strcmp(a.state,"running"))return "E_STATE";
  if((a.manifest.resources&(Bio|Pixel|Neural|ImageAI|Remote))&&studioBusy(a))return "E_BUSY";
  if(vaultBusy() && (a.manifest.resources&(Vault|Wifi)))return "E_BUSY";
  a.state="stopping";
  if(a.manifest.resources&Vault)vaultStop();
  else if(a.manifest.resources&Wifi)wifiStop();
  else {
    a.stop=true;
    if(xSemaphoreTake(a.done,pdMS_TO_TICKS(1000))!=pdTRUE) {a.state="failed";a.error="E_TASK_TIMEOUT";safeMode=true;log("task_stop_timeout_restart_required");return a.error;}
    a.task=nullptr; vSemaphoreDelete(a.done);a.done=nullptr;
    if(a.manifest.resources&(Bio|Pixel|Neural|ImageAI|Remote))studioRelease(a);
    free(a.arena);a.arena=nullptr;a.ownedBytes=0;
  }
  owners&=~a.manifest.resources; a.state=a.fault?"failed":"stopped"; a.error=a.fault?"E_APP_FAILURE":"OK";
  log(a.fault?"application_failure_contained":"application_stopped"); return "OK";
}
const char *start(App &a) {
  if(!a.manifest.available)return "E_UNAVAILABLE";
  if(safeMode)return "E_SAFE_MODE";
  if(!strcmp(a.state,"running")||a.arena||a.task)return "E_STATE";
  if(!admit(a.manifest.bytes,a.manifest.resources))return "E_RESOURCE";
  a.before=ESP.getFreeHeap(); a.state="starting"; a.error="OK"; a.stop=false;a.fault=false;a.ticks=0;a.observedCore=0xffffffffu;
  owners|=a.manifest.resources;
  bool ok=false;
  if(a.manifest.resources&Vault)ok=vaultStart();
  else if(a.manifest.resources&Wifi)ok=wifiStart();
  else {
    a.arena=heap_caps_malloc(a.manifest.bytes,MALLOC_CAP_8BIT);
    a.done=xSemaphoreCreateBinary();
    if(a.arena && a.done) {
      memset(a.arena,0,a.manifest.bytes);a.ownedBytes=a.manifest.bytes;
      bool creative=a.manifest.resources&(Bio|Pixel|Neural|ImageAI|Remote);
      bool prepared=!creative||studioPrepare(a);
      if(prepared)ok=xTaskCreatePinnedToCore(worker,a.manifest.id,creative?4096:3072,&a,1,&a.task,creative?studioCore(a):0)==pdPASS;
    }
  }
  if(!ok){if(a.manifest.resources&(Bio|Pixel|Neural|ImageAI|Remote))studioRelease(a);a.ownedBytes=0;if(a.manifest.resources&Wifi)wifiStop();if(a.done)vSemaphoreDelete(a.done);a.done=nullptr;free(a.arena);a.arena=nullptr;a.task=nullptr;owners&=~a.manifest.resources;a.state="failed";a.error="E_INIT";log("application_init_failed");return a.error;}
  a.after=ESP.getFreeHeap();a.state="running";log("application_started");return "OK";
}
void appsTick(){ for(unsigned i=0;i<appCount;i++)if(apps[i].fault && !strcmp(apps[i].state,"running"))stop(apps[i]); }
void listApps(Print &out) {
  out.print('[');
  for(unsigned i=0;i<appCount;i++){auto &a=apps[i];if(i)out.print(',');out.printf("{\"id\":\"%s\",\"name\":\"%s\",\"available\":%s,\"state\":\"%s\",\"error\":\"%s\",\"arena_bytes\":%u,\"heap_request\":%u,\"resources\":%u,\"ticks\":%u,\"stack_highwater\":%u,\"heap_before\":%u,\"heap_after\":%u}",a.manifest.id,a.manifest.name,a.manifest.available?"true":"false",a.state,a.error,a.ownedBytes,a.manifest.bytes,a.manifest.resources,a.ticks.load(),a.highwater.load(),a.before,a.after);}
  out.print(']');
}
}
