#include "diagnostics.h"
#include <LittleFS.h>
#include <Preferences.h>
#include <esp_partition.h>
static bool mounted = false;
static uint32_t boots = 0;
void storageBoot() {
  memory(0,"nvs_boot_before");
  Preferences p;
  if (p.begin("esp-os-diag",false)) {
    boots = p.getUInt("boots",0)+1;
    p.putUInt("boots",boots); p.end();
  }
  memory(0,"nvs_boot_after");
}
void partitions(unsigned id) {
  auto it = esp_partition_find(ESP_PARTITION_TYPE_ANY,ESP_PARTITION_SUBTYPE_ANY,nullptr);
  while (it) {
    const auto *p=esp_partition_get(it);
    Serial.printf("{\"id\":%u,\"event\":\"partition\",\"label\":\"%s\",\"type\":%u,\"subtype\":%u,\"offset\":%u,\"size\":%u,\"encrypted\":%s}\n",id,p->label,p->type,p->subtype,p->address,p->size,p->encrypted?"true":"false");
    it=esp_partition_next(it);
  }
}
static bool mount() { if (!mounted) mounted=LittleFS.begin(false); return mounted; }
void storageRead(unsigned id) {
  Preferences p;
  bool nvs=p.begin("esp-os-diag",true);
  String token=nvs?p.getString("token",""):"";
  if (nvs) p.end();
  bool firstMount=!mounted;
  if (firstMount) memory(id,"littlefs_mount_before");
  bool fs=mount();
  if (firstMount) memory(id,"littlefs_mount_after");
  auto f=fs?LittleFS.open("/diagnostic.txt","r"):File();
  String disk=f?f.readString():""; f.close();
  Serial.printf("{\"id\":%u,\"event\":\"persistence\",\"nvs_ok\":%s,\"fs_ok\":%s,\"boots\":%u,\"nvs_token\":\"%s\",\"fs_token\":\"%s\",\"fs_total\":%u,\"fs_used\":%u}\n",id,nvs?"true":"false",fs?"true":"false",boots,token.c_str(),disk.c_str(),fs?LittleFS.totalBytes():0,fs?LittleFS.usedBytes():0);
}
void storageTest(unsigned id, const char *token) {
  if (!*token || strlen(token)>48) { result(id,"storage",false,"invalid_token"); return; }
  for (const char *c=token;*c;c++) if (!isalnum(static_cast<unsigned char>(*c))) { result(id,"storage",false,"invalid_token"); return; }
  memory(id,"storage_before");
  bool ok=mount();
  if (ok) {
    auto f=LittleFS.open("/diagnostic.tmp","w");
    ok=f && f.print(token)==strlen(token); f.close();
    if (ok) ok=LittleFS.rename("/diagnostic.tmp","/diagnostic.txt");
    auto r=LittleFS.open("/diagnostic.txt","r");
    ok=ok && r && r.readString()==token; r.close();
  }
  Preferences p;
  memory(id,"nvs_open_before");
  bool nvs=p.begin("esp-os-diag",false);
  memory(id,"nvs_open_after");
  if (nvs) { nvs=p.putString("token",token)==strlen(token) && p.getString("token","")==token; p.end(); }
  result(id,"storage",ok && nvs,ok && nvs?"write_read_verified":"mount_or_write_failed_no_autoformat");
  storageRead(id); memory(id,"storage_after");
}
