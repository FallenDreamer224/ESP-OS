#pragma once
#include <stdint.h>
namespace os { namespace advanced {
// All coordinates refer to the whole asset; a crop never changes its identity.
struct Config {
 uint32_t width=64,height=64,x=0,y=0,bw=64,bh=64,kind=0,subtype=0,style=2,quality=2;
 uint32_t structure=1,materialSeed=1,decor=1,detail=75,texture=65,weather=20,outline=1;
 uint32_t shadow=70,light=7,intensity=75,ambient=40,material=0,density=65,symmetry=1,dither=0,transparent=1;
 uint32_t background=0x182234,edge=0x101727,accent=0x8665b8,semantic=50,lightColor=0xffe6bd;
};
bool valid(const Config &p);
void palette(const Config &p,uint8_t *rgb);
uint8_t pixel(const Config &p,int x,int y);
}}
