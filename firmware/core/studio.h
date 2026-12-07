#pragma once
#include "os.h"

namespace os {
// Bounded creative services share protocol utilities, never their mutable arenas.
uint32_t studioCRC(const void *data,size_t length,uint32_t previous=0);
bool studioNumbers(const char *text,uint32_t *values,unsigned count,char separator=',');
void *studioAllocate(size_t bytes);
void studioDigest(const void *header,size_t headerBytes,const void *part1,size_t bytes1,const void *part2,size_t bytes2,char *hex);
bool studioPrepare(App &app);
void studioWork(App &app);
void studioRelease(App &app);
unsigned studioCore(const App &app);
bool studioBusy(const App &app);
void studioTick();
void studioDisconnect(Frame &frame);
void studioAbort();
bool studioCommand(Print &out,Frame &frame,bool usb,unsigned id,const char *cmd,char *a,char *b);

// A single immutable RAM view, owned by a negotiated USB/TCP session.
uint8_t *viewCreate(Frame &frame,bool usb,size_t bytes,const char *kind);
void viewReply(Print &out,unsigned id,const char *metadata);
bool viewBusy(const char *kind=nullptr);

bool bioPrepare(App &app); void bioWork(App &app); void bioRelease();
unsigned bioCore();
bool bioCommand(Print &out,Frame &frame,bool usb,unsigned id,const char *cmd,char *a,char *b);
bool pixelPrepare(App &app); void pixelWork(App &app); void pixelRelease();
unsigned pixelCore();
bool pixelCommand(Print &out,Frame &frame,bool usb,unsigned id,const char *cmd,char *a,char *b);
}
