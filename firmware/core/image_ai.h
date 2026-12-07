#pragma once
#include "os.h"
namespace os {
bool imagePrepare(App &app);
void imageRelease();
void imageWork(App &app);
void imageDisconnect(Frame &frame);
bool imageCommand(Print &out,Frame &frame,bool usb,unsigned id,const char *cmd,char *a,char *b);
}
