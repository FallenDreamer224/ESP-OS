# ESP OS — Phase 0.1 hardware and environment report

Evidence generated: 2026-12-06T23:00:46.104274+00:00. Physical device connected through CH340 on automatically detected COM5.

## Outcome

Diagnostic firmware was compiled, installed, executed, and repeatedly tested on the physical ESP32. The final application was subsequently reinstalled through the ROM bootloader, compared against physical Flash, and checked for NVS/LittleFS persistence. The tables below preserve the distinction between USB diagnostics, host-side RF checks, and host-only unit tests. Coverage limits are explicit; no unexecuted test is treated as passed.

| Evidence group | Passed | Failed | Skipped | Blocked |
| --- | ---: | ---: | ---: | ---: |
| Environment | 82 | 0 | 0 | 0 |
| Physical USB suite | 260 | 0 | 3 | 0 |
| Host radio validation | 2 | 0 | 0 | 1 |
| ROM recovery | 3 | 0 | 0 | 0 |
| Host protocol unit tests | 6 | 0 | 0 | 0 |

Counts are executed assertions, including repeated cycles, rather than unique hardware capabilities. The USB suite deliberately skips external BLE reception, Classic peer data, and power removal; the separate host-radio result supplies any external BLE/AP evidence. A blocked or skipped external check remains a coverage limitation.

## Hardware and toolchain

- ESP32-D0WD-V3 revision 3.1 (runtime revision code 301), 2 cores at 240 MHz.
- Flash: 4,194,304 bytes; PSRAM: 0 bytes. Fresh esptool identification is retained in environment.json.
- Runtime heap pool: 248,820 bytes with this build; runtime SDK string: `v6.1.1-dirty`.
- Windows, Python 3.13.7, Arduino CLI 1.5.1, Arduino ESP32 Core 4.0.0, Git 2.56.0.windows.4. All locked package versions and relevant imports were checked in the existing virtual environment.
- Venv esptool is 5.7.0. Arduino Core upload uses its own bundled esptool 5.3.1. Both were exercised; no package/core upgrades were made.
- `configs/hardware.conf`, `requirements-lock.txt`, and the original environment log were preserved. Diagnostic build options are in a new separate configuration file.

## Build and installation

- Linked application: 1,708,964 bytes / 1,900,544-byte slot (89.92%).
- Flash application image: 1,709,120 bytes including image metadata/alignment.
- Static globals: 64,048 bytes / 327,680-byte linker data budget. The reported 263,632 bytes remaining at link time is not the runtime free heap.
- Final application SHA-256: `139ba9293d51f5b4795a291ff0093c5fb3623bc726df8298425d6acb1fff8bc8`.
- DIO Flash at 40 MHz; CPU at 240 MHz; 4 MB configured Flash; upload at 115200 baud; no whole-chip erase.
- An empty 256 KB LittleFS image was explicitly written only at 0x3b0000 on first installation. Routine reinstall preserved that partition and NVS.
- Initial build issues were corrected: Arduino CLI installed-version schema, Windows-supported upload speed, and the Core 4.0.0 Classic GAP API name. Compiler/native image output was moved to temporary directories after file-creation errors under Documents. Final compilation and physical verification succeeded.

## Memory baseline

439 retained memory samples, including startup NVS samples captured after deliberate restarts. Values below are the first occurrence of each stage in this run; radio order later rotates.

