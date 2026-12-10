# ESP OS 1.0.0 — Quick start

This distribution is a release candidate until its validation report explicitly closes every required physical Remote PC gate. Desktop version 1.0.0 manages the preserved ESP32 firmware 0.7.1 (repair071b); different version numbers are intentional.

1. Run the per-user Setup wizard, or extract the entire portable ZIP. Keep ESP OS.exe, _internal, tools and public assets together. Run ESP OS.exe. Python and Arduino IDE are not required.
2. Connect an ESP32 DevKit V1 with a USB data cable. Select Auto-detect and Connect device. One CH340 adapter must be present; ambiguous adapters are refused. If no COM port appears, use the CH340 driver supplied by the board vendor or WCH's official Windows driver page. Do not disable Windows driver/security protections.
3. System Center shows actual firmware, heap, tasks, filesystem and USB status. Unavailable CPU/task utilization is labelled. Use Applications to start/stop embedded tasks; respect resource admission failures.
4. Open FileVault for small verified transfers, BioSim for embedded artificial life, PixelForge for embedded art, Neural Lab for Windows training and ESP32 inference, Image AI for an existing local ComfyUI backend, Remote PC for explicit local consent, or Firmware Hub for USB firmware/recovery.

Local user data and private backups are in `%LOCALAPPDATA%\ESP OS`. Uninstall preserves this directory and unknown installation files. A portable copy uses the same user directory by default. For an isolated profile launch `"ESP OS.exe" --data-dir "D:\ESP OS Data"`; keep it outside the installation tree. Existing source-project data is not automatically imported or copied into a release. Export/import it explicitly through the relevant application.

## Image AI

Start your existing ComfyUI yourself, listening only on loopback (normally http://127.0.0.1:8188), then use Discover in Image AI. No backend, custom nodes, model weights or downloads are bundled. Windows performs diffusion; ESP32 manages bounded queue metadata. Review a built-in workflow and approve submission. Running cancellation remains disabled unless the installed backend's per-prompt API has verified compatibility; never use a global interrupt to cancel someone else's work.

## Remote PC

Authorization starts OFF and is never restored automatically. Laptop communication stays on USB and its normal Internet connection. Only the phone joins the ESP32 access point. Start the controller page, open http://192.168.4.1:7342 on the phone, select permissions, enable a new pairing, enter the one-use code, and approve the matching request locally. Approve the isolated test window before input. Local emergency STOP revokes authorization and releases held input. Expiry/interruption requires fresh local approval; do not retry uncertain actions. This is a trusted-local HTTP service without TLS, not Internet remote access.

## Firmware and recovery

Startup, install and uninstall never flash the device. Firmware Hub accepts explicit, hash-checked component manifests; arbitrary binary offsets are refused. The included approved image preserves the original 4 MiB layout. Detect first, preview, confirm locally and keep USB power connected. A normal install backs up affected/protected regions privately, then writes app0 only. External firmware can replace ESP OS. Cancellation during a write waits for verification; interrupted Flash is not atomic rollback.

If ESP OS does not boot: close other serial clients, hold BOOT, press/release EN, wait two seconds, release BOOT, keep USB connected, then use Detect device / ROM recovery and a verified same-device private backup. Restore through the explicit local preview. Preserve NVS and LittleFS; never erase the whole chip or format to hide an error. Public recovery images do not contain your private credentials/files. See docs/FIRMWARE_HUB.md for exact regions and recovery procedure. USB ROM recovery is preserved; the second app slot alone is not OTA/rollback.

## Troubleshooting

- Serial busy: close the other ESP OS/serial application; only one owner can use USB. Firmware Hub disconnects normal services and requires a fresh Connect device afterward.
- Resource rejection: stop unused embedded apps or reduce world/model/image sizes; never lower reserves.
- Offline: telemetry clears instead of presenting invented values. Reconnect over USB; remote consent remains OFF.
- Windows warning: builds are unsigned. Verify checksums and origin; this guide does not ask you to bypass security protections.
- Report the concise error and release version. Do not share NVS/backups, pairing codes, tokens, private logs, prompts or personal files.
