#include "diagnostics.h"
#include <esp_heap_caps.h>
#include <esp_system.h>
#include <esp_chip_info.h>
#include <esp_timer.h>

void result(unsigned id, const char *event, bool ok, const char *detail) {
  // All string arguments are firmware constants or restricted alphanumeric tokens.
  Serial.printf("{\"id\":%u,\"event\":\"%s\",\"ok\":%s,\"detail\":\"%s\"}\n", id, event, ok ? "true" : "false", detail);
}
void memory(unsigned id, const char *stage) {
  Serial.printf("{\"id\":%u,\"event\":\"memory\",\"stage\":\"%s\",\"heap\":%u,\"minimum\":%u,\"largest\":%u,\"internal\":%u,\"uptime_ms\":%lu,\"heap_integrity\":%s}\n", id, stage, ESP.getFreeHeap(), ESP.getMinFreeHeap(), ESP.getMaxAllocHeap(), heap_caps_get_free_size(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT), millis(), heap_caps_check_integrity_all(false)?"true":"false");
}
struct Worker { unsigned expected; unsigned actual; uint32_t checksum; int64_t elapsed; SemaphoreHandle_t done; };
static void worker(void *p) {
  auto *w = static_cast<Worker *>(p);
  w->actual = xPortGetCoreID();
  int64_t start = esp_timer_get_time();
  uint32_t value = 1;
  for (unsigned i=0;i<500000;i++) { value = value * 1664525u + 1013904223u; if (!(i % 10000)) vTaskDelay(1); }
  w->checksum = value; w->elapsed = esp_timer_get_time()-start;
  xSemaphoreGive(w->done);
  vTaskDelete(nullptr);
}
void cpuTest(unsigned id) {
  // Persistent contexts remain valid even if a worker times out.
  static Worker w[2] = {};
  static bool busy = false;
  if (busy) { result(id,"cpu",false,"previous_worker_timeout_restart_required"); return; }
  busy = true;
  for (unsigned i=0;i<2;i++) {
    w[i].expected = i;
    w[i].done = xSemaphoreCreateBinary();
    if (!w[i].done || xTaskCreatePinnedToCore(worker,"diag_cpu",2048,&w[i],1,nullptr,i)!=pdPASS) {
      result(id,"cpu",false,"task_allocation_failed"); return;
    }
  }
  bool ok = true;
  for (unsigned i=0;i<2;i++) {
    if (xSemaphoreTake(w[i].done,pdMS_TO_TICKS(5000))!=pdTRUE) { result(id,"cpu",false,"task_timeout_restart_required"); return; }
    ok &= w[i].actual==i && w[i].checksum==w[0].checksum;
    Serial.printf("{\"id\":%u,\"event\":\"core\",\"expected\":%u,\"actual\":%u,\"iterations\":500000,\"checksum\":%u,\"elapsed_us\":%lld}\n",id,i,w[i].actual,w[i].checksum,w[i].elapsed);
    vSemaphoreDelete(w[i].done);
  }
  busy=false;
  result(id,"cpu",ok);
}
void dispatch(unsigned id, const char *command, const char *arg) {
  if (!strcmp(command,"PING")) result(id,"ping",true,"ESP_OS_0.1.0");
  else if (!strcmp(command,"INFO")) {
    esp_chip_info_t chip; esp_chip_info(&chip);
    Serial.printf("{\"id\":%u,\"event\":\"info\",\"cpu_mhz\":%u,\"cores\":%u,\"revision\":%u,\"flash_bytes\":%u,\"heap_total\":%u,\"psram_bytes\":%u,\"reset_reason\":%u,\"sdk\":\"%s\"}\n",id,ESP.getCpuFreqMHz(),chip.cores,chip.revision,ESP.getFlashChipSize(),ESP.getHeapSize(),ESP.getPsramSize(),esp_reset_reason(),ESP.getSdkVersion());
    partitions(id); storageRead(id);
  } else if (!strcmp(command,"MEM")) memory(id,"sample");
  else if (!strcmp(command,"CPU")) { memory(id,"cpu_before"); cpuTest(id); delay(30); memory(id,"cpu_after"); }
  else if (!strcmp(command,"STORE")) storageTest(id,arg);
  else if (!strcmp(command,"READ")) storageRead(id);
  else if (!strcmp(command,"STOP")) radioStop(id);
  else if (!strcmp(command,"RESTART")) { result(id,"restart",true); Serial.flush(); delay(100); ESP.restart(); }
  else if (!strcmp(command,"WIFI") || !strcmp(command,"BLE") || !strcmp(command,"CLASSIC")) radioTest(id,command);
  else result(id,"protocol",false,"unknown_command");
}