| Stage | Free heap bytes | Historical minimum bytes | Largest free block bytes |
| --- | ---: | ---: | ---: |
| littlefs_mount_before | 203,364 | 200,468 | 110,580 |
| littlefs_mount_after | 201,388 | 200,468 | 110,580 |
| sample | 201,112 | 195,640 | 110,580 |
| cpu_before | 201,112 | 195,640 | 110,580 |
| cpu_after | 201,112 | 195,640 | 110,580 |
| radio_before | 201,112 | 195,640 | 110,580 |
| wifi_init_after | 146,880 | 146,680 | 110,580 |
| wifi_ap_after | 142,536 | 142,088 | 110,580 |
| wifi_scan_after | 142,536 | 139,732 | 110,580 |
| bt_controller_before | 142,536 | 139,732 | 110,580 |
| bt_controller_after | 118,716 | 118,500 | 94,196 |
| bt_host_after | 53,668 | 52,016 | 30,708 |
| ble_after | 54,616 | 52,016 | 30,708 |
| classic_after | 53,892 | 52,016 | 30,708 |
| storage_before | 54,616 | 49,188 | 30,708 |
| nvs_open_before | 54,616 | 49,116 | 30,708 |
| nvs_open_after | 54,544 | 49,116 | 30,708 |
| storage_after | 54,616 | 49,080 | 30,708 |
| stop_before | 54,616 | 49,080 | 30,708 |
| stop_after | 181,540 | 49,080 | 81,908 |
| nvs_boot_after | 203,264 | 200,320 | 110,580 |

- Lowest sampled free heap: 52,976 bytes; lowest allocator historical minimum: 48,876 bytes; smallest sampled largest free block: 30,708 bytes.
- Post-stop heap across repeated teardown: `[181540, 181536, 181536, 181540, 181540, 181392, 181392, 181384, 181384, 181384, 181384, 181384, 181384]` bytes.
- Both Bluetooth mode reservations remain allocated at boot so either mode can run later. This is a radio-capable diagnostic baseline, not a Bluetooth-free minimal firmware baseline.
- Wi-Fi/BTDM/Bluedroid dominate runtime heap consumption. Shared Bluetooth controller/host allocations must not be charged independently to both BLE and Classic. Initialization order and transient scan allocations affect comparisons.
- The first radio-off operational sample had 201,112 bytes free; the last post-stop sample had 181,384. About 19,728 bytes remain allocated after initial subsystem use. Warmed-cycle stability was checked separately; teardown does not restore a pristine-boot heap.
- Historical minimum is cumulative since boot and may be below sampled free heap. Nominal 520 KB SRAM includes memory unavailable to the general application heap.

## CPU and communication performance

| Core | Worker runs | Iterations/run | Median elapsed microseconds | Matching checksum |
| --- | ---: | ---: | ---: | ---: |
| 0 | 13 | 500,000 | 100019 | 3544800801 |
| 1 | 13 | 500,000 | 100605 | 3544800801 |

PING request/response RTT: min 10.14 ms, median 11.84 ms, max 13.41 ms across 154 responses. These include Windows/PySerial scheduling and are not hard real-time bounds.
Workers run concurrently, check their actual pinned core ID, perform identical deterministic arithmetic, yield every 10,000 iterations, and signal bounded semaphore waits. Their timings include deliberate yields and are scheduler-inclusive diagnostics, not peak arithmetic throughput. Unknown requests, oversized frames, incomplete-frame timeout recovery, invalid storage tokens, and response-ID matching were checked. Host unit tests separately exercise silent-device timeout and fragmented/noisy serial input.

## Flash partitions

| Label | Type/subtype | Offset | Size bytes | Encrypted |
| --- | --- | --- | ---: | --- |
| nvs | 1/2 | 0x009000 | 20,480 | False |
| otadata | 1/0 | 0x00e000 | 8,192 | False |
| app0 | 0/16 | 0x010000 | 1,900,544 | False |
| app1 | 0/17 | 0x1e0000 | 1,900,544 | False |
| spiffs | 1/130 | 0x3b0000 | 262,144 | False |
| coredump | 1/3 | 0x3f0000 | 65,536 | False |

All ranges fit within 0x400000 without overlap. The `spiffs` label/subtype is intentionally used by the Core LittleFS default; the actual filesystem format is LittleFS. Two application slots reserve update space, but OTA update/rollback and an independent second-slot recovery image are not implemented.
LittleFS usable bytes reported after recovery: 262144; used bytes: 8192. NVS and filesystem test tokens survived three software restarts in the final suite and the subsequent ROM-bootloader reinstall/verification resets.

