# Architecture index

Production: see [Core architecture](CORE_ARCHITECTURE.md), [protocol](PROTOCOL.md) and [resource budget](RESOURCE_BUDGET.md). The original diagnostic architecture is retained below.

# Phase 0.1 architecture decisions

## Scope and dependencies

Use Arduino Core 4.0.0 and its ESP-IDF APIs for device diagnostics. Avoid adding a JSON library or a desktop framework to the diagnostic path. Firmware emits fixed-schema JSON and accepts a restricted ASCII command vocabulary. USB is the sole command transport. Future features remain out of scope.

The project retains its original folder structure and existing virtual environment. Build options live in `configs/diagnostic.json`, separate from the installer-created `configs/hardware.conf`. No library manager download, core upgrade, new Python installation, or global Arduino configuration change is needed.

## Memory and scheduling

Two short, yielding workers are pinned to cores 0 and 1. Their reported core IDs and deterministic checksums validate execution and matching computation. Their elapsed times include scheduler yields and are scheduling baselines, not maximum CPU arithmetic throughput. Semaphores bound waits. Persistent worker contexts prevent use-after-return on a timeout; further CPU tests then require restart.

Heap samples use the Core/ESP-IDF APIs: free heap, historical minimum, maximum allocatable block, internal 8-bit heap, and allocator integrity. Historical minimum never increases until reboot. Bluetooth memory is deliberately reserved at boot for both Classic and BLE using Core 4.0.0 allocation headers. Consequently the radio-off baseline does not represent a Bluetooth-free production build. Radio teardown does not call irreversible mode-memory release.

## Bluetooth and coexistence

One ESP32 BTDM controller and one Bluedroid host serve BLE and Classic GAP. BLE advertisement success requires the asynchronous controller completion event; a successful enqueue alone is insufficient. Advertising is non-connectable. Classic tests initialize the controller/host and call Classic GAP APIs, with no SPP or pairing service.

Wi-Fi uses AP+station mode without joining an external network and disables Wi-Fi credential persistence. Scans report counts/RSSI without storing neighboring SSIDs or credentials. The AP provides no application server. The runner rotates startup order across cycles, then tests CPU, file/NVS operations, USB responsiveness, and heap integrity with all radios initialized.

ESP32 shares one 2.4 GHz radio across Wi-Fi and Bluetooth. Concurrent stack initialization and local operations are a useful baseline, but do not establish peer throughput or RF reception. Reference: [Espressif RF coexistence](https://docs.espressif.com/projects/esp-idf/en/latest/esp32/api-guides/coexist.html).

## Storage and recovery

The 4 MB partition map reserves 20 KB NVS, 8 KB OTA metadata, two 1,900,544-byte application slots, 256 KB LittleFS, and 64 KB core dump space. The filesystem partition retains the `spiffs` label/subtype expected by the Arduino LittleFS default; its actual on-flash format is LittleFS. Two slots reserve future update capacity; this phase does not implement OTA rollback or a recovery application in slot 1.

Generate and install a blank LittleFS image explicitly for the initially erased device. Never call `LittleFS.begin(true)` or automatically format after a mount failure. Files are written via a temporary path and renamed, then checked by readback. NVS stores a boot count and small test tokens in a dedicated namespace. Tests verify both media after restart. NVS boot counting is useful for this phase but should be reconsidered for write endurance in production.

The immutable ROM serial bootloader is the recovery mechanism. Same-layout recovery uploads write only boot/application/partition sectors and preserve NVS/LittleFS. This does not guarantee recovery after damaged hardware or changed security settings; no security settings are touched. See [Arduino Preferences](https://docs.espressif.com/projects/arduino-esp32/en/latest/libraries/preferences.html).

## Evidence boundaries

Package checks and host tests are separate from physical checks. Raw JSONL includes all transmitted requests and received lines, including SDK logs. Test results contain explicit passed/failed/skipped/blocked states. Neighbor scan count zero is a valid completed scan, not evidence of received networks. A local AP API result/IP alone does not establish client connectivity. A finite soak cannot establish long-term reliability.
