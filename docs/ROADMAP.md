# ESP OS roadmap

## Phase 0.1 — Hardware and environment validation

Deliver bounded USB diagnostics, environment evidence, repeatable build/upload, real CPU/radio/storage measurements, restart/recovery evidence, and an initial validated commit. Read the phase report for actual results and remaining coverage limits. No external modules or paid services.

## Phase 0.2 — System and host foundations

1. Use measured worst-case heap/largest-block budgets to define supported subsystem combinations and a low-memory policy.
2. Introduce versioned commands/capability discovery and a resource-aware subsystem lifecycle manager, retaining finite deadlines and recoverable USB access.
3. Build a minimal native PySide6 desktop shell: device discovery, connect/disconnect, diagnostic dashboard, command terminal, and read-only evidence viewer.
4. Add explicit local consent/authentication before any future computer-control feature. Keep it disabled by default and outside unauthenticated radio services.
5. Design durable configuration schema, update manifests/checksums, backup verification, and migration policy. Do not promise OTA rollback merely because two application slots exist.
6. Extend hardware soak duration and RF/client tests on the existing computer where its adapters support them. Validate USB unplug/replug and intentional power-cycle persistence with the user.

## Later milestones — plan only

- Embedded application manager and isolated resource ownership.
- Small neural-network inference with measured tensor/static-memory budgets.
- Artificial-life/evolution simulation and procedural pixel-art generation with host-assisted previews.
- Optional local ComfyUI integration running on the computer, independent of paid cloud services.
- Authenticated wireless file service using bounded internal-Flash storage.
- Explicitly authorized remote computer control with narrow permissions and auditability.
- Backup/recovery/update platform and mature desktop diagnostics.

Milestones require separate scope and acceptance criteria. The ESP32 does not gain desktop-class RAM/GPU capability through this roadmap. Preserve the no-extra-module baseline and document every hardware limitation with actual measurements.
