# Rebuilding the Windows desktop

Use the project's existing `.venv/Scripts/python.exe` and pinned dependencies. Do not rebuild or upload MCU firmware for a desktop release.

1. `python release/build_release.py` builds the GUI and fixed console helper with PyInstaller. Public assets, reviewed recovery components, documentation, license texts and unmodified esptool source are copied from explicit allowlists. Output: `builds/release10/dist/ESP OS`.
2. Obtain the portable NSIS3.13 ZIP from the official NSIS download site / SourceForge. Verified ZIP SHA256: `ba63dffc4410ee89193e1cb5a41989991bd77c61068da17e3156d136b7b0b3d8`. Extract to a build-tools directory; no global installation is required. Pass its `makensis.exe` explicitly: `python release/package_installer.py PATH_TO_MAKENSIS`.
3. Inspect the candidate output in `releases/1.0.0-rc.1`. Validate the actual packaged executable, not source imports. Fixed opt-in modes accept a fresh output file: `--self-test`, `--device-self-test`, `--ui-self-test`, `--acceptance`, `--guard-crash-check`. The last two require visible isolated local test interaction. No mode runs during normal startup. Do not replace literal phone/cable acceptance with software fixtures.
4. Freeze public manifests/checksums after tests and commit. Final release promotion must call the unchanged Phase0.7 release gate, which currently fails closed. A candidate is explicitly permitted and never implies gate completion. Do not push externally.

The frozen GUI cannot act as a console subprocess: its streams may be None. The separate `tools/ESP OS Tools.exe` exposes only fixed `--esptool` and `--guard PID` modes, preserves real private pipes and starts the guard without importing Qt/esptool first. No arbitrary imported scripts or remote installer endpoints exist. Runtime data defaults to Windows LocalAppData/ESP OS and never lives in the install tree. The portable distribution uses the same profile; installation and uninstallation never flash hardware.

NSIS silent directory syntax is a fixed native Windows command line with the final **unquoted** remainder `/D=path with spaces`; generic argument-list quoting prevented selection in the retained first test. `_?=install path` similarly permits synchronous in-place uninstaller testing. Never compose these from untrusted arbitrary strings or execute through a shell. Normal users should use the directory-selection wizard.

Third-party license texts, installed package license metadata and esptool corresponding Python source accompany the payload. PySide/Qt6.12.1 uses unmodified shared libraries under the available LGPLv3 option; included license texts and upstream source references document that choice. No project-wide license is newly assigned to the owner's original code by this packaging task. Public redistribution still requires the owner to choose a compatible project license and comply with all third-party terms; the local candidate is not an assertion of that legal review.

Official build references: https://nsis.sourceforge.io/Download , https://sourceforge.net/projects/nsis/files/NSIS%203/3.13/ , https://doc.qt.io/qtforpython-6/licenses.html .
