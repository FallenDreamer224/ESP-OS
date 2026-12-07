#include "neural.h"
#include "studio.h"
#include "vault.h"
#include <esp_timer.h>
#include <math.h>
#include <stdlib.h>
#include <errno.h>

namespace os {
namespace {
#pragma pack(push,1)
struct Header {char magic[4];uint16_t version,header;uint32_t bytes,crc,arena,parameters;uint16_t inputs,outputs,layers,width;uint8_t mode;int8_t inputExp;uint16_t reserved;char name[32];};
struct Layer {uint16_t inputs,outputs;uint8_t activation,reserved;int8_t weightExp,outputExp;uint32_t weights,weightBytes,bias,biasBytes;uint8_t padding[8];};
#pragma pack(pop)
static_assert(sizeof(Header)==68&&sizeof(Layer)==32,"NN05 wire layout");
struct State {
  App *app=nullptr;Header h{};uint8_t *blob=nullptr;float *input=nullptr,*trace=nullptr;uint32_t *first=nullptr,*second=nullptr;
  uint32_t session=0,job=0,inputOffset=0,requested=0,done=0,total=0,clipped=0;
  uint64_t totalUs=0;uint32_t lastUs=0,worstUs=0,times[64]{};unsigned samples=0;
  bool usb=false,busy=false,ready=false,cancelled=false;const char *error="OK";
} state;
StaticSemaphore_t mutexStorage;SemaphoreHandle_t mutex=nullptr;unsigned preferredCore=0;uint32_t jobs=0;
struct Guard {bool held;Guard():held(mutex&&xSemaphoreTake(mutex,pdMS_TO_TICKS(300))==pdTRUE){}void release(){if(held){xSemaphoreGive(mutex);held=false;}}~Guard(){release();}};
template<class T>T get(const uint8_t *data){T v;memcpy(&v,data,sizeof(v));return v;}
bool finiteRange(float f,float limit){return isfinite(f)&&fabsf(f)<=limit;}
Layer layer(const State &s,unsigned i){return get<Layer>(s.blob+sizeof(Header)+i*sizeof(Layer));}
const char *validate(uint8_t *blob,unsigned size,Header &h) {
  if(size<sizeof(Header)||size>65536)return "E_MODEL_SIZE";h=get<Header>(blob);
  if(memcmp(h.magic,"NN05",4)||h.version!=1||h.header!=sizeof(Header))return "E_MODEL_VERSION";
  if(h.bytes!=size||h.layers<1||h.layers>6||!h.inputs||h.inputs>64||!h.outputs||h.outputs>64||!h.width||h.width>128||h.mode>2||h.reserved)return "E_MODEL";
  bool ended=false;unsigned chars=0;
  for(char c:h.name){if(!c){ended=true;continue;}if(ended||!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c=='-'))return "E_MODEL";chars++;}
  if(!ended||!chars||h.inputExp<-24||h.inputExp>24||(!h.mode&&h.inputExp))return "E_MODEL";
  uint32_t expected=h.crc;memset(blob+12,0,4);uint32_t crc=studioCRC(blob,size);memcpy(blob+12,&expected,4);if(crc!=expected)return "E_MODEL_CRC";
  uint32_t offset=sizeof(Header)+h.layers*sizeof(Layer)+h.inputs*8,parameters=0,sum=0,width=h.inputs,maximum=width;
  if(offset>size)return "E_MODEL";
  unsigned norm=sizeof(Header)+h.layers*sizeof(Layer);
  for(unsigned i=0;i<h.inputs;i++){float mean=get<float>(blob+norm+4*i),inv=get<float>(blob+norm+4*h.inputs+4*i);if(!finiteRange(mean,1e6f)||!finiteRange(inv,1e6f)||inv<=0)return "E_MODEL_NUMERIC";}
  for(unsigned i=0;i<h.layers;i++) {
    auto l=get<Layer>(blob+sizeof(Header)+i*sizeof(Layer));
    if(l.inputs!=width||!l.outputs||l.outputs>128||l.activation>5||l.reserved||l.weightExp<-24||l.weightExp>24||l.outputExp<-24||l.outputExp>24)return "E_MODEL";
    for(auto b:l.padding)if(b)return "E_MODEL";
    if((h.mode&&l.activation>2)||(!h.mode&&(l.weightExp||l.outputExp)))return "E_OPERATOR";
    uint32_t count=uint32_t(l.inputs)*l.outputs,wb=count*(h.mode==0?4:h.mode==1?1:2),bb=l.outputs*(h.mode?8:4);
    if(l.weights!=offset||l.weightBytes!=wb||wb>size-offset)return "E_MODEL_OFFSET";offset+=wb;
    if(l.bias!=offset||l.biasBytes!=bb||bb>size-offset)return "E_MODEL_OFFSET";offset+=bb;
    if(!h.mode){for(unsigned j=0;j<count;j++)if(!finiteRange(get<float>(blob+l.weights+4*j),1e4f))return "E_MODEL_NUMERIC";for(unsigned j=0;j<l.outputs;j++)if(!finiteRange(get<float>(blob+l.bias+4*j),1e6f))return "E_MODEL_NUMERIC";}
    else {for(unsigned j=0;j<count;j++){int v=h.mode==1?get<int8_t>(blob+l.weights+j):get<int16_t>(blob+l.weights+2*j);if(v==-(h.mode==1?128:32768))return "E_MODEL_NUMERIC";}for(unsigned j=0;j<l.outputs;j++){int64_t b=get<int64_t>(blob+l.bias+8*j);if(b<-(int64_t(1)<<50)||b>(int64_t(1)<<50))return "E_MODEL_NUMERIC";}}
    parameters+=count+l.outputs;sum+=l.outputs;width=l.outputs;maximum=max(maximum,width);
  }
  uint32_t arena=((size+3)&~3u)+maximum*8+sum*4+h.inputs*4;
  if(offset!=size||width!=h.outputs||parameters!=h.parameters||parameters>20000||maximum!=h.width||arena!=h.arena||arena>73728)return "E_MODEL_SIZE";
  return "OK";
}
int64_t rounded(int64_t value,unsigned right){if(right>=63)return 0;int64_t divisor=int64_t(1)<<right;return value>=0?(value+divisor/2)/divisor:-((-value+divisor/2)/divisor);}
int32_t requant(int64_t value,int shift,int limit) {
  if(shift>=0){if(shift>=16)return value?value>0?limit:-limit:0;if(value>limit/(int64_t(1)<<shift))return limit;if(value<-limit/(int64_t(1)<<shift))return -limit;value*=int64_t(1)<<shift;}
  else value=rounded(value,-shift);
  return int32_t(max(-int64_t(limit),min(int64_t(limit),value)));
}
bool execute(State &s) {
  unsigned norm=sizeof(Header)+s.h.layers*sizeof(Layer);int limit=s.h.mode==1?127:32767;
  for(unsigned i=0;i<s.h.inputs;i++) {
    float v=(s.input[i]-get<float>(s.blob+norm+4*i))*get<float>(s.blob+norm+4*s.h.inputs+4*i);
    if(!finiteRange(v,1e6f))return false;
    if(s.h.mode){float scaled=ldexpf(v,-s.h.inputExp);int32_t q;if(scaled>=limit){q=limit;if(scaled>limit)s.clipped++;}else if(scaled<=-limit){q=-limit;if(scaled<-limit)s.clipped++;}else q=scaled>=0?floorf(scaled+.5f):ceilf(scaled-.5f);memcpy(s.first+i,&q,4);}
    else memcpy(s.first+i,&v,4);
  }
  uint32_t *a=s.first,*b=s.second;unsigned traceOffset=0;int exp=s.h.inputExp;
  for(unsigned k=0;k<s.h.layers;k++) {
    auto l=layer(s,k);
    if(!s.h.mode) {
      for(unsigned j=0;j<l.outputs;j++) {
        float value=get<float>(s.blob+l.bias+4*j);
        for(unsigned i=0;i<l.inputs;i++){float av;memcpy(&av,a+i,4);volatile float product=get<float>(s.blob+l.weights+4*(j*l.inputs+i))*av;value+=product;}
        if(!isfinite(value))return false;
        if(l.activation==1)value=max(0.f,value);
        else if(l.activation==2&&value<0)value*=.125f;
        else if(l.activation==3)value=1.f/(1.f+expf(-constrain(value,-16.f,16.f)));
        else if(l.activation==4)value=tanhf(constrain(value,-8.f,8.f));
        memcpy(b+j,&value,4);
      }
      if(l.activation==5){float maximum=-INFINITY;for(unsigned j=0;j<l.outputs;j++){float v;memcpy(&v,b+j,4);maximum=max(maximum,v);}float sum=0;for(unsigned j=0;j<l.outputs;j++){float v;memcpy(&v,b+j,4);v=expf(max(-80.f,v-maximum));sum+=v;memcpy(b+j,&v,4);}for(unsigned j=0;j<l.outputs;j++){float v;memcpy(&v,b+j,4);v/=sum;memcpy(b+j,&v,4);}}
    }else {
      for(unsigned j=0;j<l.outputs;j++) {
        int64_t value=get<int64_t>(s.blob+l.bias+8*j);
        for(unsigned i=0;i<l.inputs;i++){int32_t av;memcpy(&av,a+i,4);int32_t w=s.h.mode==1?get<int8_t>(s.blob+l.weights+j*l.inputs+i):get<int16_t>(s.blob+l.weights+2*(j*l.inputs+i));value+=int64_t(w)*av;}
        if(l.activation==1)value=max(int64_t(0),value);else if(l.activation==2&&value<0)value=rounded(value,3);
        int32_t q=requant(value,exp+l.weightExp-l.outputExp,limit);memcpy(b+j,&q,4);
      }
      exp=l.outputExp;
    }
    memcpy(reinterpret_cast<uint8_t *>(s.trace)+traceOffset*4,b,l.outputs*4);traceOffset+=l.outputs;auto temp=a;a=b;b=temp;
  }
  return true;
}
void status(Print &out,unsigned id,Guard &guard) {
  auto snap=state;uint32_t sorted[64];unsigned count=min(snap.samples,64u);memcpy(sorted,snap.times,count*4);for(unsigned i=1;i<count;i++){auto v=sorted[i];unsigned j=i;while(j&&sorted[j-1]>v){sorted[j]=sorted[j-1];j--;}sorted[j]=v;}
  int best=-1;float score=-INFINITY;
  if(snap.ready){unsigned n=0;for(unsigned i=0;i<snap.h.layers;i++)n+=layer(snap,i).outputs;auto last=layer(snap,snap.h.layers-1);for(unsigned i=0;i<snap.h.outputs;i++){float v;if(!snap.h.mode)memcpy(&v,snap.trace+n-snap.h.outputs+i,4);else {int32_t q;memcpy(&q,snap.trace+n-snap.h.outputs+i,4);v=ldexpf(q,last.outputExp);}if(v>score){score=v;best=i;}}}
  guard.release();char data[1300];snprintf(data,sizeof(data),"{\"loaded\":%s,\"name\":\"%s\",\"format\":1,\"mode\":%u,\"inputs\":%u,\"outputs\":%u,\"layers\":%u,\"parameters\":%u,\"model_bytes\":%u,\"arena_bytes\":%u,\"crc\":%u,\"busy\":%s,\"ready\":%s,\"cancelled\":%s,\"error\":\"%s\",\"job\":%u,\"requested\":%u,\"completed\":%u,\"total_inferences\":%u,\"input_offset\":%u,\"last_us\":%u,\"median_us\":%u,\"worst_us\":%u,\"total_us\":%llu,\"input_clipped\":%u,\"argmax\":%d,\"heap\":%u,\"minimum\":%u,\"largest\":%u,\"stack\":%u,\"core\":%u}",snap.blob?"true":"false",snap.h.name,snap.h.mode,snap.h.inputs,snap.h.outputs,snap.h.layers,snap.h.parameters,snap.h.bytes,snap.app->ownedBytes,snap.h.crc,snap.busy?"true":"false",snap.ready?"true":"false",snap.cancelled?"true":"false",snap.error,snap.job,snap.requested,snap.done,snap.total,snap.inputOffset,snap.lastUs,count?sorted[count/2]:0,snap.worstUs,snap.totalUs,snap.clipped,best,ESP.getFreeHeap(),ESP.getMinFreeHeap(),ESP.getMaxAllocHeap(),snap.app->highwater.load(),snap.app->observedCore.load());reply(out,id,"OK",data);
}
const char *load(const char *path,bool checkOnly) {
  if(state.busy||viewBusy("neural"))return "E_BUSY";
  File file;const char *code=vaultOpenUser(path,file);if(strcmp(code,"OK"))return code;
  Header h;if(file.size()<sizeof(h)||file.size()>65536||file.read(reinterpret_cast<uint8_t *>(&h),sizeof(h))!=sizeof(h)||h.arena<file.size()||h.arena>73728)return "E_MODEL_SIZE";
  auto memory=static_cast<uint8_t *>(studioAllocate(h.arena));if(!memory)return "E_RESOURCE";
  file.seek(0);if(file.read(memory,file.size())!=file.size()){free(memory);return "E_FS";}
  code=validate(memory,file.size(),h);if(strcmp(code,"OK")||checkOnly){free(memory);return code;}
  auto app=state.app;auto old=app->arena;state=State{};state.app=app;state.h=h;state.blob=memory;
  state.first=reinterpret_cast<uint32_t *>(memory+((h.bytes+3)&~3u));state.second=state.first+h.width;state.input=reinterpret_cast<float *>(state.second+h.width);state.trace=state.input+h.inputs;
  // Model file may end at a non-aligned offset. Access all buffers by memcpy.
  app->arena=memory;app->ownedBytes=h.arena;free(old);return "OK";
}
}
unsigned neuralCore(){return preferredCore;}
bool neuralPrepare(App &app){if(!mutex)mutex=xSemaphoreCreateMutexStatic(&mutexStorage);state=State{};state.app=&app;return mutex;}
void neuralRelease(){state=State{};}
void neuralWork(App &app){if(xSemaphoreTake(mutex,pdMS_TO_TICKS(2))!=pdTRUE)return;if(state.busy){uint64_t start=esp_timer_get_time();bool ok=execute(state);state.lastUs=esp_timer_get_time()-start;state.worstUs=max(state.worstUs,state.lastUs);state.times[state.samples++%64]=state.lastUs;state.totalUs+=state.lastUs;if(ok){state.done++;state.total++;app.ticks++;state.ready=state.done==state.requested;}else {state.error="E_NUMERIC";state.ready=false;}if(!ok||state.done>=state.requested)state.busy=false;}xSemaphoreGive(mutex);}
void neuralDisconnect(Frame &f){if(!mutex)return;Guard g;if(g.held&&state.session==f.session){state.busy=false;state.ready=false;state.cancelled=true;state.inputOffset=0;state.session=0;}}
bool neuralCommand(Print &out,Frame &frame,bool usb,unsigned id,const char *cmd,char *a,char *b) {
  if(strncmp(cmd,"NN_",3))return false;
  auto done=[&](const char *code){if(!strcmp(code,"E_RESOURCE")){char data[240];snprintf(data,sizeof(data),"{\"reason\":\"Model candidate exceeds safe memory; unload another app or use a smaller model.\",\"heap\":%u,\"largest\":%u,\"floor\":%u}",ESP.getFreeHeap(),ESP.getMaxAllocHeap(),settings.floor);reply(out,id,code,data);}else reply(out,id,code);return true;};
  if(!strcmp(cmd,"NN_CAPS")){if(*a||*b)return done("E_INPUT");reply(out,id,"OK","{\"format\":1,\"modes\":[\"FP32\",\"INT8\",\"INT16\"],\"max_layers\":6,\"max_width\":128,\"max_io\":64,\"max_parameters\":20000,\"max_file\":65536,\"max_arena\":73728,\"quantized_activations\":[\"linear\",\"relu\",\"leaky_relu\"],\"fp32_activations\":[\"linear\",\"relu\",\"leaky_relu\",\"sigmoid\",\"tanh\",\"softmax\"],\"weights\":\"RAM\",\"training\":\"desktop\"}");return true;}
  if(!strcmp(cmd,"NN_CORE")){uint32_t n;if(*b||!studioNumbers(a,&n,1)||n>1)return done("E_VALUE");if(state.app)return done("E_STATE");preferredCore=n;return done("OK");}
  if(!state.app)return done("E_SERVICE");Guard guard;if(!guard.held)return done("E_BUSY");
  if(!strcmp(cmd,"NN_STATUS")){if(*a||*b)return done("E_INPUT");status(out,id,guard);return true;}
  if(!strcmp(cmd,"NN_CANCEL")){uint32_t job;if(*b||!studioNumbers(a,&job,1))return done("E_INPUT");if(state.session!=frame.session||state.usb!=usb||job!=state.job)return done("E_TRANSFER");state.busy=false;state.ready=false;state.cancelled=true;return done("OK");}
  if(safeMode)return done("E_SAFE_MODE");
  if(!strcmp(cmd,"NN_LOAD")||!strcmp(cmd,"NN_CHECK")){if(!*a||*b)return done("E_INPUT");return done(load(a,!strcmp(cmd,"NN_CHECK")));}
  if(!strcmp(cmd,"NN_UNLOAD")){if(*a||*b)return done("E_INPUT");if(state.busy||viewBusy("neural"))return done("E_BUSY");auto app=state.app;free(app->arena);app->arena=nullptr;app->ownedBytes=0;state=State{};state.app=app;return done("OK");}
  if(!state.blob)return done("E_MODEL_NONE");
  if(!strcmp(cmd,"NN_INPUT")) {
    uint32_t offset;if(!studioNumbers(a,&offset,1)||!*b)return done("E_INPUT");if(state.busy)return done("E_BUSY");
    if(offset==0){state.session=frame.session;state.usb=usb;state.inputOffset=0;state.ready=false;}
    if(state.session!=frame.session||state.usb!=usb)return done("E_TRANSFER");if(offset!=state.inputOffset)return done("E_ORDER");
    float values[8];unsigned count=0;char *p=b;
    while(*p){if(count==8)return done("E_LENGTH");char *end;errno=0;float v=strtof(p,&end);if(end==p||errno==ERANGE||!finiteRange(v,1e6f)||(*end&&*end!=','))return done("E_VALUE");values[count++]=v;if(!*end)break;p=end+1;if(!*p)return done("E_INPUT");}
    if(offset+count>state.h.inputs)return done("E_LENGTH");memcpy(reinterpret_cast<uint8_t *>(state.input)+offset*4,values,count*4);state.inputOffset+=count;return done("OK");
  }
  if(!strcmp(cmd,"NN_RUN")){uint32_t count;if(*b||!studioNumbers(a,&count,1)||!count||count>10000)return done("E_VALUE");if(state.busy||viewBusy("neural"))return done("E_BUSY");if(state.session!=frame.session||state.usb!=usb)return done("E_TRANSFER");if(state.inputOffset!=state.h.inputs)return done("E_LENGTH");state.requested=count;state.done=0;state.job=++jobs;if(!state.job)state.job=++jobs;state.busy=true;state.ready=false;state.cancelled=false;state.error="OK";char data[64];snprintf(data,sizeof(data),"{\"job\":%u}",state.job);reply(out,id,"OK",data);return true;}
  if(!strcmp(cmd,"NN_VIEW")){if(*a||*b)return done("E_INPUT");if(!state.ready||state.busy)return done("E_STATE");if(state.session!=frame.session||state.usb!=usb)return done("E_TRANSFER");if(viewBusy())return done("E_BUSY");unsigned count=0;for(unsigned i=0;i<state.h.layers;i++)count+=layer(state,i).outputs;auto data=viewCreate(frame,usb,count*4,"neural");if(!data)return done("E_RESOURCE");memcpy(data,state.trace,count*4);char meta[128];snprintf(meta,sizeof(meta),"\"job\":%u,\"mode\":%u,\"count\":%u,\"model_crc\":%u",state.job,state.h.mode,count,state.h.crc);guard.release();viewReply(out,id,meta);return true;}
  return done("E_COMMAND");
}
}
