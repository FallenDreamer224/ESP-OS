#pragma once
#include "os.h"
namespace os {
bool neuralPrepare(App &app);void neuralRelease();void neuralWork(App &app);unsigned neuralCore();
bool neuralCommand(Print &out,Frame &frame,bool usb,unsigned id,const char *cmd,char *a,char *b);
void neuralDisconnect(Frame &frame);
}
