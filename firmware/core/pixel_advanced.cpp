#include "pixel_advanced.h"
#include "pixel_geometry.h"
#include "pixel_surface.h"
#include <algorithm>
#include <cstdlib>
namespace os { namespace advanced {
namespace {
enum Mat {Stone,Brick,Wood,Metal,Rust,Gold,Leather,Fabric,Glass,Crystal,Skin,Fur,Scales,Grass,Leaves,Soil,Sand,Snow,Ice,Water,Lava};
const uint32_t bases[]={0x838c9a,0xa76a58,0x9f7044,0x91adbf,0x9a593c,0xdcb357,0x795342,0x7966a7,0x74b9c5,0x73c8d5,0xd6a180,0xb57c53,0x678c68,0x72904b,0x427555,0x79604a,0xd4b57b,0xd0e0e7,0x80bdd9,0x387ea4,0xf47b37};
uint32_t hash(uint32_t n){n^=n>>16;n*=0x7feb352d;n^=n>>15;n*=0x846ca68b;return n^(n>>16);}
uint32_t rnd(const Config &p,int x,int y,unsigned salt=0){return hash(p.decor^uint32_t(x)*0x9e3779b9u^uint32_t(y)*0x85ebca6bu^salt);}
int clamp(int x,int a,int b){return std::max(a,std::min(b,x));}
int tri(int x,int period){x=(x%period+period)%period;return std::abs(x-period/2);}
int detail(const Config &p){return int(p.detail)*(int(p.quality)+1)/4;}
struct Surface {int mat=-1,z=0,nx=0,ny=0,region=0;};
struct Painter {
 int u,v;Surface s;
 void rect(int x,int y,int w,int h,int m,int z=12,int region=0){
  if(u<x||v<y||u>=x+w||v>=y+h)return;
  int dx=std::min(u-x,x+w-1-u),dy=std::min(v-y,y+h-1-v);
  s={m,z+std::min(4,std::min(dx,dy)),dx<3?(u<x+w/2?-70:70):0,dy<3?(v<y+h/2?-70:70):0,region};
 }
 void oval(int x,int y,int rx,int ry,int m,int z=12,int region=0){
  int dx=(u-x)*128/rx,dy=(v-y)*128/ry;
  if(dx*dx+dy*dy>16384)return;
  s={m,z+(16384-dx*dx-dy*dy)/1800,dx,dy,region};
 }
 void poly(int ax,int ay,int bx,int by,int cx,int cy,int m,int z=14){
  int a=(bx-ax)*(v-ay)-(by-ay)*(u-ax),b=(cx-bx)*(v-by)-(cy-by)*(u-bx),c=(ax-cx)*(v-cy)-(ay-cy)*(u-cx);
  if((a>=0&&b>=0&&c>=0)||(a<=0&&b<=0&&c<=0))s={m,z,0,-35,0};
 }
};
Surface scene(const Config &p,int X,int Y){
 if(p.kind>=7){auto hit=pfstudio::surface(p,X,Y);return {hit.mat,hit.z,hit.nx,hit.ny,hit.region};}
 int u=X*128/int(p.width),v=Y*128/int(p.height);if(X<0||Y<0||X>=int(p.width)||Y>=int(p.height))return {};
 if(p.style==0){u=u/3*3;v=v/3*3;}
 int d=detail(p),variation=int(hash(p.structure)%7)-3;Painter q{u,v,{}};
 if(p.kind==0){ // Anatomically anchored front-view figures, consistent layered identity.
  int c=p.subtype,body=17+int(p.semantic)/20,head=15+variation/2;
  if(p.symmetry&&c!=7)q.u=u=64-std::abs(u-64);
  if(c==6){q.oval(64,83,43,31,Glass,8);q.oval(49,78,5,8,Stone,20);q.oval(79,78,5,8,Stone,20);q.rect(58,94,12,2,Crystal,20);return q.s;}
  if(c==7){q.poly(28,52,38,16,53,45,Fur);q.poly(75,45,90,16,99,52,Fur);q.oval(64,80,24,32,Fur);q.oval(64,49,29,26,Fur,18);q.oval(64,60,14,12,Snow,22);q.rect(60,56,8,5,Leather,25);q.rect(47,42,5,5,Stone,25);q.rect(76,42,5,5,Stone,25);q.oval(95,98,16,11,Fur,6);return q.s;}
  int suit=c==4||p.style==8?Metal:c==5?Snow:c==1?Fabric:c==8?Snow:Fabric;
  int skin=c==3?Scales:c==4?Metal:c==8?Snow:Skin;
  q.rect(64-body,51,body*2,40,suit,12); // torso behind arms/head
  q.rect(40,82,17,31,c==8?Snow:Leather,9);q.rect(71,82,17,31,c==8?Snow:Leather,9);
  q.rect(36,108,23,9,Leather,14);q.rect(69,108,23,9,Leather,14);
  q.oval(64,31,head,21,skin,24);q.rect(57,47,14,7,skin,15);
  q.oval(35,65,10,18,suit,15);q.oval(93,65,10,18,suit,15);q.oval(33,83,7,8,skin,19);q.oval(95,83,7,8,skin,19);
  if(c==0||c==3){q.rect(48,57,32,24,Metal,22);q.oval(43,56,13,8,Metal,25);q.oval(85,56,13,8,Metal,25);q.rect(62,59,4,20,Gold,26);}
  if(c==1){q.poly(64,3,43,25,82,25,Fabric,27);q.rect(44,24,40,5,Gold,27);q.rect(49,58,4,36,Gold,21);q.rect(75,58,4,36,Gold,21);}
  if(c==2){q.poly(48,23,35,27,49,36,Skin,24);q.poly(80,23,93,27,79,36,Skin,24);q.rect(48,15,32,9,Wood,26);}
  if(c==4){q.rect(48,13,32,32,Metal,27);q.rect(52,24,24,10,Glass,31);q.rect(59,5,10,8,Gold,26);q.rect(54,59,20,12,Rust,27);q.rect(59,62,10,5,Crystal,30);}
  if(c==5){q.oval(64,30,25,27,Snow,25);q.oval(64,30,20,19,Glass,31);q.rect(49,61,30,15,Metal,24);q.rect(55,65,7,5,Lava,29);q.rect(68,65,6,5,Water,29);}
  if(c==0||c==2||c==3){q.oval(64,17,head,8,Wood,29);q.rect(49,17,5,13,Wood,29);q.rect(75,17,5,13,Wood,29);}
  if(c!=4&&c!=5){q.rect(55,29,4,4,Stone,35);q.rect(70,29,4,4,Stone,35);if(d>18)q.rect(60,42,8,2,Leather,35);}
  q.rect(45,84,38,5,Leather,29);q.rect(60,84,8,5,Gold,31);
  if(d>30){q.rect(48,92,4,11,Metal,20);q.rect(76,92,4,11,Metal,20);q.rect(39,54,4,3,Gold,30);q.rect(85,54,4,3,Gold,30);}
  if(d>50&&c!=4&&c!=5){q.rect(58,14,13,6,Wood,28);q.rect(47,19,6,13,Wood,28);q.rect(75,19,6,13,Wood,28);}
  if(d>65){q.rect(58,61,12,2,Gold,30);q.rect(60,65,8,2,Gold,30);q.oval(64,71,3,4,Crystal,30);}
  // Equipment position belongs to the figure; decoration seed changes engraving only.
  if(c==1){q.rect(100,25,4,80,Wood,28);q.oval(102,23,8,10,Crystal,32);}
  else if(c==0||c==2||c==3){q.poly(25,40,19,51,24,89,Metal,28);q.poly(25,40,30,51,24,89,Metal,28);q.rect(15,86,22,4,Gold,29);q.rect(22,90,5,15,Leather,28);}
 }else if(p.kind==1){ // Equipment: blade/guard/grip/pommel and shield layers.
  int c=p.subtype;
  if(c==3){q.poly(30,22,98,22,64,111,Metal,14);q.poly(30,22,29,66,64,111,Metal,14);q.poly(98,22,99,66,64,111,Metal,14);q.poly(40,32,88,32,64,96,Fabric,20);q.rect(59,33,10,55,Gold,25);q.rect(44,53,40,7,Gold,25);q.oval(64,58,7,8,Crystal,30);}
  else if(c==4){q.oval(64,44,38,28,Metal,16);q.rect(27,44,74,38,Metal,17);q.rect(39,52,50,7,Stone,28);q.rect(60,48,8,41,Gold,28);}
  else {q.rect(59,69,10,43,Leather,16);q.oval(64,113,9,7,Gold,21);
   if(c==1){q.rect(60,13,8,65,Wood,18);q.poly(29,15,61,28,22,65,Metal,24);q.poly(61,28,29,15,23,33,Metal,24);q.poly(66,28,98,15,105,63,Metal,23);}
   else if(c==2){q.rect(60,27,8,80,Wood,16);q.oval(64,25,18,21,Gold,22);q.oval(64,25,12,16,Crystal,26);}
   else {q.poly(64,6,49,29,64,81,Metal,18);q.poly(64,6,79,29,64,81,Metal,18);q.rect(39,77,50,7,Gold,24);q.poly(39,77,34,86,52,81,Gold,24);q.poly(89,77,94,86,76,81,Gold,24);if(d>25)q.rect(62,29,4,40,Glass,23);}
   if(d>35){q.rect(57,93,14,3,Gold,24);q.rect(57,103,14,3,Gold,24);q.oval(64,81,6,5,Crystal,29);}
  }
 }else if(p.kind==2){ // Buildings; roof/walls/window frames have coherent planes.
  bool sci=p.subtype==1||p.style==8||p.style==9,iso=p.subtype==2||p.style==5;
  if(p.style==4){q.rect(23,25,82,76,sci?Metal:Rust,20);q.rect(60,25,7,76,Wood,30);q.rect(23,60,82,6,Wood,29);q.rect(35,83,18,14,Glass,29);q.rect(80,35,10,12,Brick,31);}
  else if(iso){q.poly(19,56,64,77,64,115,sci?Metal:Brick,10);q.poly(19,56,19,94,64,115,sci?Metal:Brick,10);q.poly(64,77,109,55,109,94,sci?Metal:Stone,6);q.poly(64,77,64,115,109,94,sci?Metal:Stone,6);q.poly(16,53,64,25,113,53,sci?Metal:Rust,30);q.poly(16,53,64,78,113,53,sci?Metal:Rust,30);q.rect(37,76,10,20,Wood,20);q.rect(79,78,13,10,Glass,23);}
  else {int left=p.subtype==3?38:24,right=p.subtype==3?90:104,top=p.subtype==3?24:49;
   q.rect(left,top,right-left,67,sci?Metal:Brick,14);q.rect(left+4,top+3,right-left-8,61,sci?Metal:Stone,16);
   if(sci){q.rect(17,39,94,11,Metal,22);q.rect(23,32,82,8,Metal,27);q.rect(32,18,5,15,Metal,27);q.rect(29,17,12,3,Crystal,28);}
   else {q.poly(left-8,top+3,64,top-32,right+8,top+3,Brick,29);q.rect(left-8,top+2,right-left+16,5,Wood,28);q.rect(82,top-23,9,23,Brick,21);}
   q.rect(55,86,19,30,sci?Metal:Wood,20);q.rect(58,89,13,27,sci?Stone:Leather,24);q.rect(67,101,3,3,Gold,29);
   for(int i=0;i<2;i++){int wx=left+9+i*(right-left-32);q.rect(wx-3,64-3,20,23,sci?Metal:Wood,23);q.rect(wx,64,14,17,Glass,25);q.rect(wx+6,64,2,17,Gold,28);q.rect(wx,72,14,2,sci?Crystal:Wood,28);}
   if(d>25){q.rect(25,52,5,64,sci?Metal:Wood,27);q.rect(98,52,5,64,sci?Metal:Wood,27);q.rect(28,91,27,4,sci?Metal:Wood,28);q.rect(76,91,24,4,sci?Metal:Wood,28);}
   if(d>65){q.oval(64,40,6,5,sci?Crystal:Glass,33);q.rect(60,33,8,2,sci?Metal:Wood,34);q.rect(36,95,3,15,sci?Crystal:Wood,30);q.rect(86,95,3,15,sci?Crystal:Wood,30);}
   if(d>55){q.rect(45,54,38,6,sci?Crystal:Gold,30);q.rect(31,110,20,6,Soil,27);q.oval(36,106,7,5,Leaves,29);q.oval(47,107,6,4,Leaves,29);}
  }
 }else if(p.kind==3){ // Nature: branching crown volumes or stratified rock.
  if(p.subtype==2){q.oval(63,91,43,22,Stone,10);q.poly(23,88,42,49,82,43,Stone,19);q.poly(42,49,100,71,82,43,Stone,24);q.poly(82,43,100,71,105,94,Stone,15);if(d>25)q.poly(47,52,42,88,60,96,Soil,26);}
  else {q.rect(57,66,15,51,Wood,17);q.poly(64,82,37,63,44,60,Wood,19);q.poly(67,72,90,48,95,51,Wood,19);q.poly(57,113,45,119,68,119,Wood,15);
   q.oval(44,61,28,22,Leaves,18);q.oval(82,59,29,26,Leaves,21);q.oval(64,34,29,27,Leaves,27);q.oval(41,40,22,20,Leaves,24);q.oval(85,31,22,19,Leaves,24);
   if(p.subtype==1){q.oval(40,84,24,20,Leaves,28);q.oval(78,87,31,19,Leaves,30);}
   if(d>60&&q.s.mat==Leaves){int cx=u/12*12+6,cy=v/10*10+5;q.oval(cx,cy,7,5,Leaves,q.s.z+2);}
   if(q.s.mat==Leaves&&d>40&&rnd(p,u/8,v/8)%100<p.density/3)q.oval(u/8*8+3,v/8*8+3,2,2,p.subtype==1?Lava:Gold,32);
  }
 }else if(p.kind==4||p.kind==5){ // Seamless surfaces and dedicated isometric diamond.
  if(p.kind==5&&std::abs(u-64)*2+std::abs(v-64)*2>124)return {};
  q.s={int(p.material),12,0,0,0};
  if(p.kind==5){q.s.nx=-30;q.s.ny=-50;if(v>103)q.s={Soil,6,0,90,0};}
 }else if(p.kind==6){ // Inventory: readable vessel silhouette and contained liquid.
  if(p.subtype==1){q.poly(64,12,30,45,64,116,Crystal,20);q.poly(64,12,98,45,64,116,Crystal,20);q.poly(64,12,50,46,64,116,Glass,28);}
  else if(p.subtype==2){q.oval(64,65,42,35,Gold,14);q.oval(64,65,33,27,Gold,24);q.poly(64,43,48,74,80,74,Metal,28);}
  else {q.oval(64,80,32,33,Glass,13);q.rect(52,27,24,41,Glass,14);q.oval(64,87,26,20,Water,19);q.rect(50,25,28,10,Gold,22);q.rect(55,14,18,13,Wood,20);if(d>30){q.rect(44,70,7,22,Snow,26);q.rect(54,40,4,17,Snow,25);q.rect(60,79,13,12,Fabric,28);}}
 }
 return q.s;
}
// Distinct material microstructure; no material is just recolored white noise.
int texture(const Config &p,int m,int x,int y,int &glint){
 int fx=x,fy=y;int d=detail(p),scale=p.style==0?4:p.style==1?4:p.style==4?3:p.quality<2?3:2;
 x/=scale;y/=scale;x+=int(hash(p.materialSeed)&31);y+=int(hash(p.materialSeed+1)&31);int a=0;uint32_t r=hash(p.materialSeed^uint32_t(x/5)*917u^uint32_t(y/5)*131u);
 switch(m){
 case Stone:a=tri(x+(y/7)*3,19)<2||tri(y+x/9,13)<1?-2:0;if(d>55&&r%13==0)a--;break;
 case Brick:a=(y%7==0||(x+(y/7%2)*8)%16==0)?-3:((y%7==1)?1:0);break;
 case Wood:{int knot=(x%31-15)*(x%31-15)+(y%23-11)*(y%23-11)*2;int grain=tri(x+(y/4)%3+(knot<90?knot/15:0),9);a=grain<2?-1:grain>3?1:0;if(x%23==0)a=-3;break;}
 case Metal:glint=tri(x+y/4,25)<2?2:0;a=(d>30&&y%17==0&&x%9<5)?-1:0;if(x%24<2&&y%24<2){a=1;glint=2;}break;
 case Rust:a=(r%9<3&&tri(x+y,17)<6)?-2:0;glint=(x+y)%23==0?1:0;break;
 case Gold:a=(x+2*y)%17==0?-1:0;glint=tri(x-y,22)<3?2:0;break;
 case Leather:a=x%18==0||y%21==0?-2:0;if(d>45&&(x%18==2&&y%3==0))a=1;break;
 case Fabric:a=tri(x+y/9,14)<3?-1:0;if(d>60)a+=(x%2==0&&y%2==0);if(x%27==0)a=-2;break;
 case Glass:glint=tri(x+y,31)<3?3:0;a=tri(x-y,37)<3?-1:0;break;
 case Crystal:a=(x/8+y/13)%3-1;glint=tri(x*2-y,29)<2?3:0;break;
 case Skin:a=0;if(d>65&&r%23==0)a=-1;break;
 case Fur:a=tri(x+y/3,7)<2?-1:1;break;
 case Scales:a=(y%6==0||tri(x+(y/6%2)*4,8)<1)?-2:0;glint=y%6==1?1:0;break;
 case Grass:a=tri(x*2+y/4,9)<2?-1:0;if(d>25&&y%9<3&&x%5<2)a=1;break;
 case Leaves:{int lx=x%8-4,ly=y%7-3;a=std::abs(lx)+std::abs(ly)*2<5?1:-1;if(lx==0&&std::abs(ly)<3)a=-1;break;}
 case Soil:a=(x+3*y)%11==0?1:(r%5==0?-1:0);break;
 case Sand:a=tri(y+x/8,11)<2?-1:1;break;
 case Snow:a=(x+y/3)%23==0?1:0;glint=d>70&&(r%37==0)?2:0;break;
 case Ice:a=tri(x+y*2,29)<1?-2:0;glint=tri(x-y,31)<2?2:0;break;
 case Water:a=tri(y+(x/9)%3,15)<3?1:-1;glint=tri(y+(x/7)%3,15)<1?2:0;break;
 case Lava:a=tri(x+y/5,19)<2||tri(y+x/7,17)<2?2:-1;glint=a==2?3:0;break;
 }
 if(p.quality==3&&d>60){
  if(m==Wood&&tri(fx+fy/13,11)==0)a--;
  if(m==Stone&&tri(fx+fy/5,37)==0&&fy%17<7)a--;
  if(m==Metal&&fy%27==0&&fx%17<9)a--;
  if(m==Fabric&&(fx%3==0&&fy%3==0))a++;
  if(m==Water&&tri(fx+fy/3,23)<2&&tri(fy,17)<3)glint=2;
  if(m==Leaves&&tri(fx+fy/2,9)<2)glint=1;
 }
 if(p.quality==0||d<15)return 0;
 if(p.style==7&&m==Wood&&x%17==0)a=-3;
 if(p.style==8&&m==Metal&&y%12==0)a=-2;
 if(p.style==10&&(m==Leaves||m==Grass))a+=(x/7+y/5)%2;
 return a*int(p.texture)/65;
}
}
bool valid(const Config &p){static const unsigned subtypes[]={8,5,3,3,1,1,3};return p.width>=16&&p.width<=256&&p.height>=16&&p.height<=256&&p.bw>=8&&p.bw<=128&&p.bh>=8&&p.bh<=128&&p.x<=p.width&&p.y<=p.height&&p.x+p.bw<=p.width&&p.y+p.bh<=p.height&&((p.kind<=6&&p.subtype<subtypes[p.kind])||pfstudio::validRecipe(p.kind,p.subtype))&&p.style<11&&p.quality<4&&p.detail<=100&&p.texture<=100&&p.weather<=100&&p.outline<=2&&p.shadow<=100&&p.light<8&&p.intensity<=100&&p.ambient<=100&&p.material<21&&p.density<=100&&p.symmetry<=1&&p.dither<=1&&p.transparent<=1&&p.background<=0xffffff&&p.edge<=0xffffff&&p.accent<=0xffffff&&p.semantic<=100&&p.lightColor<=0xffffff;}
void palette(const Config &p,uint8_t *rgb){
 for(int i=0;i<128;i++)for(int k=0;k<3;k++)rgb[i*3+k]=0;
 for(int k=0;k<3;k++){rgb[k]=(p.background>>(16-k*8))&255;rgb[3+k]=(p.edge>>(16-k*8))&255;}
 for(int m=0;m<21;m++)for(int s=0;s<5;s++)for(int k=0;k<3;k++){
  int base=(bases[m]>>(16-k*8))&255;if(m==Fabric)base=(p.accent>>(16-k*8))&255;
  static const int studioTones[]={38,58,80,106,130};
  int value=base*(p.kind>=7?studioTones[s]:40+s*28)/100+(s<2?(k==2?8:0):(k==0?6:0));
  if(p.style==6)value=value*75/100+(k==2?9:0);
  if(p.style==9)value=value*85/100+(m==Glass||m==Crystal?(k==0?25:15):0);
  if(p.style==10&&m==Leaves)value=value*(k==1?110:95)/100;
  if(s>=3)value+=int((p.lightColor>>(16-k*8))&255)*int(p.intensity)*(s-2)/4000;
  if(p.style==0)value=value/32*32;
  rgb[(2+m*5+s)*3+k]=clamp(value,0,255);
 }
}
uint8_t pixel(const Config &p,int x,int y){
 // Seamless surfaces use the same exact boundary sample and wrapped neighbors.
 bool tile=p.kind==4;int W=p.width,H=p.height;if(tile){x%=W-1;y%=H-1;}
 auto at=[&](int xx,int yy){if(tile){xx=(xx+W-1)%(W-1);yy=(yy+H-1)%(H-1);}return scene(p,xx,yy);};
 Surface c=at(x,y);if(c.mat<0)return 0;
 Surface l=at(x-1,y),r=at(x+1,y),t=at(x,y-1),b=at(x,y+1);
 bool edge=l.mat<0||r.mat<0||t.mat<0||b.mat<0;
 if(p.outline&&p.style!=3&&edge&&!tile)return 1;
 if(p.outline==2&&!tile&&(at(x-2,y).mat<0||at(x+2,y).mat<0||at(x,y-2).mat<0||at(x,y+2).mat<0))return 1;
 static const int dx[]={0,90,128,90,0,-90,-128,-90},dy[]={-128,-90,0,90,128,90,0,-90};
 int nx=c.nx+(l.z-r.z)*3,ny=c.ny+(t.z-b.z)*3;
 if(p.kind>=7){nx=c.nx+clamp(l.z-r.z,-3,3)*2;ny=c.ny+clamp(t.z-b.z,-3,3)*2;}
 if(tile||p.kind==5){int g=0;auto relief=[&](int xx,int yy){xx=(xx+W-1)%(W-1);yy=(yy+H-1)%(H-1);return texture(p,c.mat,xx,yy,g);};nx+=(relief(x-1,y)-relief(x+1,y))*35;ny+=(relief(x,y-1)-relief(x,y+1))*35;}
 int lit=-(nx*dx[p.light]+ny*dy[p.light])/128;
 if(p.kind>=7)lit=-lit; // Geometry carries screen-space outward normals.
 int shade=1+int(p.ambient)/35+lit*int(p.intensity)/(p.kind>=7?4500:9000);
 int occlusion=(l.mat>=0&&l.z>c.z+3)+(r.mat>=0&&r.z>c.z+3)+(t.mat>=0&&t.z>c.z+3)+(b.mat>=0&&b.z>c.z+3);
 shade-=occlusion*int(p.shadow)/75;
 if(p.style==6)shade-=1;
 if(p.style==1)shade=shade<2?1:3;
 if(p.kind>=7){
  c.mat=pfsurface::layer(p,c.mat,x,y,edge);
  if(p.quality>=2&&p.shadow){
   // One bounded contact-shadow probe, never unbounded ray marching.
   Surface obstruction=at(x+dx[p.light]*3/128,y+dy[p.light]*3/128);
   if(obstruction.mat>=0&&obstruction.region!=c.region&&obstruction.z>c.z+2)shade-=int(p.shadow)/50;
  }
  if(p.quality==3&&edge&&lit>35)shade++; // Selective lit rim, not uniform white edging.
 }
 int glint=0;int tex=texture(p,c.mat,x,y,glint);
 if(p.kind>=7){
  if(c.mat==Stone||c.mat==Brick||c.mat==Wood||c.mat==Metal||c.mat==Fabric)tex=pfsurface::relief(p,c.mat,x,y);
  // Specular marks require a surface facing the key. Avoid broad white patches.
  glint=lit>25?std::min(glint,1):0;
 }
 shade+=tex;
 if(p.quality>=2)shade+=glint*int(p.intensity)/90;
 if(p.quality>=2&&p.weather&&(c.mat==Stone||c.mat==Brick||c.mat==Wood||c.mat==Metal||c.mat==Rust||c.mat==Fabric||c.mat==Leather)){uint32_t h=rnd(p,x/3,y/3,519);if(h%100<p.weather/5&&(x+3*y)%11<3)shade--;if(edge&&p.weather>40)shade++;}
 if(c.mat==Lava||p.style==9&&c.mat==Crystal)shade=std::max(shade,3);
 if(p.dither&&p.quality>0&&(x+y)%2==0&&std::abs(lit)%3==1)shade++;
 shade=clamp(shade,0,4);if(p.quality==0)shade=shade<2?1:3;else if(p.quality==1)shade=shade<1?0:shade>3?4:2;
 return 2+c.mat*5+shade;
}
}}
