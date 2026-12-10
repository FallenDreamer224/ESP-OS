# Phase 0.8 — Firmware Hub report

December10,2026, America/Mexico_City. **Firmware Hub compact acceptance completed.** The owner explicitly authorized0.8 despite remaining0.7 coverage. Phase0.7/0.7.1 remain formally OPEN with their release gate unchanged; remaining input/disconnect coverage is tracked for Phase1.0. Initial development checkpoint0afbf97 and the follow-up evidence checkpoint do not certify Phase0.7 closure. No external push.

## Implementation and safety

Native PySide6 Firmware Hub uses the existing venv, esptool5.7, CH340 discovery and validated DIO/40MHz/4MB app upload settings. No dependencies, MCU firmware/service or network flashing endpoint were added. The firmware-hub MCU registry descriptor stays non-startable because installation is a desktop ROM/USB operation. Arduino CLI build/recovery scripts remain available; no rebuild was needed.

Local library import/export validates explicit chip/layout/component offsets, sizes, SHA256, ESP32 image checksum/embedded digest and erase-sector overlap. Import executes no scripts. Reviewed original4MB layout only. App0 is required and only app0 is installed normally; supplied boot/partition/OTA components must already match. External app0 firmware can replace ESP OS; the preview explains this and requires local confirmation.

The shared worker revokes Remote PC, stops conflicting applications and releases the existing client before acquiring USB. New worker jobs are refused during exclusive ownership; Qt stays responsive. Backups privately preserve and independently verify app0,NVS,LittleFS,boot/partition and OTA metadata before writing. Restore verifies same-device identity, fixed regions, lengths and hashes and snapshots current contents before replacement. History and live/retained diagnostics are visible with bounded UI reads. Cancel is checked before writing and deferred through a write/verification; interruption is not atomic rollback. No whole-chip erase, filesystem format, security/encryption/eFuse mutation, WLAN/profile/routing/DNS change or paid service occurred.

## Actual hardware acceptance

ESP32-D0WD-V3 revision3.1,240MHz,4MiB,no PSRAM,CH340 COM5 auto-detected. Current application SHA256:

`1cee54a5e754522232bc8c94ab619b7262125a138041fc9858a3eb35fcfa2705`

| Check | Actual result and boundary |
| --- | --- |
| Native detect/private backup | Passed;5 regions,2224128B; physical verify-flash plus local SHA checks; no private contents exported |
| Invalid imports |5 library/preflight checks passed; incompatible chip/layout/hash rejected before serial access; import/export component hashes agree |
| Native installation | Owner clicked local Yes; native2.jsonl records success at460.268s; app0 written, app0 and original NVS/LittleFS verified before reset |
| Healthy boot/prior apps |9 passed after install and9 after recovery; Core,FileVault,rule/neural BioSim,PixelForge,exact Neural Lab inference,embedded ImageAI synthetic coordination and Remote PC defaultOFF |
| Physical ROM | Passed after owner's BOOT/EN sequence; no-reset handshake established ESP32 before automatic reset was used |
| Actual interrupted write | esptool process deliberately stopped after reported flash progress0x0001bb98; application digest mismatch observed; boot/LittleFS/OTA remained exact |
| Private ROM restore |13 checks passed in rom08c-restoration.json, including verified same-device private restore and all4 approved components |
| User data | Configuration and network credentials match privately; all16 existing FileVault paths,sizes,SHA256 agree before/after; no credential values exported |
| Serial ownership/GUI | Concurrent serial open rejected during actual read; native Qt heartbeat continued during jobs; final native USB reconnect and history views observed |
| Host regressions |14 focused library/history/widget checks,6 strict NVS policy tests and1 targeted worker-exclusivity test passed; these are host tests, not hardware actions |
| Preservation/provenance |1776 passed across1743 protected baseline files; current compiled source/component and original partition checks passed |
| Credential-field scan |26 JSON/JSONL files,0findings/parse errors; snapshot known-field scan, not universal secret detection |
| Final readiness | Visible desktop USB-connected, Core0.7.1, Remote PCOFF, radiosOFF, healthy filesystem/watchdog/heap |

