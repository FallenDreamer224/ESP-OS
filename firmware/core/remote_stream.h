#pragma once
#include "os.h"
namespace os {
bool remoteStreamStart(WiFiClient &client,const char *nonce,const char *token,uint32_t ip);
bool remoteStreamConnected();bool remoteStreamPending();
void remoteStreamTick();void remoteStreamStop();void remoteStreamStatus(Print &out);
bool remoteStreamAuthorized(const char *token,uint32_t ip);
void remoteStreamEnded(const char *token);
void remoteStreamReason(char *out,size_t capacity);
}
