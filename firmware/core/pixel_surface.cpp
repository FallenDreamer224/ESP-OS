#include "pixel_surface.h"
#include <algorithm>
#include <cstdlib>
namespace os { namespace pfsurface {
namespace {
uint32_t hash(uint32_t n){n^=n>>16;n*=0x7feb352d;n^=n>>15;n*=0x846ca68b;return n^(n>>16);}
int lattice(int x,int y,uint32_t seed){return int(hash(uint32_t(x)*0x9e3779b9u^uint32_t(y)*0x85ebca6bu^seed)&255);}
int field(int x,int y,int period,uint32_t seed){
 // Integer bilinear value field; fixed two-dimensional footprint, no recursion.
 int X=x/period,Y=y/period,u=(x%period)*256/period,v=(y%period)*256/period;
 int a=lattice(X,Y,seed)*(256-u)+lattice(X+1,Y,seed)*u;
 int b=lattice(X,Y+1,seed)*(256-u)+lattice(X+1,Y+1,seed)*u;
 return (a*(256-v)+b*v)/65536;
}
int cellDistance(int x,int y,uint32_t seed){
 // Fine-grained masonry cells remain readable at32px and repeat in global coordinates.
 // Nine neighboring cells only. Purposeful stone seams/mineral cells.
 int X=x/7,Y=y/7,first=100000,second=100000;
 for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){
  uint32_t h=hash(uint32_t(X+dx)*31^uint32_t(Y+dy)*911^seed);
  int px=(X+dx)*7+1+int(h%5),py=(Y+dy)*7+1+int((h>>8)%5);
  int d=std::abs(x-px)+std::abs(y-py);
  if(d<first){second=first;first=d;}else if(d<second)second=d;
 }
 return second-first;
}
}
int relief(const advanced::Config &p,int m,int x,int y){
 if(p.quality<2||p.texture==0)return 0;
 int d=int(p.detail)*(int(p.quality)+1)/4;
 int coarse=field(x,y,21,p.materialSeed),fine=field(x,y,6,p.materialSeed+57);
 int value=0;
 if(m==0||m==1){ // Cellular fracture/mortar, no independent speckle fill.
  if(m==0)value=cellDistance(x,y,p.materialSeed)<2?-2:coarse>170?1:0;
  else value=y%4==0||(x+(y/4%2)*4)%8==0?-2:0;
  if(p.quality==3&&d>=60&&m==0&&fine<110&&(x-y*2)%13==0)value=-2;
 }else if(m==2){ // Grain distorted by bounded coherent knot fields.
  int grain=(x+field(x,y,24,p.materialSeed)/45+y/19)%7;
  value=grain==0?-1:grain>5?1:0;if(x%19==0)value=-2;
  if(p.quality==3&&d>=60&&y%7==0&&x%11<4)value=-2;
 }else if(m==3||m==4||m==5){
  value=y%23<2?-1:0;
  if(d>55&&x%31<2&&y%23<3)value=1;
  if(p.quality==3&&d>=60&&y%11==0&&x%7<4)value=-2;
  if(p.quality==3&&d>=60&&x%8==2&&y%8==2)value=1;
 }else if(m==6||m==7){
  value=(x+(coarse/35))%19<3?-1:0;
  if(d>55&&y%29<2)value=-2;
  if(d>70&&x%3==0&&y%3==0)value=1;
 }else if(m==8||m==9||m==18){
  value=(x+y/2+coarse/50)%27<3?1:0;
 }else if(m==11||m==12||m==14){
  value=(x+y/3)%9<2?-1:fine>180?1:0;
 }else if(m==15||m==16){value=coarse<80?-1:coarse>175?1:0;}
 else if(m==19){value=(y+coarse/25)%14<3?1:-1;}
 else if(m==20){value=cellDistance(x,y,p.materialSeed)<3?2:-1;}
 return value*int(p.texture)/80;
}
int layer(const advanced::Config &p,int m,int x,int y,bool edge){
 if(p.quality<2||!p.weather)return m;
 int mask=field(x,y,16,p.decor^0x8123);
 if(m==3&&mask<int(p.weather)*2&&(!edge||p.weather>65))return 4; // Corrosion patches, retained metal underneath.
 if((m==0||m==1)&&p.style==10&&mask<int(p.weather)*2)return 14; // Moss tied to a coherent moisture field.
 if(m==2&&p.style==6&&mask<int(p.weather))return 14;
 return m;
}
}}
