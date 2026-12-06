#include "diagnostics.h"
#include <WiFi.h>
#include <esp_bt.h>
#include <esp_bt_main.h>
#include <esp_bt_device.h>
#include <esp_gap_ble_api.h>
#include <esp_gap_bt_api.h>
#include <esp32-hal-alloc-ble-mem.h>
#include <esp32-hal-alloc-bt-classic-mem.h>
#include <atomic>

static bool wifi=false, advertising=false;
static std::atomic<int> advData{-1}, advStart{-1}, advStop{-1};
static void gap(esp_gap_ble_cb_event_t e, esp_ble_gap_cb_param_t *p) {
  if (e==ESP_GAP_BLE_ADV_DATA_RAW_SET_COMPLETE_EVT) advData=p->adv_data_raw_cmpl.status;
  if (e==ESP_GAP_BLE_ADV_START_COMPLETE_EVT) advStart=p->adv_start_cmpl.status;
  if (e==ESP_GAP_BLE_ADV_STOP_COMPLETE_EVT) advStop=p->adv_stop_cmpl.status;
}
static bool waitFor(std::atomic<int> &state) {
  uint32_t start=millis();
  while (state.load()==-1 && millis()-start<5000) delay(10);
  return state.load()==0;
}
static bool bluetooth(unsigned id) {
  if (esp_bluedroid_get_status()==ESP_BLUEDROID_STATUS_ENABLED) return true;
  memory(id,"bt_controller_before");
  if (esp_bt_controller_get_status()==ESP_BT_CONTROLLER_STATUS_IDLE) {
    esp_bt_controller_config_t config=BT_CONTROLLER_INIT_CONFIG_DEFAULT();
    config.mode=ESP_BT_MODE_BTDM;
    if (esp_bt_controller_init(&config)!=ESP_OK) return false;
  }
  if (esp_bt_controller_get_status()==ESP_BT_CONTROLLER_STATUS_INITED && esp_bt_controller_enable(ESP_BT_MODE_BTDM)!=ESP_OK) return false;
  memory(id,"bt_controller_after");
  if (esp_bluedroid_get_status()==ESP_BLUEDROID_STATUS_UNINITIALIZED && esp_bluedroid_init()!=ESP_OK) return false;
  if (esp_bluedroid_get_status()==ESP_BLUEDROID_STATUS_INITIALIZED && esp_bluedroid_enable()!=ESP_OK) return false;
  memory(id,"bt_host_after");
  return true;
}
void radioTest(unsigned id, const char *command) {
  memory(id,"radio_before");
  if (!strcmp(command,"WIFI")) {
    WiFi.persistent(false);
    bool ok=WiFi.mode(WIFI_AP_STA);
    wifi=ok;
    memory(id,"wifi_init_after");
    bool ap=ok && WiFi.softAP("ESP-OS-Diagnostic","esp-os-01-local",1,false,1);
    delay(150);
    memory(id,"wifi_ap_after");
    int count=WiFi.scanNetworks(true,true);
    uint32_t start=millis();
    while (count==WIFI_SCAN_RUNNING && millis()-start<15000) { delay(50); count=WiFi.scanComplete(); }
    int strongest=-127;
    for (int i=0;i<count;i++) strongest=max(strongest,static_cast<int>(WiFi.RSSI(i)));
    Serial.printf("{\"id\":%u,\"event\":\"wifi\",\"ok\":%s,\"scan_count\":%d,\"strongest_rssi\":%d,\"ap_ok\":%s,\"ap_ip\":\"%s\",\"ap_clients\":%u}\n",id,ok && ap && count>=0?"true":"false",count,strongest,ap?"true":"false",WiFi.softAPIP().toString().c_str(),WiFi.softAPgetStationNum());
    WiFi.scanDelete();
    memory(id,"wifi_scan_after");
  } else if (!strcmp(command,"BLE")) {
    bool ok=bluetooth(id);
    if (ok && !advertising) {
      ok=esp_ble_gap_register_callback(gap)==ESP_OK;
      // Flags + complete local name. Non-connectable: no remote command channel.
      static uint8_t data[]={2,1,6,12,9,'E','S','P','-','O','S','-','D','i','a','g'};
      advData=-1; advStart=-1;
      ok=ok && esp_ble_gap_config_adv_data_raw(data,sizeof(data))==ESP_OK && waitFor(advData);
      esp_ble_adv_params_t params={};
      params.adv_int_min=0x100; params.adv_int_max=0x200;
      params.adv_type=ADV_TYPE_NONCONN_IND;
      params.own_addr_type=BLE_ADDR_TYPE_PUBLIC;
      params.channel_map=ADV_CHNL_ALL;
      params.adv_filter_policy=ADV_FILTER_ALLOW_SCAN_ANY_CON_ANY;
      ok=ok && esp_ble_gap_start_advertising(&params)==ESP_OK && waitFor(advStart);
      advertising=ok;
    }
    result(id,"ble",ok && advertising,ok?"controller_confirmed_advertising":"initialization_or_advertising_failed");
    memory(id,"ble_after");
  } else {
    bool ok=bluetooth(id);
    // Exercise the Classic GAP API in dual mode. No SPP/remote-control profile.
    ok=ok && esp_bt_gap_set_device_name("ESP-OS-Diag")==ESP_OK;
    ok=ok && esp_bt_gap_set_scan_mode(ESP_BT_NON_CONNECTABLE,ESP_BT_NON_DISCOVERABLE)==ESP_OK;
    result(id,"classic",ok,ok?"classic_gap_initialized_not_connectable":"classic_gap_initialization_failed");
    memory(id,"classic_after");
  }
}
void radioStop(unsigned id) {
  memory(id,"stop_before");
  bool ok=true;
  if (advertising) { advStop=-1; ok=esp_ble_gap_stop_advertising()==ESP_OK && waitFor(advStop); if(ok) advertising=false; }
  if (esp_bluedroid_get_status()==ESP_BLUEDROID_STATUS_ENABLED) ok=(esp_bluedroid_disable()==ESP_OK) && ok;
  if (esp_bluedroid_get_status()==ESP_BLUEDROID_STATUS_INITIALIZED) ok=(esp_bluedroid_deinit()==ESP_OK) && ok;
  if (esp_bt_controller_get_status()==ESP_BT_CONTROLLER_STATUS_ENABLED) ok=(esp_bt_controller_disable()==ESP_OK) && ok;
  if (esp_bt_controller_get_status()==ESP_BT_CONTROLLER_STATUS_INITED) ok=(esp_bt_controller_deinit()==ESP_OK) && ok;
  if (wifi) { ok=WiFi.softAPdisconnect(true) && ok; ok=WiFi.mode(WIFI_OFF) && ok; wifi=false; }
  delay(100);
  result(id,"stop",ok);
  memory(id,"stop_after");
}
