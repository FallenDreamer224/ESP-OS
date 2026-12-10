#pragma once
#include <stdint.h>
#include <algorithm>

namespace os {
// Stored inside the existing Remote arena. All clocks below are device clocks;
// browser[] contains explicitly labelled browser-reported durations/counters.
struct RemoteDiagnostics {
  struct Sample {uint32_t seq=0,rx=0,id=0,queue=0,delivered=0,acked=0,handler=0,tx=0;uint8_t route=0,flags=0;};
  Sample samples[8];
  uint32_t count=0,queueHigh=0,maxQueue=0,maxAck=0,maxHandler=0,maxReceive=0,maxSend=0,maxTickGap=0,lastTick=0,lastController=0,maxControllerGap=0;
  uint32_t browser[15]{};
  Sample *find(uint32_t seq){if(!seq)return nullptr;for(auto &s:samples)if(s.seq==seq)return &s;return nullptr;}
  void receive(uint32_t seq,uint8_t route,uint32_t now){auto &s=samples[count%8];s=Sample{};s.seq=seq;s.route=route;s.rx=now;count++;if(lastController)maxControllerGap=std::max(maxControllerGap,uint32_t(now-lastController));lastController=now;}
  void admit(uint32_t seq,uint32_t id,unsigned queued){if(auto *s=find(seq)){s->id=id;s->flags|=1;}queueHigh=std::max(queueHigh,uint32_t(queued));}
  void deliver(uint32_t id,uint32_t now){for(auto &s:samples)if(s.id==id){s.delivered=now;s.queue=now-s.rx;s.flags|=2;maxQueue=std::max(maxQueue,s.queue);}}
  void acknowledge(uint32_t id,uint32_t now){for(auto &s:samples)if(s.id==id){s.acked=now;s.flags|=4;if(s.flags&2)maxAck=std::max(maxAck,uint32_t(now-s.delivered));}}
  void reply(uint32_t seq,uint32_t us,uint32_t now){if(auto *s=find(seq)){s->handler=us;s->tx=now;s->flags|=8;maxHandler=std::max(maxHandler,us);}}
  void sent(uint32_t now){for(auto &s:samples)if((s.flags&24)==8){s.tx=now-s.tx;s.flags|=16;maxSend=std::max(maxSend,s.tx);}}
  void tick(uint32_t now){if(lastTick)maxTickGap=std::max(maxTickGap,uint32_t(now-lastTick));lastTick=now;}
  void print(Print &out,uint32_t session,uint32_t now){
    out.printf("{\"schema\":1,\"clock_ms\":%u,\"session\":%u,\"count\":%u,\"overwritten\":%u,\"queue_high\":%u,\"queue_max_ms\":%u,\"ack_max_ms\":%u,\"handler_max_us\":%u,\"receive_max_ms\":%u,\"send_max_ms\":%u,\"tick_gap_max_ms\":%u,\"controller_gap_max_ms\":%u,\"browser_reported\":[",now,session,count,count>8?count-8:0,queueHigh,maxQueue,maxAck,maxHandler,maxReceive,maxSend,maxTickGap,maxControllerGap);
    for(unsigned i=0;i<15;i++){if(i)out.print(',');out.printf("%u",browser[i]);}out.print("],\"samples\":[");
    unsigned n=std::min(count,uint32_t(8));for(unsigned i=0;i<n;i++){auto &s=samples[(count-n+i)%8];if(i)out.print(',');out.printf("[%u,%u,%u,%u,%u,%u,%u,%u,%u,%u]",s.seq,s.route,s.rx,s.id,s.queue,s.delivered,s.acked,s.handler,s.tx,unsigned(s.flags));}out.print("]}");
  }
};
}
