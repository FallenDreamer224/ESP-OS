# Wireless services 0.3

## Provisioning and connection

1. Connect the desktop over USB and open Wireless services.
2. Provision credentials over trusted USB. The AP password and TCP token appear only in masked controls and remain in desktop memory.
3. Optionally change the AP SSID while Wi-Fi is off; supported names are 1–32 ASCII letters/digits/dash/underscore.
4. Activate the ESP32 AP over USB. On this laptop keep ordinary Internet and USB; only the phone joins the ESP32 AP with its provisioned password. Do not change laptop WLAN profiles or run historical network-switching fixtures.
5. Keep this desktop on USB. Other authorized local clients can use the existing generic TCP7341 service at192.168.4.1 after authentication; this does not authorize PC control. The phone controller instead opens HTTP7342 and pairs with the visible USB-connected host.
6. Stop or reconfigure the ESP32 AP over USB. The network client cannot close its own transport through a STOP wifi command. Active transfers must be cancelled/completed first.

The top USB selector remains the primary recovery path. Both transports have finite deadlines and automatic reconnect attempts. Auto-detect follows changed CH340 port numbers and refuses ambiguous matches. Switching/disconnecting cancels the current transfer and invalidates old queued jobs; stale work cannot run against a newly selected device/transport. Radios intentionally stay off after device reboot, so a TCP reconnection after power loss requires USB activation of Wi-Fi again.

## Credentials and rotation

Phase 0.3 separates the AP password from the TCP token. Each is independently generated as 32 hex characters. They are persisted together in one NVS string record, so rotation does not intentionally leave a half-updated pair. Rotation is USB-only, requires Wi-Fi to be stopped, and is rejected during transfers. The desktop asks for confirmation, rotates, then reprovisions only after success. Previous TCP tokens are tested for rejection after rotation. Reconnect only the authorized phone using the new AP password; keep this laptop on ordinary Internet/USB.

Legacy Core label, resource settings and SSID are preserved. The old Core 0.2 key remains in its legacy field for downgrade compatibility; the current firmware uses the new credential-pair record. Downgrading to old firmware does not guarantee the same network credentials—use USB provisioning. Raw NVS backups contain secrets and are kept in ignored local backups, not shared FileVault archives or ordinary logs.

## Threat model and security limits

The intended boundary is the owner-controlled computer and ESP32 on a trusted local access point. The service is not intended for public Internet exposure. AP mode is the default and no Internet routing, station interface, port forwarding or public discovery is enabled. The desktop rejects nonprivate/loopback/multicast remote addresses for its local TCP mode.

- WPA2 protects the wireless link; TCP also requires the full bearer token before negotiation or filesystem access.
- There is no TLS or application-layer encryption. A host that knows the AP password and can inspect plaintext TCP on the trusted endpoint/network can compromise a bearer token. Do not reuse these credentials elsewhere.
- USB is trusted and can provision credentials, alter settings, rotate keys, cancel/restart and access user files. Physical attackers can use ROM/debug/Flash access; Flash/NVS encryption, secure boot and eFuses are deliberately unchanged.
- Credentials reside in unencrypted NVS and in volatile desktop fields while connected. Masking is a UI precaution, not at-rest encryption. No OS credential-store integration is claimed.
- Ordinary Core logs contain event labels, not passwords/tokens. Diagnostic evidence redacts AUTH values and NETKEY results. File transfer evidence uses deterministic validation fixtures; ordinary desktop transfers do not automatically write payload logs.
- TCP is bounded to one client, 192-byte requests, 4096-byte responses, strict authentication/negotiation, three failed complete authentication requests, and a 5-second authentication deadline and 15-second idle/transfer timeouts. Only one complete request is dispatched per Core loop tick. Output uses a 256-byte batching buffer with a 200 ms nonblocking socket deadline and a 4096-byte total-response guard; a stalled reader is disconnected and its stage cleaned. Authentication is not authorization between multiple user roles; the single owner token controls the service.
- Path isolation, SHA-256, staged commit, quota and CRC protect integrity within that boundary. They do not turn untrusted native code or a compromised computer into a safe client.

## Station mode and encryption evaluation

The measured Wi-Fi/FileVault headroom is sufficient for the implemented AP/TCP service; see PHASE_0.3_REPORT.md. Optional station mode is deferred: it would extend exposure to an existing LAN, add personal router credentials and recovery/connection states, and needs separate trusted-network provisioning and physical AP/USB coexistence tests. It is not required for the ESP32/USB/computer-only baseline. No station-mode success is reported.

TLS is also deferred. Available heap alone is not a tested TLS budget: certificate provisioning/pinning, handshake peaks, task stack, socket failure behavior and memory recovery require dedicated measurement. This phase preserves the small shared protocol and restricts it to trusted local AP use instead of claiming untested transport encryption. Phase 0.4 should evaluate these controls before broader network deployment.


## Remote PC in Phase 0.7

The existing owner AP additionally serves static browser assets and HTTP pairing and authenticated Remote PC WebSocket control on port 7342, only while the managed remote-pc application runs. Existing generic TCP 7341/FileVault authentication is unchanged and does not grant host control. The Windows agent remains on trusted USB, so Windows can keep its ordinary network; only the phone needs to join the ESP32 AP. Use Remote PC -> Start controller page, provision AP credentials over USB, then join from the phone. Wireless services offers a timed local password reveal; passwords/tokens remain masked otherwise.

Separate single-use pairing plus matching local approval is mandatory. Browser HTTP has no TLS, station mode, routing or public exposure. Exact Host/Origin, bounded HTTP, volatile header-only session credentials, sequence ownership and leases are described in REMOTE_PC_SECURITY.md. Reboot leaves the AP and authorization off. A browser close performs best-effort revoke, backed by a controller heartbeat deadline. Keep USB recovery available.
