#pragma once
#include "os.h"
namespace os {
bool wirelessCommand(Print &,bool,unsigned,const char *,const char *,const char *);
void wirelessInfo(Print &); void wirelessLoad();
}
