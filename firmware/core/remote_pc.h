#pragma once
#include "os.h"
namespace os {
bool remotePrepare(App &app);void remoteRelease();void remoteWork(App &app);
void remoteDisconnect(Frame &frame);void remoteTick();
bool remoteCommand(Print &out,Frame &frame,bool usb,unsigned id,const char *cmd,const char *a,const char *b);
char *remoteHttpBuffer();char *remoteHttpBody();void remoteHttpStatus(Print &out);
void remoteWeb(Print &out,const char *path,const char *authorization,char *body,uint32_t ip);
void remoteTraceReply(uint32_t sequence,uint32_t us);void remoteTraceSent();void remoteTraceReceive(uint32_t ms);
void remoteHttpTick();void remoteHttpStop();
}
