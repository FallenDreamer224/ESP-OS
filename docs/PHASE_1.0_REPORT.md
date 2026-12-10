# Phase 1.0 — Final validation and packaging

Status: RELEASE CANDIDATE 1.0.0-rc.1. Available compact validation completed; final release blocked by retained acceptance gates. The owner cannot continue physical phone steps and requested completion of the remaining work. A final release is not certified while the mandatory Remote PC release gate remains incomplete. Desktop1.0.0 and embedded repair071b0.7.1 are intentionally separate versions. No MCU rebuild/upload, Flash erase, partition migration, formatting, eFuse/security change or laptop networking change was performed in this phase.

## Implementation

Existing PySide6 desktop preserved. Added version/About/icon, runtime asset/user-data paths, public recovery-library initialization and a fixed console helper for esptool and the independent UP-only guardian. The normal GUI is windowed; the helper has actual private stdin/stdout pipes and no network listener. Guard code, contact/action/hold deadlines, authentication and target checks remain unchanged. No startup flashing or automatic approval restoration.

One-folder PyInstaller6.22.3 build uses the existing Python3.13.7 environment. No end-user Python/venv/Arduino IDE is required. Shared Qt/PySide6 and dependencies remain replaceable dynamic files. ComfyUI/model checkpoints/private datasets and all existing owner data are excluded. Normal writable state/private backups use LocalAppData/ESP OS; source mode preserves existing repo paths. Explicit alternate data roots must remain outside installation.

NSIS3.13 is a portable build-only dependency downloaded from the official SourceForge distribution, ZIP SHA256 ba63dffc4410ee89193e1cb5a41989991bd77c61068da17e3156d136b7b0b3d8. No global compiler installation or administrator requirement. Installer provides wizard/components/directory selection, Start Menu, optional desktop shortcut, HKCU uninstall metadata and an uninstaller deleting only owned payload files and empty directories. Unknown install files and all user-profile data remain. No serial/Flash operation occurs during install/uninstall.

## Executed checks so far

| Scope | Actual result |
|---|---|
| Targeted source regressions |38 passed; Remote PC gate/diagnostics, desktop and Firmware Hub |
| New runtime path/helper boundaries |3 passed; no hardware claim |
| Frozen software / Unicode installation path |6 passed; actual approved recovery inspection, helper esptool5.7.0 and guard zero-mask ACK |
| Guard ready |164.344ms in the selected frozen software run; original800ms deadline retained |
| Actual frozen device components |12 passed; FileVault verified model upload/readback, actual ESP32 inference, BioSim rule state roundtrip/neural policy, embedded PixelForge+PNG, ImageAI coordinator, reserves and16 preexisting files preserved |
| Actual frozen GUI/USB |15 passed; all8 app routes/guide, System Center, Firmware Hub exclusive detection and manual USB reconnect; remote authorizationOFF |
| GUI timing |Window construction1.215s; first USB ready1.707s within the process; maximum20ms Qt heartbeat interval74.797ms during15.710s flow including serial/ROM detect; not a cold OS-launch or endurance benchmark |
| Frozen independent guardian |Actual isolated Shift hold, parent exit73, independent release and guard exit passed; combined completion observed41.978ms after observed parent exit |
| Actual default installer/uninstaller |11 checks passed, including installed executable, HKCU/shortcuts and preservation of unknown/profile files |
| Actual Unicode/space selected installer/uninstaller |12 checks passed using the documented native NSIS command line; installed executable6 software checks also passed |
| Static preservation/public payload audit |2438 passed,0 failed;592 files/209722786B at this snapshot; no private/checkpoint path or owner-specific textual path finding |
| Real local ComfyUI from frozen GUI |Explicit retry passed after owner started a ready instance: ComfyUI0.47.5,45samplers/9schedulers,discovery21.305ms. Zero installed checkpoints reported; diffusion on this instance is blocked, not passed. No downloads or global interruption |
| Actual iPhone acceptance |Owner reported closure/revocation and later approval, but the actual packaged observer and UI still show0requests/0executed actions/no sandbox or grant. Preserve these as owner confirmations, not instrumented passes. Owner subsequently became unavailable; remaining physical gates BLOCKED |
| Fresh Unicode user profile |6 frozen software checks passed in a new LocalAppData Unicode directory; guardian ready227.200ms |

During selected component checks: actual ESP32-D0WD-V3 rev3.1,2cores240MHz,4MiB Flash; heap pool331180B. Initial heap280308B/min250620B/largest110580B. Compact creative coexistence heap254272B/11tasks. After cleanup heap279984B/min247264B/largest110580B/7tasks. Integrity/watchdog true, safe modeOFF. LittleFS returned to155648/262144B;16 existing file SHA256 values preserved and owned test files removed. Three tiny FP32 identity-model inferences matched exactly; median7us/worst115us,129us total algorithm time; full client operation0.113s including communication, not a representative large-network benchmark. BioSim neural2ticks recorded8policy evaluations,8-4-4Q5 policy; no host substitution.

