#pragma once
#include <Arduino.h>
#include <Preferences.h>
#include <LittleFS.h>
#include <WiFi.h>
#include <atomic>

namespace os {
constexpr unsigned Protocol=1, FrameMax=192;
enum Resource : uint16_t { Compute=1, Wifi=2, Bluetooth=4, Filesystem=8, Usb=16, Network=32, Vault=64, Bio=128, Pixel=256, Neural=512, ImageAI=1024, Remote=2048 };
struct Frame { char text[FrameMax+1]{}; size_t used=0; bool overflow=false, hello=false, authenticated=false; uint8_t failures=0; uint32_t last=0,session=0; };
struct Settings { uint32_t floor=65536, block=32768, boots=0; bool safe=false; char label[33]="ESP32"; char key[33]{}; };
struct Log { uint32_t time; char message[72]; };
struct Manifest { const char *id; const char *name; uint32_t bytes; uint16_t resources; bool available; };
struct App { Manifest manifest; const char *state="stopped"; const char *error="OK"; void *arena=nullptr; TaskHandle_t task=nullptr; SemaphoreHandle_t done=nullptr; std::atomic<bool> stop{false}, fault{false}; std::atomic<uint32_t> ticks{0}, highwater{0}, observedCore{0xffffffffu}; uint32_t before=0, after=0, ownedBytes=0; };
extern Settings settings;
extern bool safeMode, fsReady, watchdogReady;
extern App apps[];
extern const unsigned appCount;
extern uint16_t owners;
void boot(); void tick(); void log(const char *message); void logs(Print &out);
bool configure(const char *key,const char *value);
bool admit(uint32_t bytes,uint16_t resources);
const char *start(App &app); const char *stop(App &app); void appsTick();
void listApps(Print &out); void telemetry(Print &out); bool fsCheck();
void consume(Stream &channel,Frame &frame,bool usb);
void dispatch(Print &out, Frame &frame, bool usb, unsigned id, char *command, char *a, char *b);
void reply(Print &out,unsigned id,const char *code,const char *json="{}");
void networkTick(); bool wifiStart(); void wifiStop();
}
