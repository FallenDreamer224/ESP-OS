#include "studio.h"
#include "neural.h"
#include "image_ai.h"
#include "remote_pc.h"
#include <esp_heap_caps.h>
#include <SHA2Builder.h>

namespace os {
namespace {
struct View {
  uint8_t *data=nullptr;
  uint32_t size=0,offset=0,id=0,session=0,last=0,crc=0;
  bool usb=false;
  const char *kind="";
} view;
uint32_t nextView=0;
}
uint32_t studioCRC(const void *data,size_t length,uint32_t previous) {
  uint32_t value=~previous;auto bytes=static_cast<const uint8_t *>(data);
  for(size_t i=0;i<length;i++) {
    value^=bytes[i];
    for(unsigned bit=0;bit<8;bit++)value=(value>>1)^(0xedb88320u&-(value&1));
  }
  return ~value;
}
bool studioNumbers(const char *s,uint32_t *values,unsigned count,char separator) {
  if(!s||!*s)return false;
  for(unsigned i=0;i<count;i++) {
    uint64_t n=0;unsigned digits=0;
    while(*s>='0'&&*s<='9'){n=n*10+(*s++-'0');if(n>UINT32_MAX)return false;digits++;}
    if(!digits)return false;values[i]=n;
    if(i+1<count){if(*s++!=separator)return false;}else if(*s)return false;
  }
  return true;
}
void studioDigest(const void *header,size_t headerBytes,const void *part1,size_t bytes1,const void *part2,size_t bytes2,char *hex) {
  SHA256Builder hash;hash.begin();hash.add(static_cast<const uint8_t *>(header),headerBytes);
  if(bytes1)hash.add(static_cast<const uint8_t *>(part1),bytes1);
  if(bytes2)hash.add(static_cast<const uint8_t *>(part2),bytes2);
  hash.calculate();uint8_t bytes[32];hash.getBytes(bytes);
  for(unsigned i=0;i<32;i++)snprintf(hex+i*2,3,"%02x",bytes[i]);
}
void *studioAllocate(size_t bytes) {
  if(!bytes||bytes>98304)return nullptr;
  // Preserve the original margins, plus measured transient TCP headroom when on.
  uint32_t allowance=6144+((owners&Wifi)?49152:0);
  if(ESP.getFreeHeap()<=bytes+settings.floor+allowance||ESP.getMaxAllocHeap()<bytes)return nullptr;
  auto memory=heap_caps_malloc(bytes,MALLOC_CAP_8BIT);
  if(memory&&(ESP.getFreeHeap()<settings.floor+allowance||ESP.getMaxAllocHeap()<settings.block)) {
    free(memory);memory=nullptr;
  }
  return memory;
}
bool viewBusy(const char *kind){return view.data&&(!kind||!strcmp(view.kind,kind));}
void studioAbort(){free(view.data);view=View{};}
void studioDisconnect(Frame &frame){remoteDisconnect(frame);imageDisconnect(frame);neuralDisconnect(frame);if(view.data&&view.session==frame.session)studioAbort();}
void studioTick(){if(view.data&&millis()-view.last>15000){studioAbort();log("view_expired");}}
uint8_t *viewCreate(Frame &frame,bool usb,size_t bytes,const char *kind) {
  if(view.data)return nullptr;
  auto data=static_cast<uint8_t *>(studioAllocate(bytes));if(!data)return nullptr;
  view.data=data;view.size=bytes;view.id=++nextView;if(!view.id)view.id=++nextView;
  view.session=frame.session;view.usb=usb;view.last=millis();view.kind=kind;
  return data;
}
void viewReply(Print &out,unsigned id,const char *metadata) {
  view.crc=studioCRC(view.data,view.size);
  out.printf("{\"v\":1,\"id\":%u,\"ok\":true,\"code\":\"OK\",\"data\":{\"id\":%u,\"size\":%u,\"crc\":%u,\"chunk\":1536,\"kind\":\"%s\",%s}}\n",id,view.id,view.size,view.crc,view.kind,metadata);
}
bool studioPrepare(App &app){if(app.manifest.resources&Remote)return remotePrepare(app);if(app.manifest.resources&ImageAI)return imagePrepare(app);return (app.manifest.resources&Neural)?neuralPrepare(app):(app.manifest.resources&Bio)?bioPrepare(app):pixelPrepare(app);}
void studioWork(App &app){if(app.manifest.resources&Remote){remoteWork(app);return;}if(app.manifest.resources&ImageAI){imageWork(app);return;}if(app.manifest.resources&Neural)neuralWork(app);else if(app.manifest.resources&Bio)bioWork(app);else pixelWork(app);}
void studioRelease(App &app){if(app.manifest.resources&Remote){remoteRelease();return;}if(app.manifest.resources&ImageAI){imageRelease();return;}if(app.manifest.resources&Neural)neuralRelease();else if(app.manifest.resources&Bio)bioRelease();else pixelRelease();}
unsigned studioCore(const App &app){if(app.manifest.resources&Remote)return 0;if(app.manifest.resources&ImageAI)return 0;return (app.manifest.resources&Neural)?neuralCore():(app.manifest.resources&Bio)?bioCore():pixelCore();}
bool studioBusy(const App &app){if(app.manifest.resources&Remote)return false;if(app.manifest.resources&ImageAI)return false;return viewBusy((app.manifest.resources&Neural)?"neural":(app.manifest.resources&Bio)?"bio":"pixel");}
bool studioCommand(Print &out,Frame &frame,bool usb,unsigned id,const char *cmd,char *a,char *b) {
  if(imageCommand(out,frame,usb,id,cmd,a,b)||neuralCommand(out,frame,usb,id,cmd,a,b)||bioCommand(out,frame,usb,id,cmd,a,b)||pixelCommand(out,frame,usb,id,cmd,a,b))return true;
  if(strncmp(cmd,"ASSET_",6))return false;
  auto done=[&](const char *code){reply(out,id,code);return true;};
  uint32_t fields[2]{};
  if(!strcmp(cmd,"ASSET_READ")) {
    uint32_t length;
    if(!studioNumbers(a,fields,2,':')||!studioNumbers(b,&length,1))return done("E_INPUT");
    if(!view.data||view.id!=fields[0]||view.session!=frame.session||view.usb!=usb)return done("E_TRANSFER");
    if(fields[1]!=view.offset)return done("E_ORDER");
    if(!length||length>1536||length>view.size-view.offset)return done("E_LENGTH");
    auto data=view.data+view.offset;uint32_t crc=studioCRC(data,length);
    out.printf("{\"v\":1,\"id\":%u,\"ok\":true,\"code\":\"OK\",\"data\":{\"id\":%u,\"offset\":%u,\"length\":%u,\"crc\":%u,\"b64\":\"",id,view.id,view.offset,length,crc);
    static const char alphabet[]="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    for(unsigned i=0;i<length;i+=3) {
      uint32_t n=uint32_t(data[i])<<16;if(i+1<length)n|=uint32_t(data[i+1])<<8;if(i+2<length)n|=data[i+2];
      char encoded[4]={alphabet[(n>>18)&63],alphabet[(n>>12)&63],i+1<length?alphabet[(n>>6)&63]:'=',i+2<length?alphabet[n&63]:'='};
      out.write(reinterpret_cast<uint8_t *>(encoded),4);
    }
    out.println("\"}}");view.offset+=length;view.last=millis();return true;
  }
  if(!strcmp(cmd,"ASSET_END")||!strcmp(cmd,"ASSET_CANCEL")) {
    if(!studioNumbers(a,fields,1))return done("E_INPUT");
    if(!view.data||view.id!=fields[0]||view.session!=frame.session||view.usb!=usb)return done("E_TRANSFER");
    if(!strcmp(cmd,"ASSET_END")) {
      if(!studioNumbers(b,fields+1,1))return done("E_INPUT");
      if(view.offset!=view.size)return done("E_LENGTH");
      if(fields[1]!=view.crc){studioAbort();return done("E_CRC");}
    }else if(*b)return done("E_INPUT");
    studioAbort();return done("OK");
  }
  return done("E_COMMAND");
}
}