## Radios, coexistence, and stability

- 13 Wi-Fi scan/AP checks in the main run; scan counts ranged 6–9. Strongest received RSSI ranged -59–-57 dBm. Neighbor SSIDs are not collected by the firmware.
- WPA2 AP address: 192.168.4.1. BLE advertising requires asynchronous controller success, rather than just accepting a start request. Classic GAP initializes in BTDM mode without offering SPP or host control.
- The final main run requested 12 startup/teardown cycles with rotating Wi-Fi-first, BLE-first, and Classic-first orders, then a 300-second coexistence soak. Read exact completed assertions below; requested duration alone is not a pass.
- **passed** — post_stop_heap_stability: post-stop heap bytes: [181540, 181536, 181536, 181540, 181540, 181392, 181384, 181384, 181384, 181384, 181384, 181384]
- **passed** — cycles_no_unexpected_restart:
- **passed** — coexistence_soak_no_restart: 300.0 seconds
- **passed** — heap_integrity_all_samples:
- **passed** — heap_headroom: minimum observed free=52976, largest=30708
- Host radio **blocked** — external_ble_reception: {'detail': 'Exception calling "Start" with "0" argument(s): "The device is not ready for use. (Exception from HRESULT: 0x800710DF)"', 'status': 'blocked', 'name': 'external_ble_reception'}
- Host radio **passed** — ap_client_connectivity: {'connected': True, 'ping_exit': 0, 'esp32_clients': 1}
- Host radio **passed** — original_wifi_restored: HUAWEI-0213SS_5G

## Recovery and remaining coverage limits

- Same-layout ROM serial reinstall and physical application verification were exercised. Storage was read before and after; no automatic format or whole-chip erase was used. The final device remains running the diagnostic firmware with radio services stopped.
- Physical USB power removal was not performed; the software restart and RTS/ROM bootloader paths were exercised. Manual BOOT-button intervention was not needed.
- Classic peer pairing/data, BLE connection/GATT, sustained peer radio throughput, damaged-firmware recovery, and long-duration soak beyond this recorded run are not certified.
- The diagnostic exposes no unauthenticated computer-control, file-serving, or HTTP service. AP credentials are local test credentials only. BLE is non-connectable and Classic is non-discoverable/non-connectable.
- No eFuse, Flash encryption, or secure boot settings were modified.

## Deliverables and reproducibility

- `firmware/diagnostic/`: modular C++ diagnostic firmware and versioned partition CSV.
- `tools/`: automated hardware runner, environment checks, local build/install, host-radio validation, ROM recovery check, report generator.
- `scripts/`: PowerShell build/upload/explicit filesystem initialization and Windows BLE observation.
- `tests/test_protocol.py`: host protocol error-path tests; `data/phase01/host-tests.xml`: executed JUnit evidence.
- `data/phase01/`: environment inventory, main/smoke test JSON and raw USB JSONL, host-radio results, recovery results, baseline and partition exports, preserved compile/upload verification logs.
- `README.md`, `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, and `recovery/README.md`.
- `builds/diagnostic/`: ignored local build artifacts and hashes. A deliverable ZIP includes the final binaries without the virtual environment or temporary compiler directories.

## Recommendations for Phase 0.2

Start with a versioned USB capability protocol, explicit subsystem ownership/lifecycle, and a minimal PySide6 connection/diagnostics shell. Budget against the worst measured free heap and largest block with radios active. Preserve USB recovery when memory is low; avoid a large inference arena or image buffer alongside BTDM without a fresh budget and physical test. Add deliberate power-cycle persistence and longer peer-radio stress before production claims. Keep computer control disabled until explicit local consent and authentication are designed.

Reference architecture constraints: [Espressif RF coexistence](https://docs.espressif.com/projects/esp-idf/en/latest/esp32/api-guides/coexist.html), [Arduino Preferences/NVS](https://docs.espressif.com/projects/arduino-esp32/en/latest/libraries/preferences.html). Hardware measurements above derive from the local captured evidence, not those reference pages.
