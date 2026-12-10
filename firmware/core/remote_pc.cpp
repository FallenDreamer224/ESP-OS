#include "remote_pc.h"
#include "remote_stream.h"
#include "remote_diagnostics.h"
#include "studio.h"
#include <new>
#include <errno.h>
namespace os { namespace {
enum {Mouse=1,Keyboard=2,Media=4,Presentation=8,Launcher=16,Monitor=32};
struct Action {uint32_t id=0,created=0,delivered=0;uint8_t phase=0;char payload[104]{};};
struct Entry {char id[9]{},name[33]{};};
struct State {
 RemoteDiagnostics diagnostics;Action actions[8];Entry entries[8];char key[33]{},nonce[33]{},token[33]{},reason[28]="disabled",telemetry[240]="null";
 uint32_t hostSession=0,hostSeen=0,controllerSeen=0,pending=0,pendingAt=0,pendingIP=0,session=0,expires=0,codeUntil=0,code=0,lastSeq=0,rateAt=0,rate=0,next=0,accepted=0,aggregated=0,dropped=0,acked=0,lastAck=0,telemetryAt=0;
 uint8_t permissions=0,ceiling=0,failures=0;bool enabled=false,active=false,claimed=false;
};
static_assert(sizeof(State)+1536+2048<=6144,"Remote arena budget");
State *state=nullptr;App *app=nullptr;StaticSemaphore_t storage;SemaphoreHandle_t mutex=nullptr;
struct Guard {bool held;Guard():held(mutex&&xSemaphoreTake(mutex,pdMS_TO_TICKS(20))==pdTRUE){}~Guard(){if(held)xSemaphoreGive(mutex);}};
bool hex(const char *s,unsigned n){if(strlen(s)!=n)return false;for(;*s;s++)if(!strchr("0123456789abcdef",*s))return false;return true;}
bool same(const char *a,const char *b){uint8_t diff=strlen(a)^strlen(b);for(unsigned i=0;i<32;i++)diff|=(i<strlen(a)?a[i]:0)^(i<strlen(b)?b[i]:0);return !diff;}
void randomToken(char *p){uint8_t bytes[16];esp_fill_random(bytes,sizeof(bytes));for(unsigned i=0;i<16;i++)snprintf(p+i*2,3,"%02x",bytes[i]);}
bool number(const char *s,uint32_t &v){return studioNumbers(s,&v,1);}
bool signedValues(const char *s,int *v,unsigned count,int limit){for(unsigned i=0;i<count;i++){if(!*s||(!isdigit(*s)&&*s!='-'))return false;errno=0;char *end;long n=strtol(s,&end,10);if(errno||end==s||n < -limit||n>limit)return false;v[i]=n;if(i+1<count){if(*end!=',')return false;s=end+1;}else if(*end)return false;}return true;}
bool choice(const char *s,const char *set){char copy[180];strlcpy(copy,set,sizeof(copy));char *save;for(char *p=strtok_r(copy,",",&save);p;p=strtok_r(nullptr,",",&save))if(!strcmp(s,p))return true;return false;}
void revoke(const char *why){if(!state)return;state->enabled=state->active=state->claimed=false;state->pending=state->session=state->code=0;state->token[0]=state->nonce[0]=0;strlcpy(state->reason,why,sizeof(state->reason));for(auto &a:state->actions)if(a.phase==1||a.phase==2)a.phase=4;}
unsigned queued(){unsigned n=0;for(auto &a:state->actions)if(a.phase==1||a.phase==2)n++;return n;}
void expire(){uint32_t now=millis();if(!state->enabled)return;
 if(!(owners&Wifi)){revoke("wifi_stopped");return;}
 if(now-state->hostSeen>1500){revoke("host_heartbeat_expired");return;}
 if(state->active&&(int32_t)(now-state->expires)>=0){revoke("grant_expired");return;}
 if(state->active&&now-state->controllerSeen>2500){revoke("controller_timeout");return;}
 if(!state->active&&(int32_t)(now-state->codeUntil)>=0){revoke("pairing_expired");return;}
 if(state->pending&&now-state->pendingAt>30000){revoke("approval_expired");return;}
 for(auto &a:state->actions){if(a.phase==1&&now-a.created>1000){revoke("queued_action_expired");return;}if(a.phase==2&&now-a.delivered>1000){revoke("ack_expired");return;}}
}
void nextAction(Print &out,bool compact){
 Action *next=nullptr;bool inflight=false;
 for(auto &a:state->actions){if(a.phase==2)inflight=true;if(a.phase==1&&(!next||a.id<next->id))next=&a;}
 if(next&&!inflight&&state->active){
  next->phase=2;next->delivered=millis();state->diagnostics.deliver(next->id,next->delivered);
  if(compact)out.printf("[%u,%u,\"%s\",%u]",next->id,state->session,next->payload,millis()-next->created);
  else out.printf("{\"id\":%u,\"session\":%u,\"payload\":\"%s\",\"age_ms\":%u}",next->id,state->session,next->payload,millis()-next->created);
 }else out.print("null");
}
void snapshot(Print &out,bool action){
 out.printf("{\"enabled\":%s,\"active\":%s,\"pending\":%u,\"session\":%u,\"permissions\":%u,\"host_online\":%s,\"controller_online\":%s,\"queued\":%u,\"capacity\":8,\"queue_bytes\":%u,\"accepted\":%u,\"aggregated\":%u,\"dropped\":%u,\"acked\":%u,\"last_ack\":%u,\"reason\":\"%s\",\"heap\":%u,\"minimum\":%u,\"largest\":%u,\"stack\":%u",state->enabled?"true":"false",state->active?"true":"false",state->pending,state->session,state->permissions,state->enabled&&millis()-state->hostSeen<1500?"true":"false",state->active&&millis()-state->controllerSeen<2500?"true":"false",queued(),sizeof(State),state->accepted,state->aggregated,state->dropped,state->acked,state->lastAck,state->reason,ESP.getFreeHeap(),ESP.getMinFreeHeap(),ESP.getMaxAllocHeap(),app->highwater.load());
 if(action){out.print(",\"action\":");nextAction(out,false);}
 out.printf(",\"grant_remaining_ms\":%u,\"controller_age_ms\":%u,\"host_age_ms\":%u}",state->active?uint32_t(state->expires-millis()):0,millis()-state->controllerSeen,millis()-state->hostSeen);
}
uint8_t permission(const char *payload,bool aggregated=false){
 const char *p=strchr(payload,':');if(!p||strlen(payload)>103)return 0;unsigned n=p-payload;p++;
 auto is=[&](const char *name){return strlen(name)==n&&!strncmp(payload,name,n);};int v[2];
 if(is("move"))return signedValues(p,v,2,aggregated?256:128)?Mouse:0;
 if(is("scroll")||is("hscroll"))return signedValues(p,v,1,5)?Mouse:0;
 if(is("click")||is("mdown")||is("mup"))return choice(p,"left,right,middle")?Mouse:0;
 if(is("double"))return !strcmp(p,"left")?Mouse:0;
 if(is("text"))return strlen(p)>=2&&strlen(p)<=96&&strlen(p)%2==0&&hex(p,strlen(p))?Keyboard:0;
 if(is("key"))return choice(p,"left,right,up,down,home,end,pageup,pagedown,backspace,delete,enter,escape,space,tab")?Keyboard:0;
 if(is("kdown")||is("kup"))return choice(p,"shift,ctrl,alt")?Keyboard:0;
 if(is("shortcut"))return choice(p,"selectall,undo,redo")?Keyboard:0;
 if(is("media"))return choice(p,"playpause,next,previous,stop,volup,voldown,mute,unmute")?Media:0;
 if(is("present"))return choice(p,"next,previous,start,end")?Presentation:0;
 if(is("launch")&&hex(p,8)){for(auto &e:state->entries)if(!strcmp(e.id,p))return Launcher;}
 return 0;
}
const char *enqueue(const char *payload,uint32_t &id){
 uint8_t required=permission(payload);if(!required)return "E_ACTION";if(!(state->permissions&required))return "E_PERMISSION";
 uint32_t now=millis();if(now-state->rateAt>=1000){state->rateAt=now;state->rate=0;}if(++state->rate>24)return "E_RATE";
 // Coalesce only adjacent still-pending motion. Other action order is unchanged.
 Action *tail=nullptr;for(auto &a:state->actions)if(a.phase==1&&(!tail||a.id>tail->id))tail=&a;
 if(tail&&!strncmp(payload,"move:",5)&&!strncmp(tail->payload,"move:",5)){int a[2],b[2];signedValues(payload+5,a,2,128);signedValues(tail->payload+5,b,2,256);for(unsigned i=0;i<2;i++){int raw=a[i]+b[i];b[i]=constrain(raw,-256,256);if(raw!=b[i])state->dropped++;}snprintf(tail->payload,sizeof(tail->payload),"move:%d,%d",b[0],b[1]);state->aggregated++;state->accepted++;id=tail->id;state->diagnostics.admit(state->lastSeq,id,queued());return "OK";}
 Action *slot=nullptr;for(auto &a:state->actions)if(a.phase==0||a.phase>=3){slot=&a;break;}if(!slot){revoke("queue_full");return "E_QUEUE_FULL";}
 if(++state->next==0){revoke("identifier_exhausted");return "E_EXPIRED";}*slot=Action{};slot->id=state->next;slot->created=now;slot->phase=1;strlcpy(slot->payload,payload,sizeof(slot->payload));id=slot->id;state->accepted++;state->diagnostics.admit(state->lastSeq,id,queued());return "OK";
}
const char *acknowledge(const char *b,bool apply){char text[81];strlcpy(text,b,sizeof(text));char *code=strchr(text,',');uint32_t n;if(!code)return "E_INPUT";*code++=0;if(!number(text,n)||!choice(code,"OK,E_PERMISSION,E_INPUT,E_TARGET,E_FAILSAFE,E_CANCELLED,E_EXEC,E_EXPIRED"))return "E_VALUE";if(!apply)return "OK";for(auto &v:state->actions)if(v.id==n&&v.phase==2){v.phase=3;state->diagnostics.acknowledge(v.id,millis());state->acked++;state->lastAck=n;if(strcmp(code,"OK"))revoke(code);return "OK";}return "E_STATE";}
} // namespace
bool remotePrepare(App &a){if(!mutex)mutex=xSemaphoreCreateMutexStatic(&storage);state=new(a.arena) State{};app=&a;return mutex;}
void remoteRelease(){remoteHttpStop();Guard g;revoke("service_stopped");state=nullptr;app=nullptr;}
char *remoteHttpBuffer(){return state?reinterpret_cast<char *>(state)+sizeof(State):nullptr;}
char *remoteHttpBody(){char *buffer=remoteHttpBuffer();return buffer?buffer+1536:nullptr;}
bool remoteStreamAuthorized(const char *token,uint32_t ip){Guard guard;if(!guard.held||!state)return false;expire();return state->enabled&&state->active&&state->claimed&&ip==state->pendingIP&&hex(token,32)&&same(token,state->token);}
void remoteStreamEnded(const char *token){Guard guard;if(guard.held&&state&&state->active&&hex(token,32)&&same(token,state->token))revoke("controller_disconnected");}
void remoteStreamReason(char *out,size_t capacity){Guard guard;strlcpy(out,guard.held&&state?state->reason:"service_stopped",capacity);}
void remoteTraceReply(uint32_t sequence,uint32_t us){Guard g;if(g.held&&state)state->diagnostics.reply(sequence,us,millis());}
void remoteTraceSent(){Guard g;if(g.held&&state)state->diagnostics.sent(millis());}
void remoteTraceReceive(uint32_t ms){Guard g;if(g.held&&state)state->diagnostics.maxReceive=std::max(state->diagnostics.maxReceive,ms);}
void remoteWork(App &a){Guard g;if(g.held&&state){expire();a.ticks++;}}
void remoteDisconnect(Frame &f){Guard g;if(g.held&&state&&state->hostSession==f.session){revoke("USB_session_changed");state->hostSession=0;}}
void remoteTick(){{Guard g;if(g.held&&state)state->diagnostics.tick(millis());}remoteStreamTick();remoteHttpTick();}
bool remoteCommand(Print &out,Frame &frame,bool usb,unsigned id,const char *cmd,const char *a,const char *b){
 if(strncmp(cmd,"RP_",3))return false;auto done=[&](const char *code){reply(out,id,code);return true;};
 if(!usb)return done("E_USB_ONLY");if(!state)return done("E_SERVICE");Guard guard;if(!guard.held)return done("E_BUSY");expire();
 if(!strcmp(cmd,"RP_HTTP")){if(*a||*b)return done("E_INPUT");out.printf("{\"v\":1,\"id\":%u,\"ok\":true,\"code\":\"OK\",\"data\":",id);remoteHttpStatus(out);out.println('}');return true;}
 if(!strcmp(cmd,"RP_DIAG")){if(*a||*b)return done("E_INPUT");out.printf("{\"v\":1,\"id\":%u,\"ok\":true,\"code\":\"OK\",\"data\":",id);state->diagnostics.print(out,state->session,millis());out.println('}');return true;}
 if(!strcmp(cmd,"RP_STATUS")){if(*a||*b)return done("E_INPUT");out.printf("{\"v\":1,\"id\":%u,\"ok\":true,\"code\":\"OK\",\"data\":",id);snapshot(out,false);out.println('}');return true;}
 if(!strcmp(cmd,"RP_ENABLE")){
  uint32_t values[2];if(!hex(a,32)||!studioNumbers(b,values,2)||!values[0]||values[0]>63||values[1]<60||values[1]>900)return done("E_VALUE");if(!(owners&Wifi))return done("E_SERVICE");
  revoke("fresh_local_enable");state->diagnostics=RemoteDiagnostics{};for(auto &e:state->entries)e=Entry{};strlcpy(state->key,a,33);state->hostSession=frame.session;state->enabled=true;state->hostSeen=millis();state->ceiling=values[0];state->permissions=0;state->failures=0;state->code=100000+esp_random()%900000;state->codeUntil=millis()+60000;state->expires=millis()+values[1]*1000;char data[96];snprintf(data,sizeof(data),"{\"pairing_code\":\"%06u\",\"pairing_ttl\":60}",state->code);reply(out,id,"OK",data);return true;
 }
 if(!state->hostSession||frame.session!=state->hostSession||!hex(a,32)||!same(a,state->key))return done("E_OWNER");
 if(!strcmp(cmd,"RP_REVOKE")){if(*b)return done("E_INPUT");if(state->enabled||state->active)revoke("local_revocation");return done("OK");}
 if(!strcmp(cmd,"RP_POLL")){if(*b)return done("E_INPUT");if(state->enabled)state->hostSeen=millis();out.printf("{\"v\":1,\"id\":%u,\"ok\":true,\"code\":\"OK\",\"data\":",id);snapshot(out,true);out.println('}');return true;}
 if(!strcmp(cmd,"RP_TICK")){
  if(!*b)return done("E_INPUT");
  if(strcmp(b,"-")){const char *result=acknowledge(b,state->enabled);if(strcmp(result,"OK"))return done(result);}
  if(state->enabled)state->hostSeen=millis();
  out.printf("{\"v\":1,\"id\":%u,\"ok\":true,\"code\":\"OK\",\"data\":{\"f\":%u,\"p\":%u,\"s\":%u,\"c\":%u,\"r\":\"%s\",\"t\":%u,\"q\":%u,\"x\":%u,\"v\":",id,(state->enabled?1:0)|(state->active?2:0),state->pending,state->session,state->permissions,state->reason,state->active?uint32_t(state->expires-millis()):0,queued(),state->lastAck);
  nextAction(out,true);out.println("}}");return true;
 }
 if(!state->enabled)return done("E_EXPIRED");
 if(!strcmp(cmd,"RP_ALLOW")){uint32_t v[3];if(!studioNumbers(b,v,3)||v[0]!=state->pending||!v[0]||state->active||!v[1]||(v[1]&~state->ceiling)||v[2]<30||v[2]>900)return done("E_VALUE");state->permissions=v[1];state->session=esp_random();if(!state->session)state->session=1;state->active=true;state->pending=0;state->controllerSeen=millis();state->expires=millis()+v[2]*1000;state->lastSeq=0;state->rateAt=millis();state->rate=0;randomToken(state->token);strcpy(state->reason,"approved");char data[80];snprintf(data,sizeof(data),"{\"session\":%u,\"permissions\":%u,\"ttl\":%u}",state->session,state->permissions,v[2]);reply(out,id,"OK",data);return true;}
 if(!strcmp(cmd,"RP_APP")){char text[81];strlcpy(text,b,sizeof(text));char *name=strchr(text,':');if(!name)return done("E_INPUT");*name++=0;if(!hex(text,8)||!strlen(name)||strlen(name)>32)return done("E_VALUE");for(auto p=name;*p;p++)if(!isalnum(*p)&&*p!='_'&&*p!='-')return done("E_VALUE");for(auto &e:state->entries)if(!*e.id||!strcmp(e.id,text)){strlcpy(e.id,text,9);strlcpy(e.name,name,33);return done("OK");}return done("E_QUEUE_FULL");}
 if(!strcmp(cmd,"RP_ACK"))return done(acknowledge(b,true));
 if(!strcmp(cmd,"RP_TELEM")){// numeric CSV only; never includes paths/titles/process details.
  int values[12];if(!signedValues(b,values,12,INT32_MAX))return done("E_VALUE");state->telemetryAt=millis();snprintf(state->telemetry,sizeof(state->telemetry),"[%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d]",values[0],values[1],values[2],values[3],values[4],values[5],values[6],values[7],values[8],values[9],values[10],values[11]);return done("OK");}
 return done("E_COMMAND");
}
void remoteWeb(Print &out,const char *path,const char *authorization,char *body,uint32_t ip){
 Guard guard;auto error=[&](const char *code){out.printf("{\"ok\":false,\"code\":\"%s\"}",code);};if(!guard.held||!state){error("E_SERVICE");return;}expire();
 if(!strcmp(path,"/hello")){out.printf("{\"ok\":true,\"enabled\":%s,\"tls\":false}",state->enabled?"true":"false");return;}
 if(!state->enabled){out.printf("{\"ok\":false,\"code\":\"E_DISABLED\",\"reason\":\"%s\"}",state->reason);return;}
 if(!strcmp(path,"/pair")){
  char code[12]{},nonce[34]{},extra[2]{};uint32_t numberCode;if(sscanf(body,"%11s %33s %1s",code,nonce,extra)!=2||!number(code,numberCode)||!hex(nonce,32)){error("E_INPUT");return;}
  if(state->active||state->pending||!state->code||numberCode!=state->code||(int32_t)(millis()-state->codeUntil)>=0){if(++state->failures>=3)revoke("pair_attempt_limit");error("E_PAIR");return;}
  state->code=0;state->pending=esp_random();if(!state->pending)state->pending=1;state->pendingAt=millis();state->pendingIP=ip;strlcpy(state->nonce,nonce,33);out.printf("{\"ok\":true,\"pending\":%u}",state->pending);return;
 }
 if(!strcmp(path,"/claim")){
  char nonce[34]{};if(!hex(body,32)||!same(body,state->nonce)||ip!=state->pendingIP){error("E_OWNER");return;}
  if(!state->active){out.print("{\"ok\":true,\"waiting\":true}");return;}
  if(state->claimed){error("E_REPLAY");return;}state->claimed=true;state->controllerSeen=millis();out.printf("{\"ok\":true,\"token\":\"%s\",\"session\":%u,\"permissions\":%u,\"diagnostics\":1}",state->token,state->session,state->permissions);return;
 }
 if(!state->active||!state->claimed||ip!=state->pendingIP||!hex(authorization,32)||!same(authorization,state->token)){error("E_AUTH");return;}
 char *payload=strchr(body,' ');if(payload)*payload++=0;else payload=body+strlen(body);uint32_t sequence;
 if(!number(body,sequence)||!sequence||sequence!=state->lastSeq+1){error("E_REPLAY");return;}state->lastSeq=sequence;state->controllerSeen=millis();state->diagnostics.receive(sequence,!strcmp(path,"/action")?1:!strcmp(path,"/status")?2:!strcmp(path,"/cancel")?3:!strcmp(path,"/disconnect")?4:0,millis());
 if(!strcmp(path,"/beat")){if(*payload){uint32_t values[15];if(!studioNumbers(payload,values,15)){error("E_INPUT");return;}for(unsigned i=0;i<15;i++)state->diagnostics.browser[i]=values[i];}out.printf("{\"ok\":true,\"grant_remaining_ms\":%u,\"last_ack\":%u}",uint32_t(state->expires-millis()),state->lastAck);return;}
 if(!strcmp(path,"/status")){if(*payload){error("E_INPUT");return;}out.print("{\"ok\":true,\"state\":");snapshot(out,false);out.printf(",\"host_sample_age_ms\":%u,\"host\":",millis()-state->telemetryAt);out.print((state->permissions&Monitor)?state->telemetry:"null");out.print(",\"apps\":[");bool first=true;if(state->permissions&Launcher)for(auto &e:state->entries)if(*e.id){if(!first)out.print(',');out.printf("{\"id\":\"%s\",\"name\":\"%s\"}",e.id,e.name);first=false;}out.print("]}");return;}
 if(!strcmp(path,"/disconnect")){if(*payload){error("E_INPUT");return;}revoke("controller_disconnected");out.print("{\"ok\":true}");return;}
 if(!strcmp(path,"/cancel")){uint32_t id;if(!number(payload,id)){error("E_INPUT");return;}for(auto &a:state->actions)if(a.id==id&&a.phase==1){a.phase=4;out.print("{\"ok\":true}");return;}error("E_STATE");return;}
 if(!strcmp(path,"/action")){uint32_t id=0;const char *code=enqueue(payload,id);out.printf("{\"ok\":%s,\"code\":\"%s\",\"id\":%u}",!strcmp(code,"OK")?"true":"false",code,id);return;}
 error("E_ACTION");
}
}
