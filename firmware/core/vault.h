#pragma once
#include "os.h"
namespace os {
bool vaultStart(); void vaultStop(); void vaultBoot(); void vaultTick();
bool vaultBusy(); bool vaultActive(); void vaultAbort(); void vaultDisconnect(Frame &frame);
bool vaultCommand(Print &out,Frame &frame,bool usb,unsigned id,const char *command,char *a,char *b);
void vaultTelemetry(Print &out);
}
