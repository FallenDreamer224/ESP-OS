// Host-only fault injection against the actual remote_stream.cpp body.
// Socket, Arduino Print/time and crypto API plumbing are stubs; no RF, OS input,
// real handshake hash, or hardware success is claimed by this executable.
#include <algorithm>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cctype>
#include <cerrno>
#include <deque>
#include <memory>
#include <string>
#include <unordered_map>
#include <vector>
#include <stdexcept>
#define MSG_DONTWAIT 1
static uint32_t clockMs=0;
uint32_t millis(){return clockMs;}
uint32_t micros(){return clockMs*1000;}
void delay(uint32_t ms){clockMs+=ms;}
size_t strlcpy(char* dst,const char* src,size_t n){size_t k=strlen(src);if(n){size_t c=std::min(k,n-1);memcpy(dst,src,c);dst[c]=0;}return k;}
class Print {
public:
 virtual size_t write(uint8_t)=0;
 virtual size_t write(const uint8_t*p,size_t n){size_t done=0;while(done<n)done+=write(p[done]);return done;}
 size_t print(char c){return write(uint8_t(c));}
 size_t print(const char*s){return write(reinterpret_cast<const uint8_t*>(s),strlen(s));}
 size_t printf(const char* fmt,...){char b[4096];va_list ap;va_start(ap,fmt);int n=vsnprintf(b,sizeof(b),fmt,ap);va_end(ap);if(n<0||size_t(n)>=sizeof(b))throw std::runtime_error("stub Print overflow");return write(reinterpret_cast<uint8_t*>(b),size_t(n));}
};
struct Socket {int id;bool alive=true,blocked=false;size_t maximumWrite=8192;std::deque<uint8_t> input;std::vector<uint8_t> output;unsigned sends=0,stops=0;};
static std::unordered_map<int,std::shared_ptr<Socket>> sockets;static int nextFd=1;
class WiFiClient {
 std::shared_ptr<Socket> s;
public:
 WiFiClient()=default;explicit WiFiClient(std::shared_ptr<Socket> p):s(p){}
 int fd(){return s&&s->alive?s->id:-1;}
 explicit operator bool(){return s&&s->alive;}
 void stop(){if(s){s->alive=false;s->stops++;}s.reset();}
 void setNoDelay(bool){}
 int available(){return s&&s->alive?int(s->input.size()):0;}
 int read(){if(!available())return -1;int value=s->input.front();s->input.pop_front();return value;}
};
int send(int fd,const void* data,size_t n,int){auto s=sockets.at(fd);s->sends++;if(!s->alive){errno=EPIPE;return -1;}if(s->blocked){errno=EWOULDBLOCK;return -1;}size_t count=std::min(n,s->maximumWrite);auto p=static_cast<const uint8_t*>(data);s->output.insert(s->output.end(),p,p+count);return int(count);}
class SHA1Builder {public:void begin(){}void add(const char*){}void calculate(){}void getBytes(uint8_t*p){memset(p,0,20);}};
int mbedtls_base64_decode(uint8_t*out,size_t,size_t*n,const uint8_t*,size_t){*n=16;memset(out,0,16);return 0;}
int mbedtls_base64_encode(uint8_t*out,size_t,size_t*n,const uint8_t*,size_t){*n=28;memset(out,'A',28);return 0;}
namespace os {
 static char arena[2048];static bool granted=true;static unsigned ended=0;static std::vector<uint32_t> sequences;
 char* remoteHttpBody(){return arena;}
 bool remoteStreamAuthorized(const char*,uint32_t){return granted;}
 void remoteStreamEnded(const char*){granted=false;ended++;}
 void remoteStreamReason(char*out,size_t n){strlcpy(out,"local_revocation",n);}
 void remoteWeb(Print&out,const char*,const char*,char* body,uint32_t){sequences.push_back(uint32_t(strtoul(body,nullptr,10)));out.print("{\"ok\":true}");}
 void remoteTraceSent(){}
 void remoteTraceReply(uint32_t,uint32_t){}
 void remoteTraceReceive(uint32_t){}
}
#include "stream_under_test.inc"
namespace http_test {
 WiFiClient client;
 struct {unsigned sendFailed=0;} metrics;
 #include "http_output_under_test.inc"
}
static unsigned checks=0;
void require(bool value,const char* name){checks++;if(!value)throw std::runtime_error(name);}
std::shared_ptr<Socket> fresh(){os::remoteStreamStop();os::granted=true;os::ended=0;os::sequences.clear();clockMs=0;auto s=std::make_shared<Socket>();s->id=nextFd++;sockets[s->id]=s;WiFiClient client(s);require(os::remoteStreamStart(client,"abcdefghijklmnopqrstuv==","aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",1),"fixture transfer");os::remoteStreamTick();require(!os::remoteStreamPending(),"handshake drained");s->output.clear();return s;}
std::vector<uint8_t> frame(const std::string& text,uint8_t opcode=1){std::vector<uint8_t> v={uint8_t(0x80|opcode)};if(text.size()<126)v.push_back(uint8_t(0x80|text.size()));else{v.push_back(0xfe);v.push_back(uint8_t(text.size()>>8));v.push_back(uint8_t(text.size()));}uint8_t mask[]={1,2,3,4};v.insert(v.end(),mask,mask+4);for(size_t i=0;i<text.size();i++)v.push_back(uint8_t(text[i])^mask[i%4]);return v;}
void feed(std::shared_ptr<Socket> s,const std::vector<uint8_t>&bytes){s->input.insert(s->input.end(),bytes.begin(),bytes.end());os::remoteStreamTick();}
int main(){
 try{
  auto s=fresh();auto bytes=frame("1 /beat");for(auto b:bytes)feed(s,{b});require(os::sequences==std::vector<uint32_t>{1},"one-byte partial frames decoded once");os::remoteStreamTick();require(!os::remoteStreamPending(),"reply drains");
  s=fresh();auto one=frame("1 /beat"),two=frame("2 /status");one.insert(one.end(),two.begin(),two.end());feed(s,one);os::remoteStreamTick();require(os::sequences==std::vector<uint32_t>({1,2}),"coalesced TCP frames ordered");
  s=fresh();s->maximumWrite=1;feed(s,frame("1 /beat"));for(int i=0;i<100&&os::remoteStreamPending();i++){clockMs++;os::remoteStreamTick();}require(!os::remoteStreamPending()&&os::granted,"one-byte writes finish without duplication");
  s=fresh();feed(s,{0x81});clockMs=799;os::remoteStreamTick();require(os::granted,"partial before deadline");clockMs=801;os::remoteStreamTick();require(!os::granted,"partial receive deadline revokes");
  s=fresh();s->blocked=true;feed(s,frame("1 /beat"));clockMs=499;os::remoteStreamTick();require(os::granted,"stalled reader bounded wait");clockMs=501;os::remoteStreamTick();require(!os::granted&&!os::remoteStreamPending(),"stalled reader terminates at TX deadline");
  for(uint8_t first:{uint8_t(0x01),uint8_t(0xc1),uint8_t(0x82)}){s=fresh();auto v=frame("1 /beat");v[0]=first;feed(s,v);require(!os::granted&&os::sequences.empty(),"fragment/RSV/binary rejected before dispatch");}
  s=fresh();feed(s,{0x81,0x01,'x'});require(!os::granted,"unmasked rejected");
  s=fresh();feed(s,frame(std::string(161,'A')));require(!os::granted,"oversized rejected");
  s=fresh();feed(s,{0x81,0xfe,0,1});require(!os::granted,"nonminimal rejected");
  s=fresh();feed(s,frame(std::string(1,char(0xff))));require(!os::granted,"invalid application text rejected");
  s=fresh();feed(s,frame(std::string(1,char(3)),8));require(!os::granted,"one-byte close invalid");
  s=fresh();feed(s,frame("pulse",9));os::remoteStreamTick();require(os::granted&&s->output.size()==7&&s->output[0]==0x8a,"ping answered with pong");
  s=fresh();feed(s,frame("1 /arbitrary"));require(!os::granted&&os::sequences.empty(),"unapproved route rejected");
  s=fresh();feed(s,frame("0 /beat"));require(!os::granted,"zero sequence rejected");
  s=fresh();feed(s,frame("4294967296 /beat"));require(!os::granted,"sequence overflow rejected");
  s=fresh();clockMs=0xfffffff0;feed(s,{0x81});clockMs=0x00000320;os::remoteStreamTick();require(!os::granted,"partial timer wrap remains bounded");
  s=fresh();os::granted=false;os::remoteStreamTick();require(!os::remoteStreamConnected(),"revocation tears down peer");
  auto blocked=std::make_shared<Socket>();blocked->id=nextFd++;blocked->blocked=true;sockets[blocked->id]=blocked;http_test::client=WiFiClient(blocked);clockMs=0;http_test::Output output;output.print("bounded response");require(!output.finish(),"HTTP stalled reader reports failure");std::printf("HTTP backpressure blocked Core for %u simulated ms\n",clockMs);
  std::printf("PASS %u native C++ parser/socket-fault assertions (stubs; not physical RF or handshake crypto)\n",checks);return 0;
 }catch(const std::exception& ex){std::fprintf(stderr,"FAIL after %u checks: %s\n",checks,ex.what());return 1;}
}
