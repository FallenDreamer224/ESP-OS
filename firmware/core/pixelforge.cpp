#include "studio.h"
#include "pixel_advanced.h"
#include "vault.h"
#include <esp_timer.h>

namespace os {
namespace {
#pragma pack(push,1)
struct Parameters {
  uint16_t width=32;
  uint8_t category=0,colors=16,preset=0,symmetry=1,noise=30,variation=50;
  uint8_t outline=1,shading=65,density=50,complexity=4,detail=5,transparent=1;
  uint32_t seed=1;
};
struct ImageHeader {
  char magic[4]={'P','X','0','4'};uint16_t version=1,headerBytes=sizeof(ImageHeader);
  uint32_t bytes=0,crc=0;Parameters parameters;uint8_t palette[48]{};
};
#pragma pack(pop)
const uint32_t palettes[6][16]={
 {0x101822,0x18282d,0x243b36,0x315c42,0x457b4b,0x6aa65b,0xa8ca70,0xe5e9a6,0x42322c,0x775343,0xad7e55,0xd9ac72,0x2c5065,0x4385a0,0x82bfd1,0xe4f7e9},
 {0x090e21,0x1d1640,0x34275e,0x573675,0x87519b,0xbf68a0,0xe58abb,0xfbc1c8,0x263c6b,0x3764a2,0x54a2c1,0x8ce3d5,0x856041,0xd68d4d,0xf9c879,0xfcf5c7},
 {0x0d101e,0x20172c,0x3e2444,0x743c59,0xb76167,0xe89582,0xf4cbb1,0xfff4d6,0x25475e,0x327d83,0x53b99b,0x97d891,0x77663b,0xb7a454,0xe5d87b,0xffffff},
 {0x080c14,0x161d2b,0x273449,0x3a4b64,0x50657e,0x6a8098,0x879bb0,0xa6b6c7,0x394753,0x536371,0x71818d,0x93a1aa,0xb6c0c5,0xd1d9dd,0xe7edef,0xffffff},
 {0x1a142b,0x35264f,0x614174,0x9e5b9c,0xea7cb9,0xffa4c5,0xffd3db,0xfff4eb,0x32556e,0x488fa0,0x70cfbd,0xa5f0cc,0xa87857,0xe2a872,0xffd499,0xfff2bf},
 {0x151d26,0x263136,0x3b4840,0x5c684b,0x8b9866,0xbec98c,0xe5e6b6,0xfff5d6,0x4e3934,0x785446,0xa77b58,0xd2a878,0x36536b,0x56859b,0x8bb8c0,0xe4f0de}
};
struct State {
  App *app=nullptr;Parameters p;uint8_t palette[384]{},*pixels=nullptr,*scratch=nullptr;
  bool busy=false,ready=false,cancelled=false,advanced=false; advanced::Config advancedConfig;
  unsigned row=0,phase=0,iteration=0,iterations=0,completed=0,total=0;
  uint32_t crc=0,revision=0,heapBefore=0,minHeap=0,worstRow=0;
  uint64_t start=0,duration=0,work=0;
} state;
StaticSemaphore_t mutexStorage;SemaphoreHandle_t mutex=nullptr;
unsigned preferredCore=1;uint32_t revisions=0;
struct Guard {bool held;Guard():held(mutex&&xSemaphoreTake(mutex,pdMS_TO_TICKS(300))==pdTRUE){}void release(){if(held){xSemaphoreGive(mutex);held=false;}}~Guard(){release();}};
uint32_t mix(uint32_t n){n^=n>>16;n*=0x7feb352d;n^=n>>15;n*=0x846ca68b;return n^(n>>16);}
uint32_t randomAt(unsigned x,unsigned y,uint32_t salt=0){return mix(state.p.seed^x*0x9e3779b9u^y*0x85ebca6bu^salt);}
unsigned color(int value){
  // Index zero is an opaque color when transparency is off. Silhouettes retain
  // a distinct foreground index even with a two-color palette.
  if(!state.p.transparent&&state.p.category>=10)return unsigned(abs(value))%state.p.colors;
  return 1+unsigned(abs(value))%(state.p.colors-1);
}
bool valid(const Parameters &p) {
  return (p.width==8||p.width==16||p.width==24||p.width==32||p.width==48||p.width==64||p.width==96||p.width==128)&&
    p.category<33&&p.colors>=2&&p.colors<=16&&p.preset<6&&p.symmetry<=3&&p.noise<=100&&p.variation<=100&&p.outline<=1&&p.shading<=100&&p.density<=100&&p.complexity>=1&&p.complexity<=16&&p.detail<=16&&p.transparent<=1;
}
int digit(char c){if(c>='0'&&c<='9')return c-'0';if(c>='a'&&c<='f')return c-'a'+10;if(c>='A'&&c<='F')return c-'A'+10;return -1;}
void preset(uint8_t *rgb,unsigned number){for(unsigned i=0;i<16;i++){auto n=palettes[number][i];rgb[i*3]=n>>16;rgb[i*3+1]=n>>8;rgb[i*3+2]=n;}}
// Integer periodic value noise. Terrain's opposite edges use the same sample.
int noise(unsigned x,unsigned y,unsigned scale,uint32_t salt=0,bool tile=false) {
  unsigned w=state.p.width,period=tile?w-1:w;
  if(tile){x%=period;y%=period;}
  unsigned gx=x*scale/period,gy=y*scale/period,fx=(x*scale%period)*256/period,fy=(y*scale%period)*256/period;
  auto at=[&](unsigned a,unsigned b){return int(randomAt(a%scale,b%scale,salt)&255);};
  int top=(at(gx,gy)*int(256-fx)+at(gx+1,gy)*int(fx))/256;
  int bottom=(at(gx,gy+1)*int(256-fx)+at(gx+1,gy+1)*int(fx))/256;
  return (top*int(256-fy)+bottom*int(fy))/256;
}
int field(unsigned x,unsigned y,bool tile=false) {
  unsigned scale=2+state.p.complexity/2;
  return (noise(x,y,scale,11,tile)*3+noise(x,y,scale*2,41,tile))/4;
}
bool ellipse(int x,int y,int rx,int ry){return int64_t(x)*x*ry*ry+int64_t(y)*y*rx*rx<int64_t(rx)*rx*ry*ry;}
uint8_t generate(unsigned x,unsigned y) {
  auto &p=state.p;unsigned w=p.width,c=p.category;
  int X=int(x)*256/int(w)-128,Y=int(y)*256/int(w)-128,ax=abs(X),ay=abs(Y);
  uint32_t h=randomAt(x,y);int variation=int(p.variation)*int(mix(p.seed)%41)/100;
  unsigned base=color(3+int(mix(p.seed)%5));bool shape=false;
  if(c<5) {
    // Heads, torsos, limbs, eyes and category-specific appendages.
    int head=c==3?68:44;shape=ellipse(X,Y+65,head,40+variation/3);
    if(c==0||c==4)shape|=(ax<28&&Y>-35&&Y<55)||(Y>40&&Y<112&&ax>10&&ax<36)||(Y>-25&&Y<58&&ax>27&&ax<57);
    if(c==1)shape|=ellipse(X,Y+2,72+variation/2,75)||(Y<-78&&ax>28&&ax<48)||(Y>53&&Y<110&&ax>30&&ax<68);
    if(c==2)shape=(ax<52&&Y>-105&&Y<-38)||(ax<48&&Y>=-38&&Y<65)||(Y>60&&Y<112&&ax>15&&ax<49)||(ax<7&&Y<-103)||(Y>-20&&Y<50&&ax>50&&ax<78);
    if(c==3)shape|=ellipse(X,Y+2,40,68)||(Y>30&&Y<111&&ax>15&&ax<58)||(Y>-24&&Y<42&&ax>34&&ax<98&&abs(Y+X/3)<25);
    if(c==4)shape|=(Y<-87&&ax<62)||(Y>48&&Y<105&&ax<32);
    if(!shape)return 0;
    if(Y<-58&&Y>-76&&ax>14&&ax<28)return p.colors-1;
    if(c==2&&Y>-10&&Y<28&&ax<24)return color(10);
    if(c==1&&Y>-29&&Y<-14&&ax<33)return 1;
    return base;
  }
  if(c<10) {
    if(c==5){shape=(ax<22&&Y<-38&&Y>-105)||ellipse(X,Y-30,70,77);if(!shape)return 0;return Y>0?color(7+(h%3==0)):color(2);}
    if(c==6){shape=ax*2+abs(Y+5)<120&&Y>-112&&Y<112;return shape?color(X<0?4:8)+(p.colors>10&&ax<12?1:0):0;}
    if(c==7){shape=(abs(X+Y/3)<12&&Y>-100&&Y<112)||(Y<-40&&Y>-95&&X>-65&&X<75);return shape?color(Y<-40?10:4):0;}
    if(c==8){shape=ax<84&&Y>-70&&Y<94;return shape?(ay<9&&ax<15?p.colors-1:color(Y<-25?9:4)):0;}
    shape=ellipse(X,Y+20,61,61)||(ax<25&&Y>38&&Y<98)||(Y>85&&Y<108&&ax<75);
    return shape?color((ax+ay)/24+3):0;
  }
  if(c<17) {
    unsigned tx=x%(w-1),ty=y%(w-1);int f=field(tx,ty,true);uint32_t detail=randomAt(tx,ty);
    unsigned value=0;
    if(c==10)value=3+(f>145?2:0)+(detail%100<p.density?1:0); // grass blades and patches
    if(c==11)value=2+f/40+(abs(noise(tx,ty,5,75,true)-128)<10?3:0); // stone veins
    if(c==12)value=5+(f+int(tx*12+ty*4))%80/22; // sand ripples
    if(c==13)value=8+(f+int(ty*24))%100/28; // water bands
    if(c==14)value=11+f/70-(detail%100<10?4:0);
    if(c==15){value=4+f/70;for(unsigned i=0;i<p.detail;i++){int cx=mix(p.seed+i*19)%(w-1),cy=mix(p.seed+i*71+5)%(w-1);int dx=abs(int(tx)-cx),dy=abs(int(ty)-cy);dx=min(dx,int(w-1)-dx);dy=min(dy,int(w-1)-dy);int radius=1+mix(i+p.seed)%max(2u,w/7);int d=dx*dx+dy*dy;if(d<radius*radius)value=d>(radius-1)*(radius-1)?10:2;}}
    if(c==16)value=2+(f/24+(abs(int(tx)-int(ty))*3)%9)%10;
    return color(value);
  }
  if(c<23) {
    if(c<=19) {
      int radius=98;if(c==19)radius+=int(h%uint32_t(1+p.variation))-int(p.variation/2);
      if(X*X+Y*Y>radius*radius)return 0;
      int f=field(x,y);int shade=(X+Y)/38;
      if(c==17)return color(f/32+Y/28+9+shade);
      if(c==18){unsigned value=6+shade;for(unsigned i=0;i<p.detail;i++){int cx=int(mix(p.seed+i*5)%150)-75,cy=int(mix(p.seed+i*17)%150)-75;int d=(X-cx)*(X-cx)+(Y-cy)*(Y-cy);if(d<500)value=d>320?12:2;}return color(value);}
      return color(f/45+3+shade);
    }
    if(c==20){shape=(ax+ay<120)||(ax<9&&ay<124)||(ay<9&&ax<124)||(abs(ax-ay)<6&&ax<84);return shape?color(14-(ax+ay)/32):0;}
    if(c==21){shape=(ax<24+(Y+100)/4&&Y>-112&&Y<90)||(Y>20&&Y<95&&ax<95-abs(Y-60));if(!shape)return Y>90&&ax<24&&h%100<p.density?color(13):0;return color(ax<13?14:7);}
    int f=field(x,y);if(h%1000<p.detail)return p.colors-1;
    return f>int(210-p.density)?color(f/20+(X*X+Y*Y)/3000):0;
  }
  if(c==23) {
    // Deterministic rectangular rooms joined by L-shaped corridors.
    bool floor=false;int previousX=0,previousY=0;
    for(unsigned room=0;room<min(16u,3u+p.complexity);room++) {
      int cx=int(mix(p.seed+room*43)%180)-90,cy=int(mix(p.seed+room*97+11)%180)-90;
      int rw=18+mix(room+p.seed)%24,rh=15+mix(room+p.seed+45)%25;
      if(abs(X-cx)<rw&&abs(Y-cy)<rh)floor=true;
      if(room&&((abs(Y-previousY)<8&&X>=min(previousX,cx)&&X<=max(previousX,cx))||(abs(X-cx)<8&&Y>=min(previousY,cy)&&Y<=max(previousY,cy))))floor=true;
      previousX=cx;previousY=cy;
    }
    return floor?color(7):color(1);
  }
  if(c==24){int elevation=field(x,y)-(X*X+Y*Y)/150;return color(elevation<65?9:elevation<90?6:elevation<140?3:13);}
  if(c==25)return x==0||y==0||x+1==w||y+1==w||h%100<p.density?color(1):color(8);
  if(c==26)return color(field(x,y)*(p.colors-1)/256);
  if(c==27){int height=field(x,y),wet=noise(x,y,4,122);return color(height<75?9:height>180?14:wet<95?6:wet>165?4:3);}
  if(c==28) {
    // Mandelbrot, Q12 fixed point, bounded integer iterations.
    int64_t cr=int64_t(x)*12288/w-8192,ci=int64_t(y)*10240/w-5120,zr=0,zi=0;
    unsigned iteration=0,limit=8+p.complexity*3;
    for(;iteration<limit&&zr*zr+zi*zi<(int64_t(4)<<24);iteration++){auto r=(zr*zr-zi*zi)/4096+cr;zi=2*zr*zi/4096+ci;zr=r;}
    return iteration==limit?1:color(iteration);
  }
  if(c==29)return color((ax+ay)/(8+p.detail)+(x/(1+p.complexity)^y/(1+p.complexity)));
  if(c==30)return color((abs(ax-ay)/12+(ax*ay)/(400+20*p.detail))%16);
  if(c==31)return color((field(x,y)*(100-p.noise)+int(h&255)*p.noise)/100/16);
  uint32_t best=UINT32_MAX;unsigned nearest=0;
  for(unsigned point=0;point<min(24u,4u+p.complexity);point++) {
    int px=mix(p.seed+point*23)%w,py=mix(p.seed+point*79+8)%w;
    uint32_t d=(int(x)-px)*(int(x)-px)+(int(y)-py)*(int(y)-py);
    if(d<best){best=d;nearest=point;}
  }
  return color(nearest+best/(2+p.detail));
}
bool writeImage(File &file,void *context) {
  auto header=static_cast<ImageHeader *>(context);
  return file.write(reinterpret_cast<uint8_t *>(header),sizeof(*header))==sizeof(*header)&&file.write(state.pixels,state.p.width*state.p.width)==state.p.width*state.p.width;
}
void status(Print &out,unsigned id,Guard &guard) {
  State snapshot=state;guard.release();
  auto &p=snapshot.p;char rgb[97];for(unsigned i=0;i<p.colors*3;i++)snprintf(rgb+i*2,3,"%02x",snapshot.palette[i]);
  char data[1000];snprintf(data,sizeof(data),"{\"busy\":%s,\"ready\":%s,\"cancelled\":%s,\"progress\":%u,\"width\":%u,\"category\":%u,\"seed\":%u,\"colors\":%u,\"preset\":%u,\"symmetry\":%u,\"noise\":%u,\"variation\":%u,\"outline\":%u,\"shading\":%u,\"density\":%u,\"complexity\":%u,\"detail\":%u,\"transparent\":%s,\"generation_us\":%llu,\"work_us\":%llu,\"worst_row_us\":%u,\"buffer_bytes\":%u,\"arena_bytes\":%u,\"heap_before\":%u,\"heap_min\":%u,\"heap\":%u,\"largest\":%u,\"stack\":%u,\"core\":%u,\"crc\":%u,\"revision\":%u,\"palette\":\"%s\"}",snapshot.busy?"true":"false",snapshot.ready?"true":"false",snapshot.cancelled?"true":"false",snapshot.total?min(100u,snapshot.completed*100/snapshot.total):0,p.width,p.category,p.seed,p.colors,p.preset,p.symmetry,p.noise,p.variation,p.outline,p.shading,p.density,p.complexity,p.detail,p.transparent?"true":"false",snapshot.duration,snapshot.work,snapshot.worstRow,p.width*p.width,snapshot.app->ownedBytes,snapshot.heapBefore,snapshot.minHeap,ESP.getFreeHeap(),ESP.getMaxAllocHeap(),snapshot.app->highwater.load(),snapshot.app->observedCore.load(),snapshot.crc,snapshot.revision,rgb);reply(out,id,"OK",data);
}
}
unsigned pixelCore(){return preferredCore;}
bool pixelPrepare(App &app) {
  if(!mutex)mutex=xSemaphoreCreateMutexStatic(&mutexStorage);
  state=State{};state.app=&app;state.pixels=static_cast<uint8_t *>(app.arena);state.scratch=state.pixels+1024;preset(state.palette,0);
  return mutex&&app.ownedBytes>=2048;
}
void pixelRelease(){state=State{};}
void pixelWork(App &app) {
  if(xSemaphoreTake(mutex,pdMS_TO_TICKS(2))!=pdTRUE)return;
  if(!state.busy){xSemaphoreGive(mutex);return;}
  auto start=esp_timer_get_time();unsigned w=state.p.width,y=state.row,n=w*w;
  if(state.advanced){
    auto &p=state.advancedConfig;
    for(unsigned x=0;x<p.bw;x++)state.pixels[y*p.bw+x]=advanced::pixel(p,x+p.x,y+p.y);
    state.completed++;state.row++;
    if(state.row==p.bh){state.busy=false;state.ready=true;state.duration=esp_timer_get_time()-state.start;state.crc=studioCRC(state.pixels,p.bw*p.bh);}
    auto elapsed=uint32_t(esp_timer_get_time()-start);state.work+=elapsed;state.worstRow=max(state.worstRow,elapsed);state.minHeap=min(state.minHeap,uint32_t(ESP.getFreeHeap()));app.ticks=state.completed;xSemaphoreGive(mutex);return;
  }
  if(state.phase==0) {
    for(unsigned x=0;x<w;x++)state.pixels[y*w+x]=generate(x,y);
  }else if(state.phase==1) {
    for(unsigned x=0;x<w;x++) {
      unsigned neighbors=0;
      for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++)if(dx||dy){int xx=int(x)+dx,yy=int(y)+dy;if(xx<0||yy<0||xx>=int(w)||yy>=int(w)||state.pixels[yy*w+xx]==color(1))neighbors++;}
      state.scratch[y*w+x]=neighbors>=5?color(1):color(8);
    }
  }else {
    for(unsigned x=0;x<w;x++) {
      unsigned sx=(state.p.symmetry&1)?min(x,w-1-x):x,sy=(state.p.symmetry&2)?min(y,w-1-y):y;
      bool tile=state.p.category>=10&&state.p.category<=16;
      if(tile){sx%=w-1;sy%=w-1;}
      uint8_t value=state.scratch[sy*w+sx];
      bool edge=false;
      if(tile){unsigned period=w-1;edge=state.scratch[sy*w+(sx+period-1)%period]==0||state.scratch[sy*w+(sx+1)%period]==0||state.scratch[((sy+period-1)%period)*w+sx]==0||state.scratch[((sy+1)%period)*w+sx]==0;}
      else edge=(sx&&state.scratch[sy*w+sx-1]==0)||(sx+1<w&&state.scratch[sy*w+sx+1]==0)||(sy&&state.scratch[(sy-1)*w+sx]==0)||(sy+1<w&&state.scratch[(sy+1)*w+sx]==0);
      if(value&&state.p.outline&&edge)value=1;
      else if(value>1&&state.p.shading){unsigned lx=sx,ly=sy;if(state.p.category>=10&&state.p.category<=16){lx%=w-1;ly%=w-1;}if((lx+ly)*100/(w*2)>unsigned(100-state.p.shading))value=min(unsigned(state.p.colors-1),unsigned(value)+1);}
      state.pixels[y*w+x]=value;
    }
  }
  state.completed++;state.row++;
  if(state.row==w) {
    state.row=0;
    if(state.phase==0){if(state.iterations)state.phase=1;else{memcpy(state.scratch,state.pixels,n);state.phase=2;}}
    else if(state.phase==1){std::swap(state.pixels,state.scratch);if(++state.iteration==state.iterations){memcpy(state.scratch,state.pixels,n);state.phase=2;}}
    else {state.busy=false;state.ready=true;state.duration=esp_timer_get_time()-state.start;state.crc=studioCRC(state.pixels,n);}
  }
  auto elapsed=uint32_t(esp_timer_get_time()-start);state.work+=elapsed;state.worstRow=max(state.worstRow,elapsed);state.minHeap=min(state.minHeap,uint32_t(ESP.getFreeHeap()));app.ticks=state.completed;
  xSemaphoreGive(mutex);
}
bool pixelCommand(Print &out,Frame &frame,bool usb,unsigned id,const char *cmd,char *a,char *b) {
  if(strncmp(cmd,"PIX_",4))return false;
  auto done=[&](const char *code){
    if(!strcmp(code,"E_RESOURCE")){char data[160];snprintf(data,sizeof(data),"{\"reason\":\"heap_or_contiguous_margin_reduce_image\",\"heap\":%u,\"largest\":%u,\"floor\":%u}",ESP.getFreeHeap(),ESP.getMaxAllocHeap(),settings.floor);reply(out,id,code,data);}else reply(out,id,code);return true;
  };
  if(!strcmp(cmd,"PIX_CORE")){uint32_t core;if(*b||!studioNumbers(a,&core,1)||core>1)return done("E_VALUE");if(state.app)return done("E_STATE");preferredCore=core;return done("OK");}
  if(!state.app)return done("E_SERVICE");Guard guard;if(!guard.held)return done("E_BUSY");
  if(safeMode&&strcmp(cmd,"PIX_STATUS")&&strcmp(cmd,"PIX_ASTATUS")&&strcmp(cmd,"PIX_CANCEL"))return done("E_SAFE_MODE");
  if(!strcmp(cmd,"PIX_ADV")) {
    if(state.busy||viewBusy("pixel"))return done("E_BUSY");
    advanced::Config p;uint32_t values[31];static_assert(sizeof(p)==sizeof(values),"Wire layout");
    if(!studioNumbers(a,values,16)||!studioNumbers(b,values+16,15))return done("E_INPUT");memcpy(&p,values,sizeof(p));
    if(!advanced::valid(p))return done("E_VALUE");
    unsigned n=p.bw*p.bh;uint32_t before=ESP.getFreeHeap();auto memory=studioAllocate(n);if(!memory)return done("E_RESOURCE");
    auto app=state.app;auto old=app->arena;state=State{};state.app=app;state.advanced=true;state.advancedConfig=p;
    state.p.width=p.bw;state.p.colors=128;state.p.transparent=p.transparent;state.p.seed=p.structure;
    advanced::palette(p,state.palette);state.pixels=static_cast<uint8_t *>(memory);state.total=p.bh;
    state.busy=true;state.start=esp_timer_get_time();state.revision=++revisions;app->arena=memory;app->ownedBytes=n;free(old);state.heapBefore=before;state.minHeap=ESP.getFreeHeap();
    char response[48];snprintf(response,sizeof(response),"{\"revision\":%u}",state.revision);guard.release();reply(out,id,"OK",response);return true;
  }
  if(!strcmp(cmd,"PIX_ASTATUS")){
    if(*a||*b)return done("E_INPUT");if(!state.advanced)return done("E_STATE");
    State s=state;guard.release();char data[900];
    snprintf(data,sizeof(data),"{\"busy\":%s,\"ready\":%s,\"cancelled\":%s,\"progress\":%u,\"revision\":%u,\"crc\":%u,\"parameter_crc\":%u,\"generation_us\":%llu,\"work_us\":%llu,\"worst_row_us\":%u,\"arena_bytes\":%u,\"heap_before\":%u,\"heap_min\":%u,\"heap\":%u,\"largest\":%u,\"stack\":%u,\"core\":%u}",s.busy?"true":"false",s.ready?"true":"false",s.cancelled?"true":"false",s.completed*100/s.total,s.revision,s.crc,studioCRC(&s.advancedConfig,sizeof(s.advancedConfig)),s.duration,s.work,s.worstRow,s.app->ownedBytes,s.heapBefore,s.minHeap,ESP.getFreeHeap(),ESP.getMaxAllocHeap(),s.app->highwater.load(),s.app->observedCore.load());reply(out,id,"OK",data);return true;
  }
  // Explicit opt-in representation; old PIX_AVIEW/ASSET contracts remain unchanged.
  if(!strcmp(cmd,"PIX_CVIEW")){
    if(*a||*b)return done("E_INPUT");if(!state.advanced||!state.ready)return done("E_STATE");if(viewBusy())return done("E_BUSY");
    auto started=esp_timer_get_time();auto &p=state.advancedConfig;unsigned n=p.bw*p.bh,encoded=0;
    // Two passes, bounded by one16KiB crop. Worst-case RLE is never allocated.
    for(unsigned i=0;i<n;){unsigned run=1;while(run<255&&i+run<n&&state.pixels[i+run]==state.pixels[i])run++;i+=run;encoded+=2;}
    bool packed=encoded<n;unsigned bytes=packed?encoded:n;
    auto data=viewCreate(frame,usb,bytes,"pixel");if(!data)return done("E_RESOURCE");
    if(packed){unsigned at=0;for(unsigned i=0;i<n;){unsigned run=1;while(run<255&&i+run<n&&state.pixels[i+run]==state.pixels[i])run++;data[at++]=run;data[at++]=state.pixels[i];i+=run;}}
    else memcpy(data,state.pixels,n);
    unsigned encodingUs=esp_timer_get_time()-started;char rgb[769];for(unsigned i=0;i<384;i++)snprintf(rgb+i*2,3,"%02x",state.palette[i]);
    char metadata[1200];snprintf(metadata,sizeof(metadata),"\"width\":%u,\"height\":%u,\"colors\":128,\"revision\":%u,\"palette\":\"%s\",\"encoding\":\"%s\",\"decoded_size\":%u,\"decoded_crc\":%u,\"encoding_us\":%u",p.bw,p.bh,state.revision,rgb,packed?"rle8-v1":"raw8",n,state.crc,encodingUs);
    guard.release();viewReply(out,id,metadata);return true;
  }
  if(!strcmp(cmd,"PIX_AVIEW")){
    if(*a||*b)return done("E_INPUT");if(!state.advanced||!state.ready)return done("E_STATE");if(viewBusy())return done("E_BUSY");
    auto &p=state.advancedConfig;auto data=viewCreate(frame,usb,p.bw*p.bh,"pixel");if(!data)return done("E_RESOURCE");memcpy(data,state.pixels,p.bw*p.bh);
    char rgb[769];for(unsigned i=0;i<384;i++)snprintf(rgb+i*2,3,"%02x",state.palette[i]);
    char metadata[1000];snprintf(metadata,sizeof(metadata),"\"width\":%u,\"height\":%u,\"colors\":128,\"revision\":%u,\"palette\":\"%s\"",p.bw,p.bh,state.revision,rgb);guard.release();viewReply(out,id,metadata);return true;
  }
  if(!strcmp(cmd,"PIX_STATUS")){if(state.advanced)return done("E_STATE");if(*a||*b)return done("E_INPUT");status(out,id,guard);return true;}
  if(!strcmp(cmd,"PIX_CANCEL")){
    uint32_t revision;if(*b||(*a&&!studioNumbers(a,&revision,1)))return done("E_INPUT");
    if(*a&&revision!=state.revision)return done("E_TRANSFER");
    if(state.busy){state.busy=false;state.ready=false;state.cancelled=true;}return done("OK");
  }
  if(!strcmp(cmd,"PIX_GEN")) {
    if(state.busy||viewBusy("pixel"))return done("E_BUSY");
    uint32_t p[14];if(!studioNumbers(a,p,14))return done("E_INPUT");
    if(p[0]>=33||p[1]>128||p[3]>16||p[4]>=6||p[5]>3||p[6]>100||p[7]>100||p[8]>1||p[9]>100||p[10]>100||p[11]>16||p[12]>16||p[13]>1)return done("E_VALUE");
    Parameters q;q.category=p[0];q.width=p[1];q.seed=p[2];q.colors=p[3];q.preset=p[4];q.symmetry=p[5];q.noise=p[6];q.variation=p[7];q.outline=p[8];q.shading=p[9];q.density=p[10];q.complexity=p[11];q.detail=p[12];q.transparent=p[13];
    if(!valid(q))return done("E_VALUE");uint8_t palette[48];preset(palette,q.preset);
    if(strcmp(b,"-")){if(strlen(b)!=q.colors*6)return done("E_PALETTE");for(unsigned i=0;i<q.colors*3;i++){int hi=digit(b[2*i]),lo=digit(b[2*i+1]);if(hi<0||lo<0)return done("E_PALETTE");palette[i]=hi*16+lo;}}
    uint32_t before=ESP.getFreeHeap();auto memory=studioAllocate(2*q.width*q.width);if(!memory)return done("E_RESOURCE");
    auto app=state.app;auto old=app->arena;uint32_t heap=ESP.getFreeHeap();state=State{};state.app=app;state.p=q;memcpy(state.palette,palette,sizeof(palette));
    state.pixels=static_cast<uint8_t *>(memory);state.scratch=state.pixels+q.width*q.width;
    state.iterations=q.category==25?min(8u,unsigned(q.complexity)):0;state.total=q.width*(2+state.iterations);
    state.busy=true;state.start=esp_timer_get_time();state.revision=++revisions;app->arena=memory;app->ownedBytes=2*q.width*q.width;free(old);state.heapBefore=before;state.minHeap=min(heap,uint32_t(ESP.getFreeHeap()));
    char response[48];snprintf(response,sizeof(response),"{\"revision\":%u}",state.revision);guard.release();reply(out,id,"OK",response);return true;
  }
  if(!strcmp(cmd,"PIX_VIEW")) {
    if(state.advanced)return done("E_STATE");
    if(*a||*b)return done("E_INPUT");if(!state.ready)return done("E_STATE");if(viewBusy())return done("E_BUSY");
    unsigned n=state.p.width*state.p.width;auto data=viewCreate(frame,usb,n,"pixel");if(!data)return done("E_RESOURCE");memcpy(data,state.pixels,n);
    char rgb[97];for(unsigned i=0;i<state.p.colors*3;i++)snprintf(rgb+i*2,3,"%02x",state.palette[i]);
    char metadata[280];snprintf(metadata,sizeof(metadata),"\"width\":%u,\"colors\":%u,\"transparent\":%s,\"revision\":%u,\"palette\":\"%s\"",state.p.width,state.p.colors,state.p.transparent?"true":"false",state.revision,rgb);guard.release();viewReply(out,id,metadata);return true;
  }
  if(!strcmp(cmd,"PIX_SAVE")) {
    if(state.advanced)return done("E_STATE"); // Advanced PNG uses verified FileVault upload, never PX04 reinterpretation.
    if(*b&&strcmp(b,"CONFIRM"))return done("E_INPUT");if(!state.ready)return done("E_STATE");
    ImageHeader h;h.parameters=state.p;memcpy(h.palette,state.palette,sizeof(h.palette));h.bytes=sizeof(h)+state.p.width*state.p.width;
    h.crc=studioCRC(&h,sizeof(h));h.crc=studioCRC(state.pixels,state.p.width*state.p.width,h.crc);
    char digest[65];studioDigest(&h,sizeof(h),state.pixels,state.p.width*state.p.width,nullptr,0,digest);
    return done(vaultWriteUser(a,h.bytes,writeImage,&h,digest,!strcmp(b,"CONFIRM")));
  }
  return done("E_COMMAND");
}
}