The ImageAI check uses synthetic backend state on the physical embedded queue; no ComfyUI backend/diffusion run was started. FileVault smoke reads/hashes existing files rather than modifying user data. Repeated assertions are not independent capabilities. No long historical matrix was repeated.

## Findings and retained failures

Original ESP32 ROM does not implement GET_SECURITY_INFO. First native detection failed without writing Flash; read-only security-register helpers from installed esptool corrected detection. The original full host run209passed/2failed on an old labelled widget worker contract; the corrected focused tests pass. No unrelated functionality or safety deadlines were changed.

rom08a/rom08b received no data during initial manual-ROM attempts and wrote nothing. The fresh owner confirmation enabled rom08c's no-reset handshake. That run physically interrupted app0 and detected the incomplete image, then stopped at a strict raw-NVS comparison. Offline CRC-checked analysis of27 written records found exactly one changed value: Core boots124→125; no user entry changed. The trace does not identify which transition incremented it. Original failed evidence remains unchanged.

The acceptance fixture now compares NVS user entries while allowing only typed boots/booting bookkeeping in the original esp-os-core namespace. Six tests refuse parameter/credential/namespace/CRC changes. Applying it to the actual snapshots passed. No destructive interruption was repeated to replace the old result. A separate actual private restore completed afterward; post-boot semantic comparison proves settings,credentials and16 files survived. NVS raw bytes are not promised identical after normal boot bookkeeping. Format reference: [Espressif NVS layout](https://docs.espressif.com/projects/esp-idf/en/v5.1.3/esp32/api-reference/storage/nvs_flash.html).

## Measured resources and limitations

MCU firmware unchanged: linked1155752B, actual image1155904B, static56616B, same1900544B app slot/partition map. Post-recovery smoke: free260648B, historical minimum210828B, largest110580B,10tasks, loop-stack watermark2816B, integrity/watchdog true, safeModeOFF. Floors65536B/32768B preserved. These are finite samples, not peak or lifetime leak proofs.

During documented native jobs,207 busy snapshots sampled whole-desktop RSS194187264–210014208B. Qt heartbeat counters are event-loop activity, not rendering FPS. Post-recovery3s idle measurement: CPU median6.2% (raw psutil process percent), RSS194736128–194760704B; venv launcher excluded. No isolated installer CPU/peak claim.

Only this ESP32/approved layout was physically tested. External compatible app0 support is implemented but no third-party image was physically installed. The interrupted-process scenario proves an actual partial Flash write/recovery, not literal power removal at every stage. No OTA, atomic rollback, partition migration, generic scripts, encrypted-device install or security-setting modification is offered. Private snapshots/history remain ignored. Public recovery/phase08 contains only approved components and an importable manifest, not NVS/LittleFS backups.

## Reproduction and recovery

Use START_ESP_OS.bat → Firmware Hub. Import recovery/phase08/manifest.json, detect the USB device, review Preview and install, confirm locally, then reconnect. For ROM recovery use BOOT held while tapping EN, release EN then BOOT; restore a verified same-device private backup or install the approved component package. Never format the data-bearing device. See [FIRMWARE_HUB.md](FIRMWARE_HUB.md).

Existing venv tools: validate_hub08_library.py FRESH; validate_hub08_smoke.py FRESH; validate_hub08_recovery.py CONFIRM_APP0_INTERRUPTION_AFTER_OWNER_BOOT_EN FRESH. The last is an explicitly destructive app0 acceptance scenario and requires the physical owner step; it creates verified backups and restores. Preserve fresh labels and failed records. Tests and all raw public evidence are under data/phase08; source/binary manifests, baseline, summary and final-readiness specify boundaries. No Phase1.0 implementation began.

The unchanged Phase0.7 release safeguard was exercised against its still-incomplete summary and rejected it as expected (prior-phase-release-safeguard.json). Final native evidence is frozen in final08-snapshot.jsonl; its live bounded observer remains open. Development checkpoints preserve this separation.
