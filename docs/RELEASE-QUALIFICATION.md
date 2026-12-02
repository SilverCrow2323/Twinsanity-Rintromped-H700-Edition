# Twinsanity H700 — Release Qualification

## Product boundary

Twinsanity Rintromped H700 Edition is a multi-platform development/build environment with a dedicated RG35XX H/H700 porting target. Desktop Windows/Linux/macOS builds and H700 runtime evidence are separate qualification tracks. Host asset scans, QEMU, cross-compilation and screenshots do not prove physical H700 behavior.

## Automated acceptance

- Native/source syntax, build and package workflows pass for each declared desktop target.
- Asset scanner rejects malformed, missing, unsafe and over-budget assets.
- Evidence report validator distinguishes automated_host from physical_device and rejects invalid timestamps, identities, enum types, duplicate test IDs, symlink paths and oversized reports.
- A host report must identify the runner and must not claim device model/firmware/build.
- A physical-device pass must identify the exact device, firmware, OS build and evidence files.
- Release distribution scripts produce deterministic manifests and checksums.

## H700 acceptance

Record RG35XX H hardware revision, exact muOS image/build, TF1/TF2 layout, controller mapping, package SHA-256, runtime/toolchain commit and evidence report. Test cold boot, renderer, controller, audio, save-state, cutscenes, disc identity, storage, shutdown and rollback. Record actual logs and captures; do not infer a hardware pass from an automated_host report.

## macOS/desktop acceptance

Every supported runner must finish its own build and packaging job. A cancelled runner is incomplete, not a pass and not a code failure. Keep macOS ARM64, Windows and Linux results separate.

## Release blockers

- Any cancelled/failed required platform job.
- Host evidence represented as physical-device evidence.
- Missing H700 firmware/build identity or evidence files.
- Unresolved NativeEE/Mali-G31 rendering, audio or controller issues.
- Missing reproducible package checksums or rollback evidence.

## Target

Target artifacts: desktop builds for supported host platforms and a separate H700/muOS package. No new public release is ready until all required CI platform jobs finish and the physical H700 report is reviewed. Keep the existing release/tag unchanged.
