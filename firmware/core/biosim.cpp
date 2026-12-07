#include "studio.h"
#include "vault.h"
#include <esp_timer.h>
#include <SHA2Builder.h>

namespace os {
namespace {
#pragma pack(push,1)
struct Config {
  uint16_t width=32,capacity=128,initial=32;
  uint8_t environment=0,food=8;
  uint16_t mutation=60,regeneration=8,rate=20;
  uint32_t seed=1;
  uint8_t hazards=4,reserved[3]{};
};
struct Organism {
  uint32_t id=0,lineage=0;
  uint16_t cell=0,age=0,energy=0,generation=0;
  uint8_t health=0,movement=0,metabolism=0,sense=0,breed=0,genome=0,behavior=0,active=0;
};
struct Counters {
  uint32_t tick=0,births=0,deaths=0,mutations=0,extinctions=0,nextId=1,rng=1,maxGeneration=0;
};
struct PolicyRecord {uint64_t evaluations=0;uint32_t mutations=0,version=1;};
struct SaveHeader {
  char magic[4]={'B','S','0','4'};
  uint16_t version=1,headerBytes=sizeof(SaveHeader);
  uint32_t bytes=0,crc=0;
  Config config;
  Counters counters;
};
#pragma pack(pop)
static_assert(sizeof(Organism)==24,"Organism layout is part of the versioned save format");
static_assert(sizeof(Config)==22,"Config layout must remain explicit");
struct State {
  Config config;Counters counters;PolicyRecord policy;int8_t *genes=nullptr;
  App *app=nullptr;uint8_t *world=nullptr,*previous=nullptr,*occupied=nullptr;
  Organism *organisms=nullptr;
  uint16_t population=0,freeHint=0;
  uint32_t food=0,epoch=1,previousEpoch=0,previousTick=0,previousSession=0;
  bool running=false;uint32_t pending=0;
  uint64_t nextDue=0,window=0,totalUs=0;
  uint32_t windowTicks=0,tps=0,lastUs=0,worstUs=0,durations[64]{};
  unsigned samples=0;
} state;
StaticSemaphore_t mutexStorage;
SemaphoreHandle_t mutex=nullptr;
unsigned preferredCore=0;
uint32_t epochCounter=0;
struct Guard {
  bool held;Guard():held(mutex&&xSemaphoreTake(mutex,pdMS_TO_TICKS(300))==pdTRUE){}
  void release(){if(held){xSemaphoreGive(mutex);held=false;}}
  ~Guard(){release();}
};
uint32_t cells(const Config &c){return uint32_t(c.width)*c.width;}
uint32_t arenaSize(const Config &c){return 2*cells(c)+(cells(c)+7)/8+sizeof(Organism)*c.capacity+(c.reserved[0]?56*c.capacity:0);}
void layout(State &s,void *memory) {
  s.world=static_cast<uint8_t *>(memory);s.previous=s.world+cells(s.config);
  s.occupied=s.previous+cells(s.config);
  s.organisms=reinterpret_cast<Organism *>(s.occupied+(cells(s.config)+7)/8);
  s.genes=reinterpret_cast<int8_t *>(s.organisms+s.config.capacity);
}
uint32_t hash32(uint32_t n){n^=n>>16;n*=0x7feb352d;n^=n>>15;n*=0x846ca68b;return n^(n>>16);}
uint32_t random(State &s){auto &r=s.counters.rng;r^=r<<13;r^=r>>17;r^=r<<5;return r;}
bool occupied(const State &s,unsigned cell){return s.occupied[cell>>3]&(1u<<(cell&7));}
void occupy(State &s,unsigned cell,bool value){if(value)s.occupied[cell>>3]|=1u<<(cell&7);else s.occupied[cell>>3]&=~(1u<<(cell&7));}
bool walkable(uint8_t cell){return (cell>>4)!=1&&(cell>>4)!=2;}
void foodAt(State &s,unsigned cell,unsigned food) {
  s.food-=(s.world[cell]&15);s.world[cell]=(s.world[cell]&240)|food;s.food+=food;
}
bool validConfig(const Config &c) {
  return (c.width==16||c.width==32||c.width==64||c.width==96||c.width==128)&&
    c.capacity>=16&&c.capacity<=1024&&c.capacity<=cells(c)&&c.initial<=c.capacity&&
    c.reserved[0]<=1&&c.reserved[1]==c.reserved[0]&&!c.reserved[2]&&(!c.reserved[0]||c.capacity<=256)&&c.environment<=6&&c.food<=15&&c.mutation<=1000&&c.regeneration<=64&&c.hazards<=100&&c.rate>=1&&c.rate<=200;
}
bool initialize(State &s) {
  auto &c=s.config;unsigned n=cells(c);s.food=0;s.population=0;
  s.counters=Counters{};s.counters.rng=c.seed?c.seed:0x9e3779b9;
  memset(s.world,0,arenaSize(c));
  for(unsigned cell=0;cell<n;cell++) {
    unsigned x=cell%c.width,y=cell/c.width;uint32_t h=hash32(c.seed^cell*0x9e3779b9u);
    unsigned terrain=h%100<2?1:0,food=c.food;
    if(c.environment==1)food=((x/8+y/8+hash32(c.seed)%3)%3==0)?min(15u,unsigned(c.food)+5):c.food/3;
    if(c.environment==2) {
      int dx=int(x)*2-int(c.width),dy=int(y)*2-int(c.width);
      if(dx*dx+dy*dy>int(c.width*c.width*3/4)+(int(h%81)-40))terrain=2;
    }
    if(c.environment==3)food=c.food/4;
    if(c.environment==4)food=min(15u,unsigned(c.food)+4);
    if(c.environment==6){food=h%(unsigned(c.food)+1);if((h>>8)%100<12)terrain=1;}
    if(terrain==0&&(h>>16)%100<c.hazards)terrain=3;
    if(c.environment==5&&terrain==0&&x%16<4)terrain=3;
    if(!walkable(terrain<<4))food=0;
    s.world[cell]=(terrain<<4)|food;s.food+=food;
  }
  for(unsigned i=0;i<c.initial;i++) {
    unsigned cell=random(s)%n,tries=0;
    while((occupied(s,cell)||!walkable(s.world[cell]))&&tries++<n)cell=(cell+1)%n;
    if(tries>=n)return false;
    auto &o=s.organisms[i];o.id=s.counters.nextId++;o.lineage=o.id;o.cell=cell;
    o.energy=100+random(s)%120;o.health=100;o.movement=1+random(s)%4;
    o.metabolism=1+random(s)%4;o.sense=1+random(s)%4;o.breed=60+random(s)%100;
    o.genome=random(s)&255;o.behavior=random(s)&3;o.active=1;
    if(c.reserved[0])for(unsigned g=0;g<56;g++)s.genes[i*56+g]=int(random(s)%64)-32;occupy(s,cell,true);s.population++;
  }
  return true;
}
const char *newWorld(const Config &c) {
  if(!validConfig(c))return "E_VALUE";
  if(viewBusy("bio"))return "E_BUSY";
  auto memory=studioAllocate(arenaSize(c));if(!memory)return "E_RESOURCE";
  State candidate;candidate.config=c;candidate.app=state.app;layout(candidate,memory);
  if(!initialize(candidate)){free(memory);return "E_CAPACITY";}
  auto old=state.app->arena;auto app=state.app;
  candidate.epoch=++epochCounter;if(!candidate.epoch)candidate.epoch=++epochCounter;
  state=candidate;app->arena=memory;app->ownedBytes=arenaSize(c);free(old);return "OK";
}
void die(State &s,Organism &o) {
  o.active=0;occupy(s,o.cell,false);s.population--;s.counters.deaths++;
  s.freeHint=&o-s.organisms;foodAt(s,o.cell,min(15u,unsigned(s.world[o.cell]&15)+2));
}
int neighbor(const State &s,unsigned cell,unsigned direction) {
  unsigned w=s.config.width,x=cell%w,y=cell/w;
  if(direction==0)return x+1<w?int(cell+1):-1;
  if(direction==1)return y+1<w?int(cell+w):-1;
  if(direction==2)return x?int(cell-1):-1;
  return y?int(cell-w):-1;
}
void observations(const State &s,const Organism &o,int32_t *input) {
  input[0]=o.energy*127/1023;input[1]=o.health*127/100;input[2]=min(127u,unsigned(o.age)*127/800);
  for(unsigned d=0;d<4;d++){int n=neighbor(s,o.cell,d);input[3+d]=n<0||occupied(s,n)||!walkable(s.world[n])?-127:int(s.world[n]&15)*8-((s.world[n]>>4)==3?32:0);}
  input[7]=(s.world[o.cell]>>4)==3?-127:0;
}
void policyForward(const int8_t *g,const int32_t *input,int32_t *output) {
  int32_t hidden[4];
  for(unsigned j=0;j<4;j++){int32_t n=int(g[32+j])*127;for(unsigned i=0;i<8;i++)n+=int(g[j*8+i])*input[i];n=n<0?-((-n+16)/32):(n+16)/32;hidden[j]=constrain(n,0,127);}
  for(unsigned j=0;j<4;j++){int32_t n=int(g[52+j])*127;for(unsigned i=0;i<4;i++)n+=int(g[36+j*4+i])*hidden[i];n=n<0?-((-n+16)/32):(n+16)/32;output[j]=constrain(n,-127,127);}
}
void evolve(State &s) {
  auto &c=s.config;uint32_t firstChild=s.counters.nextId;unsigned before=s.population;
  for(unsigned i=0;i<c.capacity;i++) {
    auto &o=s.organisms[i];if(!o.active||o.id>=firstChild)continue;
    if(o.age<65535)o.age++;
    unsigned cost=1+o.metabolism+(o.age>180+(o.genome&63)*3?2:0);
    if(o.energy>cost)o.energy-=cost;else{o.energy=0;o.health=o.health>12?o.health-12:0;}
    if((s.world[o.cell]>>4)==3)o.health=o.health>8?o.health-8:0;
    if(!o.health||o.age>600+(o.genome&63)*4){die(s,o);continue;}
    if(random(s)%4<o.movement) {
      unsigned start=random(s)%4;int chosen=-1,best=-1000;int32_t scores[4]{};
      if(c.reserved[0]){int32_t input[8];observations(s,o,input);policyForward(s.genes+i*56,input,scores);s.policy.evaluations++;}
      for(unsigned d=0;d<4;d++) {
        int next=neighbor(s,o.cell,(start+d)%4);
        if(next<0||occupied(s,next)||!walkable(s.world[next]))continue;
        int score=c.reserved[0]?scores[(start+d)%4]:int(s.world[next]&15)*(o.sense+1);
        if(!c.reserved[0]&&(s.world[next]>>4)==3&&(o.behavior&1))score-=40;
        if(chosen<0||score>best){chosen=next;best=score;}
        if(!c.reserved[0]&&!(o.behavior&2))break;
      }
      if(chosen>=0){occupy(s,o.cell,false);o.cell=chosen;occupy(s,o.cell,true);if(o.energy)o.energy--;}
    }
    unsigned available=s.world[o.cell]&15,eaten=min(available,1u+o.metabolism/3);
    foodAt(s,o.cell,available-eaten);o.energy=min(1023u,unsigned(o.energy)+eaten*18);
    if(eaten&&o.health<100)o.health++;
    if(o.age>=8&&o.energy>unsigned(80+o.breed)&&s.population<c.capacity) {
      int cell=-1;unsigned start=random(s)%4;
      for(unsigned d=0;d<4;d++){int n=neighbor(s,o.cell,(start+d)%4);if(n>=0&&!occupied(s,n)&&walkable(s.world[n])){cell=n;break;}}
      if(cell>=0&&s.counters.nextId!=UINT32_MAX) {
        unsigned slot=s.freeHint;
        while(s.organisms[slot].active)slot=(slot+1)%c.capacity;
        auto &child=s.organisms[slot];child=o;child.id=s.counters.nextId++;child.cell=cell;
        if(c.reserved[0])memcpy(s.genes+slot*56,s.genes+i*56,56);
        child.age=0;child.health=100;child.energy=(o.energy-20)/2;o.energy=child.energy;
        child.generation=min(65535u,unsigned(o.generation)+1);s.counters.maxGeneration=max(s.counters.maxGeneration,uint32_t(child.generation));
        if(random(s)%1000<c.mutation) {
          int delta=(random(s)&1)?1:-1;unsigned trait=random(s)%6;
          if(trait==0)child.movement=constrain(int(child.movement)+delta,1,4);
          else if(trait==1)child.metabolism=constrain(int(child.metabolism)+delta,1,4);
          else if(trait==2)child.sense=constrain(int(child.sense)+delta,1,4);
          else if(trait==3)child.breed=constrain(int(child.breed)+delta*8,20,240);
          else if(trait==4)child.behavior^=1u<<(random(s)%2);
          child.genome^=1u<<(random(s)%8);s.counters.mutations++;
          if(c.reserved[0]){unsigned gene=random(s)%56;int8_t &v=s.genes[slot*56+gene];int delta=(random(s)&1?1:-1)*(1+random(s)%4);int next=constrain(int(v)+delta,-64,63);if(next==v)next=constrain(int(v)-delta,-64,63);v=next;s.policy.mutations++;}
        }
        occupy(s,cell,true);s.population++;s.counters.births++;s.freeHint=(slot+1)%c.capacity;
      }
    }
  }
  unsigned attempts=c.regeneration*c.width/4;
  for(unsigned i=0;i<attempts;i++) {
    unsigned cell=random(s)%cells(c);unsigned food=s.world[cell]&15;
    if(walkable(s.world[cell])&&food<15)foodAt(s,cell,food+1);
  }
  s.counters.tick++;if(before&&!s.population)s.counters.extinctions++;
}
SaveHeader header(bool configOnly=false) {
  SaveHeader h;h.config=state.config;h.counters=state.counters;bool neural=h.config.reserved[0];
  h.bytes=sizeof(h)+(neural?sizeof(PolicyRecord):0)+(configOnly?0:cells(h.config)+sizeof(Organism)*h.config.capacity+(neural?56*h.config.capacity:0));
  if(neural)memcpy(h.magic,configOnly?"BC05":"BS05",4);else if(configOnly)memcpy(h.magic,"BC04",4);
  return h;
}
uint32_t stateCRC(SaveHeader h,bool configOnly=false) {
  h.crc=0;uint32_t crc=studioCRC(&h,sizeof(h));auto pc=configOnly?PolicyRecord{}:state.policy;
  if(h.config.reserved[0])crc=studioCRC(&pc,sizeof(pc),crc);
  if(!configOnly){crc=studioCRC(state.world,cells(h.config),crc);crc=studioCRC(state.organisms,sizeof(Organism)*h.config.capacity,crc);if(h.config.reserved[0])crc=studioCRC(state.genes,56*h.config.capacity,crc);}
  return crc;
}
bool writeState(File &file,void *context) {
  auto h=static_cast<SaveHeader *>(context);bool configOnly=h->magic[1]=='C';auto pc=configOnly?PolicyRecord{}:state.policy;
  if(file.write(reinterpret_cast<uint8_t *>(h),sizeof(*h))!=sizeof(*h))return false;
  if(h->config.reserved[0]&&file.write(reinterpret_cast<uint8_t *>(&pc),sizeof(pc))!=sizeof(pc))return false;
  return configOnly||(file.write(state.world,cells(h->config))==cells(h->config)&&file.write(reinterpret_cast<uint8_t *>(state.organisms),sizeof(Organism)*h->config.capacity)==sizeof(Organism)*h->config.capacity&&(!h->config.reserved[0]||file.write(reinterpret_cast<uint8_t *>(state.genes),56*h->config.capacity)==56*h->config.capacity));
}
const char *loadState(const char *path) {
  if(viewBusy("bio"))return "E_BUSY";
  File file;const char *code=vaultOpenUser(path,file);if(strcmp(code,"OK"))return code;
  SaveHeader h;
  if(file.size()<sizeof(h)||file.read(reinterpret_cast<uint8_t *>(&h),sizeof(h))!=sizeof(h)||h.version!=1||h.headerBytes!=sizeof(h)||!validConfig(h.config)||h.bytes!=file.size())return "E_SAVE";
  bool neural=h.config.reserved[0];bool configOnly=!memcmp(h.magic,neural?"BC05":"BC04",4);PolicyRecord pc;
  if(neural&&(file.read(reinterpret_cast<uint8_t *>(&pc),sizeof(pc))!=sizeof(pc)||pc.version!=1||pc.evaluations>uint64_t(h.counters.tick)*h.config.capacity||pc.mutations>h.counters.births||(!configOnly&&pc.mutations!=h.counters.mutations)))return "E_SAVE";
  if(configOnly) {
    auto expected=h.crc;h.crc=0;uint32_t crc=studioCRC(&h,sizeof(h));if(neural)crc=studioCRC(&pc,sizeof(pc),crc);
    if(h.bytes!=sizeof(h)+(neural?sizeof(pc):0)||crc!=expected)return "E_CRC";
    return newWorld(h.config);
  }
  if(memcmp(h.magic,neural?"BS05":"BS04",4)||h.bytes!=sizeof(h)+(neural?sizeof(pc):0)+cells(h.config)+sizeof(Organism)*h.config.capacity+(neural?56*h.config.capacity:0))return "E_SAVE";
  auto memory=studioAllocate(arenaSize(h.config));if(!memory)return "E_RESOURCE";
  State candidate;candidate.config=h.config;candidate.counters=h.counters;candidate.policy=pc;candidate.app=state.app;layout(candidate,memory);memset(memory,0,arenaSize(h.config));
  bool ok=file.read(candidate.world,cells(h.config))==cells(h.config)&&file.read(reinterpret_cast<uint8_t *>(candidate.organisms),sizeof(Organism)*h.config.capacity)==sizeof(Organism)*h.config.capacity;
  if(neural){if(file.read(reinterpret_cast<uint8_t *>(candidate.genes),56*h.config.capacity)!=56*h.config.capacity)ok=false;for(unsigned i=0;i<56*h.config.capacity;i++)if(candidate.genes[i]<-64||candidate.genes[i]>63)ok=false;}
  auto expected=h.crc;h.crc=0;uint32_t crc=studioCRC(&h,sizeof(h));if(neural)crc=studioCRC(&pc,sizeof(pc),crc);crc=studioCRC(candidate.world,cells(h.config),crc);crc=studioCRC(candidate.organisms,sizeof(Organism)*h.config.capacity,crc);if(neural)crc=studioCRC(candidate.genes,56*h.config.capacity,crc);
  if(crc!=expected)ok=false;
  for(unsigned i=0;i<cells(h.config);i++){if((candidate.world[i]>>4)>3)ok=false;candidate.food+=candidate.world[i]&15;}
  uint32_t maximumId=0;
  for(unsigned i=0;i<h.config.capacity;i++) {
    auto &o=candidate.organisms[i];if(o.active>1)ok=false;if(!o.active)continue;
    if(o.cell>=cells(h.config)||!o.id||o.id>=h.counters.nextId||!o.lineage||!o.health||o.health>100||o.energy>1023||o.movement<1||o.movement>4||o.metabolism<1||o.metabolism>4||o.sense<1||o.sense>4||o.breed<20||o.breed>240||o.behavior>3||o.generation>h.counters.maxGeneration){ok=false;continue;}
    if(occupied(candidate,o.cell)||!walkable(candidate.world[o.cell]))ok=false;
    // IDs are unique independently of cell occupancy; loading is infrequent/bounded.
    for(unsigned j=0;j<i;j++)if(candidate.organisms[j].active&&candidate.organisms[j].id==o.id)ok=false;
    occupy(candidate,o.cell,true);candidate.population++;maximumId=max(maximumId,o.id);
  }
  if(!h.counters.rng||h.counters.deaths>uint64_t(h.config.initial)+h.counters.births||uint64_t(candidate.population)+h.counters.deaths!=uint64_t(h.config.initial)+h.counters.births||h.counters.nextId<=maximumId||h.counters.mutations>h.counters.births)ok=false;
  if(!ok){free(memory);return "E_SAVE";}
  auto old=state.app->arena;auto app=state.app;candidate.epoch=++epochCounter;state=candidate;app->arena=memory;app->ownedBytes=arenaSize(h.config);free(old);return "OK";
}
void status(Print &out,unsigned id,Guard &guard) {
  uint32_t energy=0,age=0,traits[4]{},genomes[16]{};
  for(unsigned i=0;i<state.config.capacity;i++){auto &o=state.organisms[i];if(o.active){energy+=o.energy;age+=o.age;traits[o.metabolism-1]++;genomes[o.genome>>4]++;}}
  uint32_t sorted[64];unsigned count=min(state.samples,64u);memcpy(sorted,state.durations,count*sizeof(uint32_t));
  for(unsigned i=1;i<count;i++){auto v=sorted[i];unsigned j=i;while(j&&sorted[j-1]>v){sorted[j]=sorted[j-1];j--;}sorted[j]=v;}
  State snapshot=state;uint32_t checksum=stateCRC(header());guard.release();
  auto &c=snapshot.config;auto &s=snapshot.counters;
  out.printf("{\"v\":1,\"id\":%u,\"ok\":true,\"code\":\"OK\",\"data\":{\"width\":%u,\"capacity\":%u,\"population\":%u,\"tick\":%u,\"births\":%u,\"deaths\":%u,\"mutations\":%u,\"extinctions\":%u,\"generation\":%u,\"energy_sum\":%u,\"age_sum\":%u,\"resources\":%u,\"running\":%s,\"pending\":%u,\"rate\":%u,\"seed\":%u,\"environment\":%u,\"mutation_permille\":%u,\"regeneration\":%u,\"initial_food\":%u,\"hazards\":%u,\"initial_population\":%u,\"tps_milli\":%u,\"tick_us\":%u,\"median_us\":%u,\"worst_us\":%u,\"execution_us\":%llu,\"arena_bytes\":%u,\"heap\":%u,\"largest\":%u,\"stack\":%u,\"core\":%u,\"epoch\":%u,\"crc\":%u,\"metabolism\":[%u,%u,%u,%u],\"genomes\":[",id,c.width,c.capacity,snapshot.population,s.tick,s.births,s.deaths,s.mutations,s.extinctions,s.maxGeneration,energy,age,snapshot.food,snapshot.running?"true":"false",snapshot.pending,c.rate,c.seed,c.environment,c.mutation,c.regeneration,c.food,c.hazards,c.initial,snapshot.running?snapshot.tps:0,snapshot.lastUs,count?sorted[count/2]:0,snapshot.worstUs,snapshot.totalUs,snapshot.app->ownedBytes,ESP.getFreeHeap(),ESP.getMaxAllocHeap(),snapshot.app->highwater.load(),snapshot.app->observedCore.load(),snapshot.epoch,checksum,traits[0],traits[1],traits[2],traits[3]);
  for(unsigned i=0;i<16;i++){if(i)out.print(',');out.print(genomes[i]);}out.printf("],\"neural\":%s,\"policy_evaluations\":%llu,\"gene_mutations\":%u,\"genome_bytes\":%u,\"policy_architecture\":\"8-4-4 Q5 INT8\"}}\n",c.reserved[0]?"true":"false",snapshot.policy.evaluations,snapshot.policy.mutations,c.reserved[0]?56:0);
}
}
unsigned bioCore(){return preferredCore;}
bool bioPrepare(App &app) {
  if(!mutex)mutex=xSemaphoreCreateMutexStatic(&mutexStorage);
  state=State{};state.app=&app;layout(state,app.arena);state.epoch=++epochCounter;
  return mutex&&arenaSize(state.config)<=app.ownedBytes&&initialize(state);
}
void bioRelease(){state=State{};}
void bioWork(App &app) {
  if(xSemaphoreTake(mutex,pdMS_TO_TICKS(2))!=pdTRUE)return;
  uint64_t now=esp_timer_get_time();
  if((state.running&&now>=state.nextDue)||state.pending) {
    uint64_t start=esp_timer_get_time();evolve(state);state.lastUs=esp_timer_get_time()-start;
    state.worstUs=max(state.worstUs,state.lastUs);state.totalUs+=state.lastUs;
    state.durations[state.samples++%64]=state.lastUs;
    if(state.pending)state.pending--;
    state.nextDue=now+1000000/state.config.rate;
    if(!state.window)state.window=now;
    state.windowTicks++;
    if(now-state.window>=1000000){state.tps=uint64_t(state.windowTicks)*1000000000/(now-state.window);state.window=now;state.windowTicks=0;}
    app.ticks=state.counters.tick;
  }
  xSemaphoreGive(mutex);
}
bool bioCommand(Print &out,Frame &frame,bool usb,unsigned id,const char *cmd,char *a,char *b) {
  if(strncmp(cmd,"BIO_",4))return false;
  auto done=[&](const char *code){
    if(!strcmp(code,"E_RESOURCE")){char data[160];snprintf(data,sizeof(data),"{\"reason\":\"heap_or_contiguous_margin_reduce_workload\",\"heap\":%u,\"largest\":%u,\"floor\":%u}",ESP.getFreeHeap(),ESP.getMaxAllocHeap(),settings.floor);reply(out,id,code,data);}else reply(out,id,code);return true;
  };
  if(!strcmp(cmd,"BIO_CORE")){uint32_t core;if(*b||!studioNumbers(a,&core,1)||core>1)return done("E_VALUE");if(state.app)return done("E_STATE");preferredCore=core;return done("OK");}
  if(!state.app)return done("E_SERVICE");
  if(safeMode&&strcmp(cmd,"BIO_STATUS")&&strcmp(cmd,"BIO_PAUSE")&&strcmp(cmd,"BIO_CANCEL")&&strcmp(cmd,"BIO_INSPECT")&&strcmp(cmd,"BIO_GENOME"))return done("E_SAFE_MODE");
  Guard guard;if(!guard.held)return done("E_BUSY");
  if(!strcmp(cmd,"BIO_STATUS")){if(*a||*b)return done("E_INPUT");status(out,id,guard);return true;}
  if(!strcmp(cmd,"BIO_NEW")) {
    uint32_t p[10];if((*b&&strcmp(b,"NEURAL"))||!studioNumbers(a,p,10))return done("E_INPUT");
    if(p[0]>128||p[1]>1024||p[2]>1024||p[4]>6||p[5]>1000||p[6]>64||p[7]>15||p[8]>100||p[9]>200)return done("E_VALUE");
    Config c;c.width=p[0];c.capacity=p[1];c.initial=p[2];c.seed=p[3];c.environment=p[4];c.mutation=p[5];c.regeneration=p[6];c.food=p[7];c.hazards=p[8];c.rate=p[9];c.reserved[0]=*b?1:0;c.reserved[1]=c.reserved[0];return done(newWorld(c));
  }
  if(!strcmp(cmd,"BIO_NEURAL")){if(*b||(strcmp(a,"ON")&&strcmp(a,"OFF")))return done("E_INPUT");Config c=state.config;c.reserved[0]=!strcmp(a,"ON");c.reserved[1]=c.reserved[0];return done(newWorld(c));}
  if(!strcmp(cmd,"BIO_GENOME")) {
    uint32_t target;if(*b||!studioNumbers(a,&target,1))return done("E_INPUT");if(!state.config.reserved[0])return done("E_STATE");
    for(unsigned i=0;i<state.config.capacity;i++){auto &o=state.organisms[i];if(o.active&&o.id==target){int8_t genes[56];int32_t input[8],output[4];memcpy(genes,state.genes+i*56,56);observations(state,o,input);policyForward(genes,input,output);uint32_t lineage=o.lineage;guard.release();out.printf("{\"v\":1,\"id\":%u,\"ok\":true,\"code\":\"OK\",\"data\":{\"id\":%u,\"lineage\":%u,\"weights\":[",id,target,lineage);for(unsigned j=0;j<56;j++){if(j)out.print(',');out.print(int(genes[j]));}out.print("],\"observations\":[");for(unsigned j=0;j<8;j++){if(j)out.print(',');out.print(input[j]);}out.print("],\"outputs\":[");for(unsigned j=0;j<4;j++){if(j)out.print(',');out.print(output[j]);}out.println("]}}");return true;}}
    return done("E_NOT_FOUND");
  }
  if(!strcmp(cmd,"BIO_RESET")){if(*a||*b)return done("E_INPUT");return done(newWorld(state.config));}
  if(!strcmp(cmd,"BIO_PAUSE")||!strcmp(cmd,"BIO_CANCEL")){if(*a||*b)return done("E_INPUT");state.running=false;state.pending=0;return done("OK");}
  if(!strcmp(cmd,"BIO_RUN")||!strcmp(cmd,"BIO_STEP")) {
    uint32_t value;if(*b||!studioNumbers(a,&value,1)||!value)return done("E_VALUE");
    if(!strcmp(cmd,"BIO_RUN")){if(value>200)return done("E_VALUE");state.config.rate=value;state.running=true;state.pending=0;state.window=0;state.windowTicks=0;}
    else {if(value>20000)return done("E_VALUE");if(state.running||state.pending)return done("E_BUSY");state.pending=value;}
    return done("OK");
  }
  if(!strcmp(cmd,"BIO_INSPECT")) {
    uint32_t target;if(*b||!studioNumbers(a,&target,1))return done("E_INPUT");
    for(unsigned i=0;i<state.config.capacity;i++){auto &o=state.organisms[i];if(o.active&&o.id==target){char data[400];snprintf(data,sizeof(data),"{\"id\":%u,\"lineage\":%u,\"x\":%u,\"y\":%u,\"age\":%u,\"energy\":%u,\"health\":%u,\"movement\":%u,\"metabolism\":%u,\"sense\":%u,\"reproduction_threshold\":%u,\"genome\":%u,\"generation\":%u,\"behavior\":%u}",o.id,o.lineage,o.cell%state.config.width,o.cell/state.config.width,o.age,o.energy,o.health,o.movement,o.metabolism,o.sense,80+o.breed,o.genome,o.generation,o.behavior);guard.release();reply(out,id,"OK",data);return true;}}
    return done("E_NOT_FOUND");
  }
  if(!strcmp(cmd,"BIO_SAVE")) {
    bool replace=!strcmp(b,"state:replace")||!strcmp(b,"config:replace");
    if(strcmp(b,"state")&&strcmp(b,"config")&&!replace)return done("E_INPUT");
    bool configOnly=!strcmp(b,"config")||!strcmp(b,"config:replace");auto h=header(configOnly);h.crc=stateCRC(h,configOnly);
    char digest[65];SHA256Builder hash;hash.begin();hash.add(reinterpret_cast<uint8_t *>(&h),sizeof(h));auto pc=configOnly?PolicyRecord{}:state.policy;
    if(h.config.reserved[0])hash.add(reinterpret_cast<uint8_t *>(&pc),sizeof(pc));
    if(!configOnly){hash.add(state.world,cells(h.config));hash.add(reinterpret_cast<uint8_t *>(state.organisms),sizeof(Organism)*h.config.capacity);if(h.config.reserved[0])hash.add(reinterpret_cast<uint8_t *>(state.genes),56*h.config.capacity);}
    hash.calculate();uint8_t bytes[32];hash.getBytes(bytes);for(unsigned i=0;i<32;i++)snprintf(digest+2*i,3,"%02x",bytes[i]);
    state.running=false;state.pending=0;return done(vaultWriteUser(a,h.bytes,writeState,&h,digest,replace));
  }
  if(!strcmp(cmd,"BIO_LOAD")){if(*b)return done("E_INPUT");return done(loadState(a));}
  if(!strcmp(cmd,"BIO_VIEW")) {
    if(*b)return done("E_INPUT");uint32_t since[2]{};
    bool supplied=strcmp(a,"-")!=0;if(supplied&&!studioNumbers(a,since,2,':'))return done("E_INPUT");
    bool baseline=supplied&&since[0]==state.previousEpoch&&since[1]==state.previousTick&&state.previousSession==frame.session&&state.previousEpoch==state.epoch;
    if(baseline&&since[1]==state.counters.tick){reply(out,id,"OK","{\"unchanged\":true}");return true;}
    if(viewBusy())return done("E_BUSY");
    unsigned n=cells(state.config),changed=0;
    if(baseline)for(unsigned i=0;i<n;i++)if(state.world[i]!=state.previous[i])changed++;
    bool delta=baseline&&changed*3<n;unsigned gridBytes=delta?changed*3:n;
    unsigned bytes=gridBytes+state.population*12;
    if(!bytes){char data[100];snprintf(data,sizeof(data),"{\"unchanged\":true,\"epoch\":%u,\"tick\":%u}",state.epoch,state.counters.tick);state.previousTick=state.counters.tick;reply(out,id,"OK",data);return true;}
    auto data=viewCreate(frame,usb,bytes,"bio");if(!data)return done("E_RESOURCE");
    unsigned offset=0;
    if(delta){for(unsigned i=0;i<n;i++)if(state.world[i]!=state.previous[i]){data[offset++]=i&255;data[offset++]=i>>8;data[offset++]=state.world[i];}}
    else {memcpy(data,state.world,n);offset=n;}
    for(unsigned i=0;i<state.config.capacity;i++){auto &o=state.organisms[i];if(o.active){memcpy(data+offset,&o.id,4);memcpy(data+offset+4,&o.lineage,4);memcpy(data+offset+8,&o.cell,2);memcpy(data+offset+10,&o.energy,2);offset+=12;}}
    memcpy(state.previous,state.world,n);state.previousEpoch=state.epoch;state.previousTick=state.counters.tick;state.previousSession=frame.session;
    char metadata[240];snprintf(metadata,sizeof(metadata),"\"width\":%u,\"epoch\":%u,\"tick\":%u,\"population\":%u,\"mode\":\"%s\",\"records\":%u,\"grid_bytes\":%u",state.config.width,state.epoch,state.counters.tick,state.population,delta?"delta":"full",delta?changed:n,gridBytes);
    guard.release();viewReply(out,id,metadata);return true;
  }
  return done("E_COMMAND");
}
}
