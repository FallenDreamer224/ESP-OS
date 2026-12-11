#include "pixel_geometry.h"
#include <algorithm>
#include <climits>
#include <cstdlib>

namespace os { namespace pfstudio {
namespace {
enum Material { Stone,Brick,Wood,Metal,Rust,Gold,Leather,Fabric,Glass,Crystal,
                Skin,Fur,Scales,Grass,Leaves,Soil,Sand,Snow,Ice,Water,Lava };
struct Point { int x,y,z; };
struct Screen { int x,y,depth; };

uint32_t mix(uint32_t n) {
    n^=n>>16; n*=0x7feb352du; n^=n>>15; n*=0x846ca68bu;
    return n^(n>>16);
}

// Convex silhouettes use eight reproducible ring vertices rather than a
// per-pixel trigonometric function. All primitives and loops are bounded.
constexpr int ringX[8]={128,90,0,-90,-128,-90,0,90};
constexpr int ringY[8]={0,90,128,90,0,-90,-128,-90};

struct Raster {
    int x,y,rotation;
    bool top,figureView=false;
    int depth=INT_MIN;
    Hit hit;

    Point rotate(Point p) const {
        switch(rotation) {
        case 1:return {-p.y,p.x,p.z};
        case 2:return {-p.x,-p.y,p.z};
        case 3:return {p.y,-p.x,p.z};
        default:return p;
        }
    }
    Screen project(Point p) const {
        p=rotate(p);
        if(top)return {512+p.x*9,512+p.y*9,p.z*8};
        // A shallower three-quarter character camera separates both legs and
        // keeps the face readable. It rotates the actual model, not a sprite.
        if(figureView)return {512+p.x*9-p.y*3,824+p.x+p.y*2-p.z*8,
                              p.x*8+p.y*24+p.z*7};
        // Q3 dimetric projection. Camera ray (4,4,3) leaves both screen
        // coordinates unchanged; its dot product provides actual visibility.
        return {512+(p.x-p.y)*6,824+(p.x+p.y)*3-p.z*8,
                p.x*4+p.y*4+p.z*3};
    }
    bool bounds(int x0,int y0,int z0,int x1,int y1,int z1) const {
        Screen c=project({(x0+x1)/2,(y0+y1)/2,(z0+z1)/2});
        int width=x1-x0,height=y1-y0;
        if((top||figureView) && rotation%2)std::swap(width,height);
        // One-world-unit padding covers integer centers and projection
        // rounding. Coarse bounds are conservative at every allowed rotation.
        int rx=top?width*9/2+10:figureView?width*9/2+height*3/2+10:(width+height)*3+10;
        int ry=top?height*9/2+10:figureView?width/2+height+(z1-z0)*4+10:(width+height)*3/2+(z1-z0)*4+10;
        return std::abs(x-c.x)<=rx && std::abs(y-c.y)<=ry;
    }
    void triangle(Screen a,Screen b,Screen c,int material,int nx,int ny,int region) {
        if(x<std::min(a.x,std::min(b.x,c.x)) || x>std::max(a.x,std::max(b.x,c.x)) ||
           y<std::min(a.y,std::min(b.y,c.y)) || y>std::max(a.y,std::max(b.y,c.y)))return;
        int area=(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);
        if(!area)return;
        int wa=(b.x-x)*(c.y-y)-(b.y-y)*(c.x-x);
        int wb=(c.x-x)*(a.y-y)-(c.y-y)*(a.x-x);
        int wc=area-wa-wb;
        if(area<0){area=-area;wa=-wa;wb=-wb;wc=-wc;}
        if(wa<0 || wb<0 || wc<0)return;
        // The products are deliberately widened: accepted face bounds alone
        // do not justify signed 32-bit interpolation at maximum model extents.
        int candidate=int((int64_t(wa)*a.depth+int64_t(wb)*b.depth+
                           int64_t(wc)*c.depth)/area);
        if(candidate<depth)return;
        depth=candidate;
        hit={material,std::max(0,std::min(63,32+candidate/(figureView?32:16))),nx,ny,region};
    }
    void face(Point a,Point b,Point c,Point d,Point normal,int material,int region) {
        normal=rotate(normal);
        if(top) {
            if(normal.z<=0)return;
        } else if(figureView ? normal.x*8+normal.y*24+normal.z*7<=0 :
                              normal.x*4+normal.y*4+normal.z*3<=0)return;
        int nx=top?normal.x*90:figureView?normal.x*90-normal.y*30:(normal.x-normal.y)*90;
        int ny=top?normal.y*90:figureView?normal.x*10+normal.y*20-normal.z*90:(normal.x+normal.y)*28-normal.z*90;
        Screen A=project(a), B=project(b), C=project(c), D=project(d);
        triangle(A,B,C,material,nx,ny,region);
        triangle(A,C,D,material,nx,ny,region);
    }
    void box(int x0,int y0,int z0,int x1,int y1,int z1,int m,int id) {
        if(!bounds(x0,y0,z0,x1,y1,z1))return;
        // Opposite faces are tested/cullable, enabling real quarter turns.
        face({x1,y0,z0},{x1,y1,z0},{x1,y1,z1},{x1,y0,z1},{1,0,0},m,id);
        face({x0,y1,z0},{x0,y0,z0},{x0,y0,z1},{x0,y1,z1},{-1,0,0},m,id);
        face({x1,y1,z0},{x0,y1,z0},{x0,y1,z1},{x1,y1,z1},{0,1,0},m,id);
        face({x0,y0,z0},{x1,y0,z0},{x1,y0,z1},{x0,y0,z1},{0,-1,0},m,id);
        face({x0,y0,z1},{x1,y0,z1},{x1,y1,z1},{x0,y1,z1},{0,0,1},m,id);
    }
    void roof(int w,int d,int eave,int ridge,int m,int id) {
        if(!bounds(-w,-d,eave,w,d,ridge))return;
        face({-w,-d,eave},{0,-d,ridge},{0,d,ridge},{-w,d,eave},{-1,0,1},m,id);
        face({0,-d,ridge},{w,-d,eave},{w,d,eave},{0,d,ridge},{1,0,1},m,id);
        // Degenerate fourth vertex makes a triangle without extra storage.
        face({-w,d,eave},{w,d,eave},{0,d,ridge},{0,d,ridge},{0,1,0},Wood,id+1);
        face({w,-d,eave},{-w,-d,eave},{0,-d,ridge},{0,-d,ridge},{0,-1,0},Wood,id+1);
    }
    void cylinder(int cx,int cy,int bottom,int topZ,int rx,int ry,int m,int id,bool lid=true) {
        if(!bounds(cx-rx,cy-ry,bottom,cx+rx,cy+ry,topZ))return;
        for(int i=0;i<8;i++) {
            int j=(i+1)&7;
            Point a={cx+rx*ringX[i]/128,cy+ry*ringY[i]/128,bottom};
            Point b={cx+rx*ringX[j]/128,cy+ry*ringY[j]/128,bottom};
            Point c={b.x,b.y,topZ}, d={a.x,a.y,topZ};
            Point normal={ringX[i]+ringX[j],ringY[i]+ringY[j],0};
            Point nr=rotate(normal);
            if(!top && (figureView?nr.x+nr.y*3>0:nr.x+nr.y>0)) {
                int nx=figureView?(nr.x*90-nr.y*30)/236:(nr.x-nr.y)*90/236;
                int ny=figureView?(nr.x*10+nr.y*20)/236:(nr.x+nr.y)*28/236;
                triangle(project(a),project(b),project(c),m,nx,ny,id);
                triangle(project(a),project(c),project(d),m,nx,ny,id);
            }
            if(lid)triangle(project({cx,cy,topZ}),project(d),project(c),m,0,-90,id+1);
        }
    }
    void ellipsoid(int cx,int cy,int cz,int rx,int ry,int rz,int m,int id,bool dome=false) {
        if(!bounds(cx-rx,cy-ry,cz-(dome?0:rz),cx+rx,cy+ry,cz+rz))return;
        // Three latitude belts, sixteen visible triangles at most per belt.
        // Ring heights/radii form an intentional low-poly surface.
        constexpr int radius[5]={0,90,128,90,0};
        constexpr int height[5]={128,90,0,-90,-128};
        int rings=dome?2:4;
        for(int k=0;k<rings;k++)for(int i=0;i<8;i++) {
            int j=(i+1)&7;
            auto point=[&](int r,int s) -> Point {
                return {cx+rx*ringX[s]*radius[r]/16384,
                        cy+ry*ringY[s]*radius[r]/16384,
                        cz+rz*height[r]/128};
            };
            Point a=point(k,i),b=point(k,j),c=point(k+1,j),d=point(k+1,i);
            Point nr=rotate({ringX[i]+ringX[j],ringY[i]+ringY[j],height[k]+height[k+1]});
            if(top ? nr.z<=0 : figureView ? nr.x*8+nr.y*24+nr.z*7<=0 : nr.x*4+nr.y*4+nr.z*3<=0)continue;
            int nx=top?nr.x*70/236:figureView?(nr.x*90-nr.y*30)/236:(nr.x-nr.y)*70/236;
            int ny=top?nr.y*70/236:figureView?(nr.x*10+nr.y*20-nr.z*80)/236:(nr.x+nr.y)*22/236-nr.z*70/236;
            triangle(project(a),project(b),project(c),m,nx,ny,id);
            triangle(project(a),project(c),project(d),m,nx,ny,id);
        }
    }
    void frontPanel(int x0,int x1,int y,int z0,int z1,int m,int id) {
        face({x0,y,z0},{x1,y,z0},{x1,y,z1},{x0,y,z1},{0,y<0?-1:1,0},m,id);
    }
};

// Recipe rules expand into bounded connected parts. Every optional decoration
// is anchored to a parent wall, roof, limb or table; it cannot float randomly.
void cottage(Raster &r,const advanced::Config &p,int detail) {
    int w=28+int(mix(p.structure)%5),d=21+int(mix(p.structure+1)%4);
    int eave=44+int(mix(p.structure+2)%5),ridge=eave+20;
    r.box(-w-3,-d-3,0,w+3,d+3,5,Stone,100);
    r.box(-w,-d,5,w,d,eave,p.material,101);
    r.box(-w-1,-d-1,7,w+1,d+1,10,Wood,102);
    r.box(-w-1,-d-1,eave-5,w+1,d+1,eave,Wood,103);
    for(int x:{-w,w-3})for(int y:{-d,d-3})r.box(x,y,5,x+3,y+3,eave+1,Wood,104);
    r.roof(w+5,d+4,eave+2,ridge,Brick,110);
    r.box(-2,-d-5,ridge-2,2,d+5,ridge+1,Wood,112);
    // Door and frame belong to the positive-Y wall; the back has a window.
    r.box(-8,d,5,8,d+2,28,Wood,120);
    r.box(-10,d+1,5,-8,d+3,30,Wood,121);
    r.box(8,d+1,5,10,d+3,30,Wood,121);
    r.box(-10,d+1,28,10,d+3,31,Wood,121);
    r.box(4,d+3,15,6,d+4,17,Gold,122);
    r.box(-12,d+1,0,12,d+10,3,Stone,123);
    for(int x:{-w+7,w-15}) {
        r.box(x-2,d,25,x+10,d+2,39,Wood,130);
        r.box(x,d+2,27,x+8,d+3,37,Glass,131);
        if(detail>35)r.box(x+3,d+3,27,x+5,d+4,37,Wood,132);
    }
    r.box(-10,-d-2,25,10,-d,39,Wood,133);
    r.box(-8,-d-3,27,8,-d-2,37,Glass,134);
    // Side windows are true side-facing boxes, not screen-space decals.
    r.box(w,-8,23,w+2,8,38,Wood,135);
    r.box(w+2,-6,25,w+3,6,36,Glass,136);
    r.box(-w-2,-8,23,-w,8,38,Wood,137);
    r.box(-w-3,-6,25,-w-2,6,36,Glass,138);
    if(detail>45) {
        r.box(-w-3,-d+5,eave-2,-w+5,-d+13,ridge+9,Brick,140);
        r.box(-w-4,-d+4,ridge+7,-w+6,-d+14,ridge+10,Stone,141);
        // Connected diagonal timber braces on both gable-facing walls.
        for(int sign:{-1,1}) {
            int y=sign*(d+2);
            r.face({-w+4,y,11},{-w+7,y,11},{-11,y,eave-6},{-14,y,eave-6},
                   {0,sign,0},Wood,145);
        }
    }
    if(p.quality==3 && detail>=60) {
        r.box(-w+4,d+2,15,-w+18,d+7,19,Wood,150);
        r.ellipsoid(-w+11,d+5,22,8,3,5,Leaves,151);
        // Ultra adds an attached entry canopy large enough to read at32px,
        // rather than relying on a subpixel decorative mark.
        r.face({-14,d+1,36},{14,d+1,36},{14,d+16,31},{-14,d+16,31},
               {0,1,1},Brick,153);
        r.box(-15,d+14,30,15,d+17,33,Wood,154);
        r.box(-15,d+14,3,-12,d+17,31,Wood,155);
        r.box(12,d+14,3,15,d+17,31,Wood,155);
    }
}

void habitat(Raster &r,const advanced::Config &p,int detail) {
    int w=26+int(mix(p.structure)%4),d=20;
    r.box(-w-5,-d-4,0,w+5,d+5,4,Metal,200);
    r.cylinder(0,0,4,29,w,d,p.material,201);
    r.ellipsoid(0,0,29,w,d,23,Snow,210,true);
    r.cylinder(0,0,27,31,w+1,d+1,Metal,211,false);
    r.box(-9,d-2,4,9,d+9,28,Metal,220);
    r.box(-10,d+9,4,10,d+13,31,Snow,221);
    r.box(-7,d+13,6,7,d+14,28,Stone,222);
    r.box(-6,d+14,20,6,d+15,25,Glass,224);
    r.box(0,d+14,7,1,d+15,20,Metal,225);
    r.box(4,d+15,13,6,d+16,16,Gold,226);
    r.box(-9,d+14,29,9,d+15,31,Gold,227);
    r.box(-11,d+10,0,11,d+17,3,Metal,223);
    r.box(w-1,-12,13,w+17,12,16,Metal,230);
    r.box(w+1,-10,16,w+15,10,17,Glass,231);
    r.box(w+6,-3,4,w+9,3,13,Metal,232);
    if(detail>30) {
        for(int y:{-6,0,6})r.box(w,-y-1,17,w+16,-y,18,Metal,233);
        r.box(w+8,-11,17,w+9,11,18,Metal,234);
        r.box(-w-1,-8,12,-w,8,22,Glass,240);
        r.box(-6,-d-2,12,6,-d,22,Glass,241);
    }
    if(detail>55) {
        // A readable antenna is several native pixels wide at64px. A one-
        // world-unit cylinder vanished entirely into the silhouette outline.
        r.box(-16,-5,46,-12,-1,70,Metal,250);
        r.box(-22,-5,69,-6,-1,72,Gold,251);
        r.box(-13,-8,47,3,-1,49,Metal,252);
        r.box(-12,-7,49,2,-2,50,Glass,253);
        r.box(-4,d+10,17,4,d+11,19,Crystal,254);
    }
    if(p.quality==3 && detail>=60) {
        // A secondary scientific dish grows from the existing dome surface;
        // the stem starts inside it, so attachment survives seed variations.
        r.box(12,3,42,16,7,64,Metal,260);
        r.cylinder(14,5,64,67,11,8,Metal,261);
        r.cylinder(14,5,67,68,7,5,Glass,262);
        r.box(13,4,68,16,7,73,Gold,263);
    }
}

void greenhouse(Raster &r,const advanced::Config &p,int detail) {
    int w=31,d=21,eave=39,ridge=60;
    r.box(-w-3,-d-3,0,w+3,d+3,4,Stone,300);
    r.box(-w+2,-d+2,4,-4,d-2,9,Wood,301);
    r.box(4,-d+2,4,w-2,d-2,9,Wood,302);
    r.box(-w+4,-d+4,9,-6,d-4,10,Soil,303);
    r.box(6,-d+4,9,w-4,d-4,10,Soil,303);
    // A genuinely open front exposes plants. Opaque indexed glass is used on
    // the roof and far wall only; no unsupported glass alpha is implied.
    r.box(-w,-d,4,w,-d+1,eave,Glass,305);
    for(int x:{-w,w-2})for(int y:{-d,d-2})r.box(x,y,4,x+2,y+2,eave+2,Metal,310);
    r.roof(w+2,d+2,eave,ridge,Glass,320);
    if(detail>30)for(int y:{-8,8}) {
        r.face({-w-2,y-1,eave+1},{0,y-1,ridge+1},{0,y+1,ridge+1},{-w-2,y+1,eave+1},
               {-1,0,1},Metal,324);
        r.face({0,y-1,ridge+1},{w+2,y-1,eave+1},{w+2,y+1,eave+1},{0,y+1,ridge+1},
               {1,0,1},Metal,324);
    }
    r.box(-1,-d-3,ridge-1,1,d+3,ridge+1,Metal,321);
    r.box(-w-1,-d-2,eave-1,-w+1,d+2,eave+1,Metal,322);
    r.box(w-1,-d-2,eave-1,w+1,d+2,eave+1,Metal,322);
    for(int sign:{-1,1}) {
        int y=sign*(d+3);
        r.face({-w-2,y,eave},{-w+1,y,eave},{1,y,ridge},{-1,y,ridge},
               {0,sign,1},Metal,323);
        r.face({-1,y,ridge},{1,y,ridge},{w+2,y,eave},{w-1,y,eave},
               {0,sign,1},Metal,323);
    }
    int rows=detail>45?3:2;
    for(int side:{-1,1})for(int i=0;i<rows;i++) {
        int x=side*17,y=-12+i*13;
        int h=18+int(mix(p.structure+uint32_t(i+10+side))%7);
        r.box(x-1,y-1,10,x+1,y+1,h,Wood,330+i);
        r.ellipsoid(x,y,h,7,7,7,Leaves,340+i);
        if(p.quality==3 && detail>=60)r.ellipsoid(x+2,y-1,h+6,4,4,6,Leaves,350+i);
    }
    if(detail>55) {
        r.box(-w-1,-1,4,w+1,1,6,Metal,360);
        r.box(-3,d+2,4,3,d+4,22,Wood,361);
        r.box(-4,d+2,22,4,d+4,24,Gold,362);
    }
}

void crate(Raster &r,const advanced::Config &p,int detail) {
    int w=25+int(mix(p.structure)%4),d=22,h=48;
    r.box(-w,-d,0,w,d,h,p.material,400);
    for(int z:{2,h-7})r.box(-w-2,-d-2,z,w+2,d+2,z+5,Metal,401);
    for(int x:{-w,w-4})for(int y:{-d,d-4})r.box(x,y,0,x+4,y+4,h,Metal,402);
    r.box(-w-1,-3,h,w+1,3,h+2,Metal,403);
    if(detail>25) {
        for(int sign:{-1,1}) {
            int y=sign*(d+1);
            r.face({-w+4,y,9},{-w+7,y,9},{w-4,y,h-9},{w-7,y,h-9},
                   {0,sign,0},Metal,410);
            r.face({w-7,y,9},{w-4,y,9},{-w+7,y,h-9},{-w+4,y,h-9},
                   {0,sign,0},Metal,411);
        }
    }
    if(p.quality==3 && detail>=60) {
        r.box(-6,d+1,20,6,d+2,29,Metal,420);
        r.box(-3,d+2,22,3,d+3,26,Gold,421);
    }
}

void barrel(Raster &r,const advanced::Config &p,int detail) {
    int radius=25+int(mix(p.structure)%4);
    // Three joined eight-sided sections produce the barrel belly.
    r.cylinder(0,0,0,11,radius-4,radius-4,p.material,500);
    r.cylinder(0,0,11,41,radius,radius,p.material,501);
    r.cylinder(0,0,41,52,radius-4,radius-4,p.material,502);
    r.cylinder(0,0,8,12,radius+1,radius+1,Metal,510,false);
    r.cylinder(0,0,39,43,radius+1,radius+1,Metal,511,false);
    r.cylinder(0,0,50,53,radius-3,radius-3,Metal,512,false);
    if(detail>35)r.cylinder(5,3,52,54,4,4,Wood,520);
    if(p.quality==3 && detail>=60)r.cylinder(5,3,54,55,2,2,Gold,521);
}

void table(Raster &r,const advanced::Config &p,int detail) {
    int w=33+int(mix(p.structure)%4),d=21;
    for(int x:{-w+3,w-7})for(int y:{-d+3,d-7})r.box(x,y,0,x+4,y+4,40,p.material,600);
    r.box(-w,-d,38,w,d,43,p.material,601);
    r.box(-w+3,-d+3,29,w-3,-d+6,33,p.material,602);
    r.box(-w+3,d-6,29,w-3,d-3,33,p.material,602);
    if(detail>30) {
        r.box(-21,-10,43,-5,9,47,Fabric,610);
        r.box(-20,-9,44,-6,8,46,Snow,611);
        r.box(-22,-11,47,-4,10,48,Fabric,612);
        r.cylinder(17,3,43,46,5,5,Gold,620);
        r.cylinder(17,3,46,57,2,2,Snow,621);
        r.ellipsoid(17,3,60,2,2,4,Lava,622);
    }
    if(p.quality==3 && detail>=60) {
        // Resolved page groups and a connected quill/inkwell replace tiny ink
        // marks that aliased out at32px. Source book and table stay intact.
        r.box(-20,-9,48,-14,8,49,Snow,630);
        r.box(-12,-9,48,-6,8,49,Snow,630);
        r.box(-14,-10,48,-12,9,50,Gold,631);
        r.cylinder(6,12,43,51,5,4,Metal,632);
        r.box(5,11,48,7,13,60,Gold,633);
        r.ellipsoid(6,12,64,6,3,12,Snow,634);
    }
}

void console(Raster &r,const advanced::Config &p,int detail) {
    int w=26+int(mix(p.structure)%4),h=74+int(mix(p.structure+1)%5);
    r.box(-w,-19,0,w,19,5,Metal,700);
    r.box(-w+3,-16,5,w-3,16,34,p.material,701);
    r.box(-w,-18,34,w,18,39,Metal,702);
    r.box(-22,-13,39,22,13,40,Stone,703);
    r.box(-3,-13,39,3,-7,55,Metal,710);
    r.box(-24,-14,53,24,-9,h,Metal,711);
    r.box(-21,-9,56,21,-8,h-3,Glass,712);
    r.box(-17,-8,60,-2,-7,62,Crystal,713);
    r.box(-17,-8,64,6,-7,66,Crystal,713);
    if(detail>30) {
        int count=3+int(p.density)/34;
        for(int i=0;i<count;i++)r.box(-18+i*7,0,40,-14+i*7,5,42,i&1?Gold:Crystal,720+i);
        r.box(-19,9,40,13,11,41,Metal,730);
    }
    if(p.quality==3 && detail>=60) {
        r.box(17,8,40,21,12,44,Glass,731);
        r.box(-23,17,13,-13,18,25,Metal,732);
        r.box(-22,18,16,-14,19,18,Stone,733);
        r.box(-22,18,21,-14,19,23,Stone,733);
    }
}

void figure(Raster &r,const advanced::Config &p,int detail) {
    bool robot=p.subtype==1;
    int breadth=12+int(mix(p.structure)%3);
    int stance=10+int(mix(p.structure+1)%3);
    // Fixed hierarchical anchors: ground -> feet -> hips -> torso -> head.
    // All four views rotate the same geometry, including asymmetric equipment.
    for(int side:{-1,1}) {
        int x=side*stance;
        r.box(x-4,-5,0,x+4,10,6,Metal,800);
        r.box(x-3,-4,6,x+3,4,16,robot?Metal:Leather,801);
        r.box(x-4,-4,17,x+4,4,31,robot?Metal:Leather,802);
        r.box(x-4,3,14,x+4,6,21,Metal,803);
        if(robot)r.box(x-3,4,9,x+3,5,12,Crystal,804);
    }
    r.box(-14,-6,29,14,7,35,robot?Stone:Leather,810);
    r.box(-breadth,-7,35,breadth,7,57,Metal,811);
    r.box(-breadth+2,7,39,breadth-2,10,54,Metal,812);
    r.box(-4,10,43,4,11,51,robot?Crystal:Gold,813);
    r.box(-6,-4,56,6,4,60,Metal,820);
    if(robot) {
        r.box(-12,-8,61,12,8,78,Metal,822);
        r.box(-9,8,66,9,9,74,Stone,823);
        r.box(-7,9,69,-3,10,72,Crystal,824);
        r.box(3,9,69,7,10,72,Crystal,824);
        r.box(-4,9,63,4,10,65,Glass,825);
        r.box(-9,-3,78,-6,0,85,Gold,826);
        r.box(-10,-4,84,-5,1,87,Crystal,827);
        // A visible rear power unit replaces the human's cloth cloak.
        r.box(-9,-12,36,9,-7,54,Stone,828);
        r.box(-5,-13,40,5,-12,50,Crystal,829);
    } else {
        r.ellipsoid(0,0,68,11,9,11,Skin,821);
        r.ellipsoid(0,-1,73,12,10,9,Metal,826,true);
        r.box(-11,6,63,11,10,74,Metal,827);
        r.box(-8,10,69,8,11,72,Stone,828);
        r.box(-1,11,64,1,12,75,Gold,829);
        r.box(-12,-10,32,12,-7,55,Fabric,860);
    }
    for(int side:{-1,1}) {
        int x=side*(breadth+6);
        r.ellipsoid(x,0,52,7,7,7,Metal,830);
        r.box(x-3,-3,37,x+3,3,50,robot?Metal:Fabric,831);
        r.box(x-4,-4,30,x+4,4,39,Metal,832);
        r.box(x-3,-3,26,x+3,4,31,robot?Stone:Skin,833);
        if(robot) {
            // Connected two-prong grippers and wrist indicators; no human
            // sword, heraldic shield, leather boots or cloth on the robot.
            r.box(x-4,1,22,x-1,5,28,Metal,834);
            r.box(x+1,1,22,x+4,5,28,Metal,834);
            r.box(x-2,4,32,x+2,5,35,Crystal,835);
        }
    }
    if(!robot) {
        // A smaller lateral shield preserves the chest and leg silhouettes.
        int sx=-breadth-8;
        r.box(sx-6,4,29,sx+6,7,47,Metal,840);
        r.box(sx-4,7,31,sx+4,8,45,Fabric,841);
        r.box(sx-1,8,33,sx+1,9,44,Gold,842);
        r.box(sx-4,8,38,sx+4,9,40,Gold,843);
        // The upright sword is anchored to the right hand, clear of the feet.
        int wx=breadth+6;
        r.box(wx-1,3,38,wx+1,6,65,Metal,850);
        r.box(wx-5,2,35,wx+5,7,38,Gold,851);
        r.box(wx-2,2,28,wx+2,7,35,Leather,852);
        for(int sign:{-1,1}) {
            int y=sign>0?6:3;
            r.face({wx-1,y,65},{wx+1,y,65},{wx,y,70},{wx,y,70},
                   {0,sign,0},Metal,853);
        }
    }
    if(detail>45) {
        r.box(-3,8,30,3,10,34,Gold,861);
        r.box(-6,10,51,6,11,53,robot?Crystal:Gold,862);
    }
    if(p.quality==3 && detail>=60) {
        if(!robot) {
            r.ellipsoid(0,12,47,2,1,3,Crystal,863);
            // A crest intersects the helmet shell; it is not a loose particle.
            r.ellipsoid(0,-1,87,4,10,8,Fabric,864);
            r.box(-3,-7,79,3,5,82,Gold,865);
        } else {
            r.box(-7,-14,37,7,-12,55,Metal,866);
            r.box(-4,-15,40,4,-14,52,Crystal,867);
            // Exposed rear fins and front collar are coherent armor details.
            r.box(-breadth-3,-6,54,breadth+3,-3,58,Metal,868);
            r.box(-9,10,53,9,12,56,Crystal,869);
        }
    }
}
} // namespace

bool validRecipe(uint32_t kind,uint32_t subtype) {
    return (kind==7 && subtype<3) || (kind==8 && subtype<4) || (kind==9 && subtype<2);
}

Hit surface(const advanced::Config &p,int X,int Y) {
    if(!validRecipe(p.kind,p.subtype) || p.width<16 || p.width>4096 ||
       p.height<16 || p.height>4096 || X<0 || Y<0 || X>=int(p.width) ||
       Y>=int(p.height) || p.material>20 || p.semantic>100 || p.style>10 ||
       p.quality>3 || p.detail>100 || p.density>100)return {};
    Raster r;
    r.x=(X*1024+512)/int(p.width);
    r.y=(Y*1024+512)/int(p.height);
    r.rotation=std::min(3,int(p.semantic)/25);
    r.top=p.style==4 && p.kind!=9;
    r.figureView=p.kind==9;
    int detail=int(p.detail)*(int(p.quality)+1)/4;
    if(p.kind==7) {
        if(p.subtype==0)cottage(r,p,detail);
        else if(p.subtype==1)habitat(r,p,detail);
        else greenhouse(r,p,detail);
    } else if(p.kind==8) {
        if(p.subtype==0)crate(r,p,detail);
        else if(p.subtype==1)barrel(r,p,detail);
        else if(p.subtype==2)table(r,p,detail);
        else console(r,p,detail);
    } else figure(r,p,detail);
    return r.hit;
}
}}
