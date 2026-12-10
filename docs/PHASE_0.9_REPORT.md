# ESP OS — Phase 0.9 integration and UI report

December10,2026, America/Mexico_City. **Completed compact desktop integration/polish acceptance.** Current MCU remains repair071b0.7.1; no rebuild/upload, destructive interruption, partition/security change or laptop network modification. Phase0.7/0.7.1 outstanding coverage remains for1.0; no Phase1.0 packaging or fake closure.

## Interface and System Center

Existing PySide6 pages/framework retained. Shared dark shell, standard Qt icons, point-sized typography, consistent tables/buttons/dialog inheritance, scrolling wrappers, concise app instructions, tooltips and offline/error states. Eight app entries are visible; System Center owns the existing management tools. Removed the planned System Center placeholder and false MCU-unavailable indicators for desktop-only tools. System Center/Firmware Hub open their desktop pages without START requests or invented MCU allocations.

System Center includes overview/heap history, hardware revision/frequency, actual heap/minimum/largest block, filesystem usage/Flash capacity, RTOS count, app arena/budget/stack/tick table, USB/AP status, firmware/protocol/boot health, logs/export, settings, diagnostics/safe controls and USB terminal. Restart now requires a local default-No confirmation. Existing admission minima65536/32768B are also enforced by the settings controls. CPU frequency is not utilization; CPU/per-task utilization and full Flash usage remain explicitly unavailable rather than invented. Managed app arena/stack data are not an exhaustive RTOS task profiler.

Quick start is built in and offline, with processing-location explanations, experimental neural BioSim label, existing dataset/demo guidance and a local examples-folder shortcut. START_ESP_OS.bat is byte-identical to Phase0.8 and only launches the venv desktop. No dependency upgrades or new embedded engines/services.

## Measured optimization

Profiled first with a visible desktop and actual USB, then repeated the same12s idle scenario. Removed repeated unchanged table cells/styles/text and hidden disabled Remote PC page rendering. The authorization banner still updates while enabled or visible; independent input/guard enforcement is unchanged. STATUS retains its1s completion-based target; detail requests use3s and LOGS is fetched for its view/on demand. Active Remote PC service/leases, request bounds and deadlines were not changed.

| Measurement | Before | After |
| --- | ---: | ---: |
| Whole-process CPU, finite idle run | 7.68% | 5.47% |
| USB requests/s | 4.00 | 1.83 |
| Request count over12s | 48 | 22 |
| Largest sampled desktop RSS | 193,679,360B | 201,510,912B |
| Idle Qt probe maximum callback gap | 21.59ms | 21.56ms |

Observed reductions: CPU28.8% relative and requests54.2%. Added shell/views cost7.47MiB in these RSS samples; this is a tradeoff, not a memory-saving claim. cProfile was enabled in both runs and timings include all desktop threads/subprocess coordination. These are single short samples, not sustained/peak guarantees. The measured optimization stage preceded final wording/status-color adjustments; source hashes retain exact tested variants. Current construction1.777s/first USB-ready3.789s were measured only for the new shell; no startup speedup claim. Maximum callback gap while switching complex views was255.1ms; heartbeat callbacks are not rendered FPS.

## Executed validation

| Evidence | Result / boundary |
| --- | --- |
| host.xml |32 targeted GUI/Firmware Hub/Remote PC regressions passed |
| host-polish.xml |4 affected System Center/navigation/widget tests passed; overlaps earlier checks |
| host-scale.xml |2 owned-widget checks at Qt150% passed; Windows scale unchanged |
| integration.json/serial |11 actual USB checks passed; BioSim save/load CRC, PixelForge file save, Neural Lab FileVault deploy/exact inference, embedded synthetic ImageAI queue, reserves, cleanup, user-file hashes and Remote PCOFF |
| admission.json |2 actual resource checks passed; oversize demo rejected E_RESOURCE with reserves intact |
| native.json |16 real-USB owned-widget flow checks passed: all8 apps plus guide, hardware,980×680 logical sizing, software disconnect/reconnect and no restored Remote authorization |
| retained-protections.json |50 comparisons passed: firmware/recovery images, host guard/enforcement, Firmware Hub transaction/submit ownership, launcher/dependencies and release guard retained |
| preservation.json |1776 passed across1743 protected baseline files plus compiled-source/local-component checks; Phase0.8 physical digests retained, not rerun |
| final-readiness.json |Actual visible desktop USB-connected; Remote PCOFF; healthy0.7.1 device |

All16 existing FileVault files retain their hashes. Only a new unused unique test directory and three owned fixtures were created/removed. Device-final integration free heap260,648B, minimum210,692B, largest110,580B; same331180B pool and reserves. Modest coexistence free heap236,616B. Current final desktop snapshot is a later idle/cold state and is recorded separately; do not mix per-stage minima. Physical Flash/NVS are unchanged by this phase apart from normal boot bookkeeping and owned FileVault fixtures. Recovery binaries/partitions compare byte-for-byte to8eee2df.

Firmware Hub recovery/physical exclusive-port evidence from0.8 remains valid: its backend, page and transaction branch did not change. Host ownership regression passed; no needless destructive write or interruption was repeated. Source comparisons retain Remote PC enforcement/guard code; only its presentation refresh changed. Software serial reconnect does not satisfy the outstanding literal cable/phone-disconnect gates. No phone input grant was enabled. ImageAI used synthetic backend events on the actual embedded coordinator; Windows diffusion was not rerun.

Native visual inspection checked the final shell and connected status. Corrected a misleading idle footer and disabled-button styling found during review. Programmatic navigation is labelled separately from manual OS input. Exhaustive mixed-DPI, external firmware, overnight endurance and Phase0.7 mobile coverage remain unexecuted in this phase.

Setup issues retained in the work record: initial profiling lacked permission for existing private model-cache writes; authorized retry measured successfully. Interruption prevented a test file copy; a fresh Python copy restored the intended tests. Initial audit helper wrongly normalized binary newline bytes; exact-byte comparison corrected it and all50 comparisons passed. These were setup/verifier errors, not device failures or fabricated passes.

## Files and reproduction

Main changes: desktop/shell_ui.py, main.py, services_worker.py and presentation-only remote_page.py changes. Existing engines, models/data formats, security and Firmware Hub remain intact. New fresh-label tools: profile_desktop09.py LABEL, validate_integration09.py LABEL (close serial clients first), validate_desktop09.py LABEL (visible actual-USB flow, remains open), observe_desktop09.py --label LABEL (bounded final evidence). Tests: test_shell09.py plus existing suites. Reports/results: data/phase09, README, ROADMAP, RESOURCE_BUDGET and this report. Live readiness log is bounded/local; committed snapshot freezes the actual completion state.

Local development checkpoint follows validation; it does not certify Phase0.7 closure. No external push or Phase1.0 package. Leave the desktop on trusted USB with authorizationOFF; the laptop retains its ordinary network.

Final known-credential-field scan checked18 Phase09 JSON/JSONL files with0findings/parse errors (phase09-final-evidence-scan.json). This is a finite snapshot, not a universal secret detector. Private model caches, approvals and backups remain ignored.
