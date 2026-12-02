# H700 hardware evidence

The H700 port is experimental until a dated physical-device record exists. A successful host build, QEMU run, CI job or emulator screenshot is not a physical RG35XX H test.

## Two separate evidence classes

### Automated host evidence

Use test_class = automated_host. Record the CI runner and full commit SHA. Do not populate physical device, firmware or OS-build fields. Host evidence may establish compilation, parsers, state machines, mocked services and deterministic replay contracts only.

### Physical device evidence

Use test_class = physical_device. Record all of:

- Exact handheld model/revision.
- Exact muOS release/build identifier and any relevant boot configuration.
- Full tested commit SHA.
- UTC test timestamp.
- A result for each named test.
- Relative evidence files (logs, photos or captures) stored beside the report.

A physical report with result = passed must reference at least one existing evidence file. Evidence paths must remain inside the report directory and must not traverse symlinks.

## Validator

Run:

- python tests/test_hardware_evidence.py
- python tools/validate_hardware_evidence.py hardware-evidence/<report>.json

The validator checks report structure, test IDs/results, commit identity, timezone-aware timestamps, class-specific fields and evidence path confinement. It does not authenticate the tester, verify the truth of a photograph or certify game compatibility.

## Minimum RG35XX H test matrix

Keep each result separate; do not convert an untested item to passed because another test succeeded.

- Cold boot and repeated launch/exit.
- Display initialization, 640x480/target mode and renderer reset.
- D-pad, face buttons, shoulders, triggers and Start/Menu mapping.
- Audio initialization, playback and recovery after focus loss.
- Storage discovery, low-space handling and read-only preflight.
- Suspend/resume, crash/forced-exit recovery and diagnostic export.
- Frame pacing, memory headroom and thermal/performance observation.

No report should include ROMs, disc images, saves, copyrighted game assets, credentials or private device identifiers. A physical test report records the environment and observed behavior, not game data.


## 2026-12-01 — evidence report consistency

- A report marked passed cannot contain failed or blocked test rows.
- A failed report must include at least one failed test; a blocked report must include at least one blocked test.
- The tested_at_utc field must use a zero UTC offset, not merely any ISO-8601 offset.
- These checks validate report integrity only. They do not create or imply physical H700 evidence.


## 2026-12-02 — bounded and unambiguous evidence reports

- [x] Reject duplicate JSON object keys at every nesting level before interpreting a host or physical-device evidence report.
- [x] Limit evidence attachments to 128 and each relative evidence path to 240 UTF-8 bytes.
- [x] Add regressions for root/nested duplicate keys, evidence-count overflow and overlong evidence paths.
- [ ] Complete the macOS ARM64 workflow and collect genuine RG35XX H evidence; these host checks do not qualify physical hardware.
