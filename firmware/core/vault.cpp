#include "vault.h"
#include <SHA2Builder.h>
#include <esp_task_wdt.h>
namespace os {
namespace {
constexpr uint32_t MaxFile=98304, Reserve=24576, Chunk=64;
constexpr char Stage[]="/.fv-stage.tmp";
bool active=false;
uint32_t quota=196608, used=0, entries=0, nextId=0;
struct Transfer {
  File file; bool upload=false,usb=false; uint32_t id=0,session=0,size=0,offset=0,last=0;
  char destination[80]{}, expected[65]{};
} transfer;
uint8_t buffer[256];
int hexDigit(char c){if(c>='0'&&c<='9')return c-'0';if(c>='a'&&c<='f')return c-'a'+10;if(c>='A'&&c<='F')return c-'A'+10;return -1;}
bool number(const char *s,uint32_t &n){if(!s||!*s)return false;uint64_t v=0;for(;*s;s++){if(!isdigit(*s))return false;v=v*10+(*s-'0');if(v>UINT32_MAX)return false;}n=v;return true;}
bool digestString(const char *s){if(strlen(s)!=64)return false;for(;*s;s++)if(hexDigit(*s)<0)return false;return true;}
bool decode(const char *encoded,char *path) {
  char decoded[65]{};unsigned n=0;
  for(unsigned i=0;encoded[i];i++) {
    int c=encoded[i];if(c=='%'){int a=hexDigit(encoded[i+1]);if(a<0||!encoded[i+1])return false;int b=hexDigit(encoded[i+2]);if(b<0||!encoded[i+2])return false;c=a*16+b;i+=2;}
    if(n>=63||!(isalnum(c)||c=='/'||c==' '||c=='_'||c=='-'||c=='.'))return false;
    decoded[n++]=c;
  }
  if(!n||decoded[0]!='/'||(n>1&&decoded[n-1]=='/'))return false;
  unsigned depth=0,len=0;const char *start=decoded+1;
  for(unsigned i=1;i<=n;i++)if(decoded[i]=='/'||!decoded[i]) {
    len=decoded+i-start;
    if((n>1&&!len)||len>32||(*start=='.')||++depth>4)return false;
    if((len==6&&!strncmp(start,"system",6))||(len==14&&!strncmp(start,"core-state.txt",14))||(len==14&&!strncmp(start,"diagnostic.txt",14)))return false;
    start=decoded+i+1;
  }
  snprintf(path,80,"/vault%s",n==1?"":decoded);return true;
}
bool scan(const char *path,unsigned depth=0) {
  if(depth>4)return false;
  auto dir=LittleFS.open(path);if(!dir||!dir.isDirectory())return false;
  for(auto f=dir.openNextFile();f;f=dir.openNextFile()) {
    if(++entries>64)return false;
    if(f.isDirectory()){char child[80];snprintf(child,80,"%s/%s",path,f.name());f.close();if(!scan(child,depth+1))return false;}
    else {used+=f.size();f.close();}
  }
  return true;
}
bool refresh(){used=0;entries=0;return scan("/vault");}
bool hash(File &file,char *text) {
  SHA256Builder context;context.begin();bool ok=true;file.seek(0);
  while(ok&&file.available()){auto n=file.read(buffer,sizeof(buffer));if(!n){ok=false;break;}context.add(buffer,n);if(watchdogReady)esp_task_wdt_reset();delay(1);}
  uint8_t digest[32];context.calculate();context.getBytes(digest);file.seek(0);
  if(ok)for(unsigned i=0;i<32;i++)snprintf(text+i*2,3,"%02x",digest[i]);return ok;
}
uint32_t crc(const uint8_t *bytes,unsigned length){uint32_t value=0xffffffff;for(unsigned i=0;i<length;i++){value^=bytes[i];for(unsigned j=0;j<8;j++)value=(value>>1)^(0xedb88320u&-(value&1));}return ~value;}
bool owner(Frame &f,bool usb){return transfer.id&&transfer.session==f.session&&transfer.usb==usb;}
void result(Print &out,unsigned id,const char *code){reply(out,id,code);}
bool transferKey(char *a,uint32_t &tid,uint32_t &offset,uint32_t &length,uint32_t &checksum) {
  unsigned colons=0;for(const char *p=a;*p;p++)if(*p==':')colons++;if(colons!=3)return false;
  char *save=nullptr;char *parts[4]{};unsigned n=0;
  for(char *p=strtok_r(a,":",&save);p&&n<4;p=strtok_r(nullptr,":",&save))parts[n++]=p;
  return n==4&&number(parts[0],tid)&&number(parts[1],offset)&&number(parts[2],length)&&number(parts[3],checksum);
}
bool validMove(const char *source,const char *target,unsigned depth=0) {
  if(depth>4)return false;
  char checked[80];if(!decode(target+6,checked))return false;
  auto dir=LittleFS.open(source);if(!dir||!dir.isDirectory())return true;
  for(auto file=dir.openNextFile();file;file=dir.openNextFile()) {
    char child[80],destination[80];int a=snprintf(child,80,"%s/%s",source,file.name()),b=snprintf(destination,80,"%s/%s",target,file.name());file.close();
    if(a>=80||b>=80||!validMove(child,destination,depth+1))return false;
  }
  return true;
}
}
const char *vaultOpenUser(const char *encodedPath,File &file) {
  if(!active)return "E_SERVICE";if(vaultBusy())return "E_BUSY";
  char path[80];if(!decode(encodedPath,path))return "E_PATH";
  file=LittleFS.open(path,"r");if(!file)return "E_NOT_FOUND";
  if(file.isDirectory())return "E_TYPE";if(file.size()>MaxFile)return "E_VALUE";return "OK";
}
const char *vaultWriteUser(const char *encodedPath,uint32_t bytes,bool (*writer)(File &,void *),void *context,const char *expectedSHA,bool replace) {
  if(!active)return "E_SERVICE";if(vaultBusy())return "E_BUSY";
  if(bytes>MaxFile||!digestString(expectedSHA))return "E_VALUE";
  char path[80];if(!decode(encodedPath,path))return "E_PATH";if(!strcmp(path,"/vault"))return "E_PROTECTED";
  auto old=LittleFS.open(path);if(old&&old.isDirectory())return "E_TYPE";
  bool exists=bool(old);uint32_t oldSize=old?old.size():0;old.close();
  if(exists&&!replace)return "E_EXISTS";
  if(used-oldSize+bytes>quota||LittleFS.totalBytes()-LittleFS.usedBytes()<bytes+Reserve||(!exists&&entries>=64))return "E_SPACE";
  char parent[80];snprintf(parent,80,"%s",path);*strrchr(parent,'/')=0;
  auto directory=LittleFS.open(parent);if(!directory||!directory.isDirectory())return "E_NOT_FOUND";directory.close();
  auto staged=LittleFS.open(Stage,"w");if(!staged)return "E_FS";
  bool ok=writer(staged,context);staged.flush();staged.close();
  auto verify=LittleFS.open(Stage,"r");char actual[65]{};
  ok=ok&&verify&&verify.size()==bytes&&hash(verify,actual)&&!strcmp(actual,expectedSHA);verify.close();
  if(!ok){LittleFS.remove(Stage);return "E_HASH";}
  if(!LittleFS.rename(Stage,path)){LittleFS.remove(Stage);return "E_FS";}
  refresh();log("application_save_committed");return "OK";
}
bool vaultActive(){return active;}
bool vaultBusy(){return transfer.id!=0;}
void vaultAbort(){bool upload=transfer.upload;transfer.file.close();transfer=Transfer{};if(upload)LittleFS.remove(Stage);}
void vaultDisconnect(Frame &f){if(transfer.id&&transfer.session==f.session)vaultAbort();}
void vaultBoot(){if(!fsReady)return;LittleFS.remove(Stage);Preferences p;if(p.begin("esp-os-vault",true)){quota=p.getUInt("quota",196608);p.end();}}
bool vaultStart(){if(!fsReady)return false;if(!LittleFS.exists("/vault")&&!LittleFS.mkdir("/vault"))return false;active=refresh();return active;}
void vaultStop(){vaultAbort();active=false;}
void vaultTick(){if(transfer.id&&millis()-transfer.last>15000){vaultAbort();log("transfer_expired");}}
void vaultTelemetry(Print &out){out.printf("{\"active\":%s,\"busy\":%s,\"transfer_id\":%u,\"offset\":%u,\"size\":%u,\"quota\":%u,\"user_bytes\":%u,\"entries\":%u,\"max_file\":%u,\"chunk_bytes\":64,\"buffer_bytes\":256}",active?"true":"false",vaultBusy()?"true":"false",transfer.id,transfer.offset,transfer.size,quota,used,entries,MaxFile);}
bool vaultCommand(Print &out,Frame &frame,bool usb,unsigned id,const char *cmd,char *a,char *b) {
  if(strncmp(cmd,"FV_",3))return false;
  auto done=[&](const char *code){result(out,id,code);return true;};
  if(!active)return done("E_SERVICE");
  if(!strcmp(cmd,"FV_STATUS")){if(*a||*b)return done("E_INPUT");out.printf("{\"v\":1,\"id\":%u,\"ok\":true,\"code\":\"OK\",\"data\":",id);vaultTelemetry(out);out.println('}');return true;}
  if(!strcmp(cmd,"FV_CANCEL")){uint32_t tid;if(!number(a,tid)||*b)return done("E_INPUT");if(!owner(frame,usb)||tid!=transfer.id)return done("E_TRANSFER");vaultAbort();return done("OK");}
  if(!strcmp(cmd,"FV_CHUNK")) {
    uint32_t tid,offset,length,checksum;if(!transferKey(a,tid,offset,length,checksum))return done("E_INPUT");
    if(!owner(frame,usb)||tid!=transfer.id||!transfer.upload)return done("E_TRANSFER");
    if(offset!=transfer.offset)return done("E_ORDER");
    if(!length||length>Chunk||length*2!=strlen(b)||length>transfer.size-transfer.offset)return done("E_LENGTH");
    for(unsigned i=0;i<length;i++){int x=hexDigit(b[2*i]),y=hexDigit(b[2*i+1]);if(x<0||y<0)return done("E_INPUT");buffer[i]=x*16+y;}
    if(crc(buffer,length)!=checksum)return done("E_CRC");
    if(transfer.file.write(buffer,length)!=length){vaultAbort();return done("E_FS");}
    transfer.offset+=length;transfer.last=millis();return done("OK");
  }
  if(!strcmp(cmd,"FV_READ")) {
    char *colon=strchr(a,':');uint32_t tid,offset,length;if(!colon)return done("E_INPUT");*colon=0;
    if(!number(a,tid)||!number(colon+1,offset)||!number(b,length))return done("E_INPUT");
    if(!owner(frame,usb)||tid!=transfer.id||transfer.upload)return done("E_TRANSFER");
    if(offset!=transfer.offset)return done("E_ORDER");if(!length||length>Chunk||length>transfer.size-offset)return done("E_LENGTH");
    if(transfer.file.read(buffer,length)!=length){vaultAbort();return done("E_FS");}
    char hex[129];for(unsigned i=0;i<length;i++)snprintf(hex+2*i,3,"%02x",buffer[i]);
    char data[240];snprintf(data,sizeof(data),"{\"id\":%u,\"offset\":%u,\"length\":%u,\"crc\":%u,\"hex\":\"%s\"}",tid,offset,length,crc(buffer,length),hex);
    transfer.offset+=length;transfer.last=millis();reply(out,id,"OK",data);return true;
  }
  if(!strcmp(cmd,"FV_END")) {
    uint32_t tid;if(!number(a,tid)||!digestString(b))return done("E_INPUT");
    if(!owner(frame,usb)||tid!=transfer.id)return done("E_TRANSFER");if(transfer.offset!=transfer.size)return done("E_LENGTH");
    if(transfer.upload) {
      transfer.file.flush();transfer.file.close();auto staged=LittleFS.open(Stage,"r");char digest[65]{};
      bool ok=staged&&staged.size()==transfer.size&&hash(staged,digest)&&!strcmp(digest,b)&&!strcmp(digest,transfer.expected);staged.close();
      if(!ok){vaultAbort();return done("E_HASH");}
      if(!LittleFS.rename(Stage,transfer.destination)){vaultAbort();return done("E_FS");}
      transfer=Transfer{};refresh();log("upload_committed");return done("OK");
    }
    if(strcmp(b,transfer.expected)){vaultAbort();return done("E_HASH");}vaultAbort();return done("OK");
  }
  if(vaultBusy())return done("E_BUSY");
  if(!strcmp(cmd,"FV_QUOTA")) {
    uint32_t value;if(!usb)return done("E_USB_ONLY");if(!number(a,value)||*b||value<4096||value>196608||value<used)return done("E_VALUE");
    if(value==quota)return done("OK");Preferences p;if(!p.begin("esp-os-vault",false))return done("E_NVS");bool ok=p.putUInt("quota",value)==4;p.end();if(ok)quota=value;return done(ok?"OK":"E_NVS");
  }
  char path[80];if(!decode(a,path))return done("E_PATH");
  if(!strcmp(cmd,"FV_LIST")) {
    uint32_t skip;if(!number(b,skip)||skip>64)return done("E_INPUT");auto directory=LittleFS.open(path);if(!directory||!directory.isDirectory())return done("E_NOT_FOUND");
    out.printf("{\"v\":1,\"id\":%u,\"ok\":true,\"code\":\"OK\",\"data\":{\"entries\":[",id);
    unsigned index=0,count=0;bool more=false;
    for(auto f=directory.openNextFile();f;f=directory.openNextFile()) {if(index++<skip){f.close();continue;}if(count==8){more=true;f.close();break;}if(count++)out.print(',');out.printf("{\"name\":\"%s\",\"directory\":%s,\"size\":%u,\"mtime\":null}",f.name(),f.isDirectory()?"true":"false",f.isDirectory()?0:f.size());f.close();}
    out.printf("],\"next\":%d}}\n",more?int(skip+count):-1);return true;
  }
  if(!strcmp(cmd,"FV_STAT")||!strcmp(cmd,"FV_GET")) {
    if(*b)return done("E_INPUT");auto file=LittleFS.open(path,"r");if(!file)return done("E_NOT_FOUND");
    bool dir=file.isDirectory();char digest[65]{};uint32_t size=dir?0:file.size();
    if(!dir&&!hash(file,digest))return done("E_FS");
    if(!strcmp(cmd,"FV_GET")){if(dir)return done("E_TYPE");transfer.id=++nextId;if(!transfer.id)transfer.id=++nextId;transfer.session=frame.session;transfer.usb=usb;transfer.file=file;transfer.size=size;transfer.last=millis();snprintf(transfer.expected,65,"%s",digest);}
    char data[180];snprintf(data,sizeof(data),"{\"id\":%u,\"size\":%u,\"directory\":%s,\"sha256\":\"%s\",\"mtime\":null}",transfer.id,size,dir?"true":"false",digest);reply(out,id,"OK",data);return true;
  }
  if(!strcmp(cmd,"FV_PUT")) {
    char *colon=strchr(b,':');uint32_t size;if(!colon)return done("E_INPUT");*colon=0;if(!number(b,size)||size>MaxFile||!digestString(colon+1))return done("E_VALUE");
    auto old=LittleFS.open(path);uint32_t oldSize=old&&!old.isDirectory()?old.size():0;if(old&&old.isDirectory())return done("E_TYPE");bool exists=bool(old);old.close();
    if(!strcmp(path,"/vault"))return done("E_PROTECTED");
    if(used-oldSize+size>quota||LittleFS.totalBytes()-LittleFS.usedBytes()<size+Reserve||(!exists&&entries>=64))return done("E_SPACE");
    char parent[80];snprintf(parent,80,"%s",path);*strrchr(parent,'/')=0;auto dir=LittleFS.open(parent);if(!dir||!dir.isDirectory())return done("E_NOT_FOUND");dir.close();
    transfer.file=LittleFS.open(Stage,"w");if(!transfer.file)return done("E_FS");transfer.upload=true;transfer.id=++nextId;if(!transfer.id)transfer.id=++nextId;transfer.session=frame.session;transfer.usb=usb;transfer.size=size;transfer.last=millis();snprintf(transfer.destination,80,"%s",path);snprintf(transfer.expected,65,"%s",colon+1);
    char data[96];snprintf(data,sizeof(data),"{\"id\":%u,\"chunk_bytes\":64,\"size\":%u}",transfer.id,size);reply(out,id,"OK",data);return true;
  }
  if(!strcmp(cmd,"FV_MKDIR")){if(*b)return done("E_INPUT");if(entries>=64||LittleFS.totalBytes()-LittleFS.usedBytes()<Reserve+8192)return done("E_SPACE");if(LittleFS.exists(path))return done("E_EXISTS");bool ok=LittleFS.mkdir(path);if(ok)refresh();return done(ok?"OK":"E_FS");}
  if(!strcmp(cmd,"FV_DELETE")){if(*b)return done("E_INPUT");if(!strcmp(path,"/vault"))return done("E_PROTECTED");auto f=LittleFS.open(path);if(!f)return done("E_NOT_FOUND");bool dir=f.isDirectory();f.close();bool ok=dir?LittleFS.rmdir(path):LittleFS.remove(path);if(ok)refresh();return done(ok?"OK":"E_NOT_EMPTY");}
  if(!strcmp(cmd,"FV_RENAME")){char target[80];if(!decode(b,target)||!validMove(path,target))return done("E_PATH");if(!strcmp(path,"/vault")||!strcmp(target,"/vault"))return done("E_PROTECTED");if(LittleFS.exists(target))return done("E_EXISTS");if(!LittleFS.exists(path))return done("E_NOT_FOUND");bool ok=LittleFS.rename(path,target);if(ok)refresh();return done(ok?"OK":"E_FS");}
  return done("E_COMMAND");
}
}
