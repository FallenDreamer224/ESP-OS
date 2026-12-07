#include "image_ai.h"
#include "studio.h"
#include <esp_system.h>
#include <new>
namespace os {
namespace {
enum Phase:uint8_t {Queued,Submitted,Running,Completed,Failed,Cancelled,Interrupted};
const char *names[]={"queued","submitted","running","completed","failed","cancelled","interrupted"};
struct Job {
  uint32_t id=0,created=0,updated=0,seed=0,ttl=120000,done=0,total=0;
  uint16_t width=0,height=0,steps=0,batch=0;
  Phase phase=Queued;bool cancel=false;
  char reference[33]{},backend[37]{},detail[65]{};
};
struct State {Job jobs[4];char owner[33]{};uint32_t session=0,seen=0,epoch=0;bool usb=false,online=false;};
static_assert(sizeof(State)<=2048,"Image AI fixed queue budget");
State *state=nullptr;App *application=nullptr;uint32_t sequence=0;
StaticSemaphore_t storage;SemaphoreHandle_t mutex=nullptr;
struct Guard {bool held;Guard():held(mutex&&xSemaphoreTake(mutex,pdMS_TO_TICKS(50))==pdTRUE){}~Guard(){if(held)xSemaphoreGive(mutex);}};
bool terminal(Phase p){return p==Completed||p==Failed||p==Cancelled||p==Interrupted;}
bool hex(const char *s,unsigned n){if(strlen(s)!=n)return false;for(unsigned i=0;i<n;i++)if(!((s[i]>='0'&&s[i]<='9')||(s[i]>='a'&&s[i]<='f')))return false;return true;}
bool uuid(const char *s){if(strlen(s)!=36)return false;for(unsigned i=0;i<36;i++){if(i==8||i==13||i==18||i==23){if(s[i]!='-')return false;}else if(!((s[i]>='0'&&s[i]<='9')||(s[i]>='a'&&s[i]<='f')))return false;}return true;}
bool errorCode(const char *s){size_t n=strlen(s);if(!n||n>32)return false;for(size_t i=0;i<n;i++)if(!((s[i]>='a'&&s[i]<='z')||(s[i]>='A'&&s[i]<='Z')||(s[i]>='0'&&s[i]<='9')||s[i]=='_'))return false;return true;}
Job *find(uint32_t id){for(auto &j:state->jobs)if(j.id==id)return &j;return nullptr;}
void emitJob(Print &out,const Job &j){
 out.printf("{\"id\":%u,\"reference\":\"%s\",\"backend_id\":\"%s\",\"state\":\"%s\",\"cancel_requested\":%s,\"width\":%u,\"height\":%u,\"steps\":%u,\"batch\":%u,\"seed\":%u,\"progress_done\":%u,\"progress_total\":%u,\"created_ms\":%u,\"updated_ms\":%u,\"ttl_ms\":%u,\"detail\":\"%s\"}",j.id,j.reference,j.backend,names[j.phase],j.cancel?"true":"false",j.width,j.height,j.steps,j.batch,j.seed,j.done,j.total,j.created,j.updated,j.ttl,j.detail);
}
}
bool imagePrepare(App &app){if(!mutex)mutex=xSemaphoreCreateMutexStatic(&storage);application=&app;state=new(app.arena) State{};state->epoch=esp_random();return mutex;}
void imageRelease(){state=nullptr;application=nullptr;}
void imageWork(App &app){Guard g;if(!g.held||!state)return;uint32_t now=millis();if(state->online&&now-state->seen>20000)state->online=false;for(auto &j:state->jobs)if(j.id&&!terminal(j.phase)&&now-j.updated>j.ttl){j.phase=Interrupted;strcpy(j.detail,"expired");j.updated=now;}app.ticks++;}
void imageDisconnect(Frame &frame){Guard g;if(!g.held||!state||state->session!=frame.session)return;state->session=0;state->online=false;for(auto &j:state->jobs)if(j.id&&!terminal(j.phase)){j.phase=Interrupted;strcpy(j.detail,"transport_lost");j.updated=millis();}}
bool imageCommand(Print &out,Frame &frame,bool usb,unsigned id,const char *cmd,char *a,char *b){
 if(strncmp(cmd,"IA_",3))return false;
 auto done=[&](const char *code){reply(out,id,code);return true;};
 if(!strcmp(cmd,"IA_CAPS")){if(*a||*b)return done("E_INPUT");reply(out,id,"OK","{\"version\":1,\"capacity\":4,\"queue_budget\":2048,\"role\":\"ESP32 coordination; ComfyUI host generation\",\"progress\":\"backend_reported_only\"}");return true;}
 if(!state)return done("E_SERVICE");Guard g;if(!g.held)return done("E_BUSY");
 if(!strcmp(cmd,"IA_BIND")){
  if(*b||!hex(a,32))return done("E_INPUT");
  uint8_t diff=0;for(unsigned i=0;i<32;i++)diff|=state->owner[i]^a[i];
  if(*state->owner&&diff)return done("E_OWNER");
  strcpy(state->owner,a);state->session=frame.session;state->usb=usb;return done("OK");
 }
 if(!state->session||state->session!=frame.session||state->usb!=usb)return done("E_OWNER");
 if(!strcmp(cmd,"IA_LIST")){
  if(*a||*b)return done("E_INPUT");out.printf("{\"v\":1,\"id\":%u,\"ok\":true,\"code\":\"OK\",\"data\":{\"epoch\":%u,\"online\":%s,\"capacity\":4,\"queue_bytes\":%u,\"heap\":%u,\"minimum\":%u,\"largest\":%u,\"stack\":%u,\"jobs\":[",id,state->epoch,state->online?"true":"false",sizeof(State),ESP.getFreeHeap(),ESP.getMinFreeHeap(),ESP.getMaxAllocHeap(),application->highwater.load());bool first=true;for(auto &j:state->jobs)if(j.id){if(!first)out.print(',');emitJob(out,j);first=false;}out.println("]}}");return true;
 }
 if(safeMode&&strcmp(cmd,"IA_CANCEL")&&strcmp(cmd,"IA_STATUS"))return done("E_SAFE_MODE");
 if(!strcmp(cmd,"IA_BACKEND")){if(*b||(strcmp(a,"ON")&&strcmp(a,"OFF")))return done("E_INPUT");state->online=!strcmp(a,"ON");state->seen=millis();return done("OK");}
 if(!strcmp(cmd,"IA_NEW")){
  uint32_t n[6];if(!hex(a,32)||!studioNumbers(b,n,6))return done("E_INPUT");
  if(n[0]<64||n[0]>1024||n[1]<64||n[1]>1024||n[0]%8||n[1]%8||!n[2]||n[2]>100||!n[3]||n[3]>2||n[5]<10||n[5]>600)return done("E_VALUE");
  for(auto &j:state->jobs)if(j.id&&!strcmp(j.reference,a))return done("E_EXISTS");
  Job *slot=nullptr;for(auto &j:state->jobs)if(!j.id){slot=&j;break;}if(!slot)return done("E_QUEUE_FULL");
  *slot=Job{};slot->id=++sequence;if(!slot->id)slot->id=++sequence;slot->created=slot->updated=millis();strcpy(slot->reference,a);slot->width=n[0];slot->height=n[1];slot->steps=n[2];slot->batch=n[3];slot->seed=n[4];slot->ttl=n[5]*1000;
  char data[80];snprintf(data,sizeof(data),"{\"id\":%u,\"epoch\":%u}",slot->id,state->epoch);reply(out,id,"OK",data);return true;
 }
 uint32_t number;if(!studioNumbers(a,&number,1))return done("E_INPUT");auto j=find(number);if(!j)return done("E_NOT_FOUND");
 if(!strcmp(cmd,"IA_STATUS")){if(*b)return done("E_INPUT");out.printf("{\"v\":1,\"id\":%u,\"ok\":true,\"code\":\"OK\",\"data\":",id);emitJob(out,*j);out.println('}');return true;}
 if(!strcmp(cmd,"IA_DROP")){if(*b)return done("E_INPUT");if(!terminal(j->phase))return done("E_BUSY");*j=Job{};return done("OK");}
 if(!strcmp(cmd,"IA_CANCEL")){if(*b)return done("E_INPUT");if(terminal(j->phase))return done("E_STATE");j->cancel=true;if(j->phase==Queued)j->phase=Cancelled;j->updated=millis();return done("OK");}
 if(!strcmp(cmd,"IA_RECON")){if(!uuid(b)||strcmp(j->backend,b))return done("E_VALUE");if(j->phase!=Interrupted)return done("E_STATE");j->phase=Submitted;j->updated=millis();strcpy(j->detail,"reconciled_existing_prompt");return done("OK");}
 if(!strcmp(cmd,"IA_PROGRESS")){uint32_t n[2];if(!studioNumbers(b,n,2)||!n[1]||n[0]>n[1]||n[1]>100000)return done("E_VALUE");if(j->phase!=Running)return done("E_STATE");j->done=n[0];j->total=n[1];j->updated=millis();return done("OK");}
 if(!strcmp(cmd,"IA_STATE")){
  char *detail=strchr(b,':');if(detail)*detail++=0;else detail=b+strlen(b);
  Phase target;bool valid=false;
  if(!strcmp(b,"submitted")){target=Submitted;valid=j->phase==Queued&&state->online&&uuid(detail);}
  else if(!strcmp(b,"running")){target=Running;valid=j->phase==Submitted&&!*detail;}
  else if(!strcmp(b,"completed")){target=Completed;valid=(j->phase==Running||j->phase==Submitted)&&hex(detail,64);}
  else if(!strcmp(b,"failed")){target=Failed;valid=!terminal(j->phase)&&errorCode(detail);}
  else if(!strcmp(b,"cancelled")){target=Cancelled;valid=!terminal(j->phase)&&j->cancel&&!*detail;}
  else if(!strcmp(b,"interrupted")){target=Interrupted;valid=!terminal(j->phase)&&errorCode(detail);}
  else return done("E_VALUE");
  if(!valid)return done("E_STATE");j->phase=target;j->updated=millis();if(target==Submitted)strcpy(j->backend,detail);else if(*detail)strcpy(j->detail,detail);return done("OK");
 }
 return done("E_COMMAND");
}
}