## Retained failures and limits

Two early custom-data-root checks in the Documents test workspace did not produce a valid report: observed WinError2/3 directory creation failure and a subsequent25s timeout. Intended LocalAppData profile and a fresh Unicode LocalAppData profile passed. Do not label those failed attempts as passes or invent their cause. First installer test ran while the compiler still held the output (WinError32); the next quoted /D test installed the default location, so its expected Unicode-location assertion failed. Corrected fixed native NSIS command-line syntax passed both install/uninstall workflows; no product safety mechanism was changed. Original installer10a evidence remains.

Phase0.8 physical app0 installation, real interrupted write/manual BOOT/EN ROM restore, protected components and semantic NVS/16-file preservation are reused: unchanged transaction logic and approved binary/layout. Destructive tests are not repeated. Normal detect may reset the MCU; boot bookkeeping may change. No OTA/rollback claim follows from a second slot. Outstanding Phase0.7 physical gates remain mandatory and are not replaced by software reconnects, zero-mask ACKs, prior owner confirmation or simulated actions.

Builds are unsigned; no certificate/security bypass is introduced. Windows11 current machine was exercised; clean-machine/no-Python installation, mixed Windows versions and overnight stress are not claimed. Native welcome/completion wizard rendering observed; owner completed one real wizard installation during review. Selected Unicode directory installation passed. Optional desktop shortcut has ownership-conditional cleanup; its checked branch was not exercised. License texts/notices and exact component/source hashes accompany the final candidate artifacts. No external push is authorized.

## Candidate delivery and remaining gates

Fresh packaged Firmware Hub backup passed10checks: five private regions verified; all4approved physical component digests matched;27typed NVS entries preserved exceptboots. Private backup2224128B stays outside release packages. Actual restoration/interrupted writes reuse unchanged Phase0.8 physical evidence. Post-backup USB reconnect returned healthy0.7.1 with authorizationOFF.

No new phone actions/grant were instrumented; no new phone latency/throughput/categories are claimed. Prior actual300s/73actions remain valid. Separate browser/Wi-Fi/literal USB/localSTOP/held-release/fresh-consent and>=100/category acceptance remain BLOCKED by owner availability. The unchanged final-release gate refuses promotion. Phase0.7/0.7.1 stay OPEN; no final v1.0.0 tag. The packaged isolated parent-exit guardian passed separately.

Artifacts: releases/1.0.0-rc.1 contains Setup, portable ZIP, approved public recovery ZIP and application/build source ZIP. release-manifest.json and SHA256SUMS.txt carry exact sizes/digests and local commit/tag. Local tag v1.0.0-rc.1 is a candidate checkpoint. No external push or next feature phase. Install using the wizard or extract the complete portable folder, then Connect device. START_ESP_OS.bat remains unchanged for source users.

Current ComfyUI0.47.5 discovery passed but reports0checkpoints; no diffusion/per-prompt cancellation certification on this instance. No model download, automatic backend startup or global interruption. Earlier diffusion evidence is not new-package generation evidence.

Dependency licenses/notices and esptool source are supplied. No new project-wide license is assigned to owner code; a compatible public redistribution license remains the owner's decision. The local candidate does not assert legal review. No signing certificate was available. Protected/custom Documents profile failures, clean no-Python machines, optional shortcut checked branch, wider Windows/browser/DPI/endurance remain outside selected passed coverage.

Frozen-observer resource summary (diagnostic overhead included):

```json
{
  "sample_count": 3179,
  "observer_duration_s": 1590.602413700006,
  "process_CPU_percent_one_logical_CPU": {
    "median": 3.1,
    "p95": 18.8,
    "max": 37.5
  },
  "RSS_MiB": {
    "median": 160.083984375,
    "p95": 184.38671875,
    "max": 184.66015625
  }
}
```

Sanitized evidence is in data/phase10; raw phone/backup logs stay private. Final readiness separately records healthy USB and controlOFF.

Post-packaging closure: final installer update and nonempty-directory rejection passed5checks, preserving14private profile/backup files. Final archive/hash/path checks passed1027checks and delivered executables match the actual tested binaries. Candidate summary and exact artifact sizes/digests are recorded in data/phase10/release-artifacts.json and the output release manifest. Native current connection stayed healthy/controlOFF; the bounded private observer remains running because local input/minimization prevented a safe UI close. The installed final candidate is also available through Start Menu. Close the current USB-owning window before opening another copy.
