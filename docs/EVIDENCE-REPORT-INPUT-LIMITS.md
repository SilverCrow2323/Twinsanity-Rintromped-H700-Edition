# H700 Evidence Report Input Policy

The H700 evidence validator reads repository/CI-provided JSON and must remain safe even when the report file is malformed or replaced.

Before parsing, it now rejects symlinked path components, non-regular files (including FIFOs) and reports larger than 256 KiB. It reads at most limit + 1 bytes, then performs strict UTF-8 decoding and JSON parsing.

This is an input-integrity limit only. It does not upgrade a host report into physical-device evidence. The existing `test_class` separation remains mandatory: `automated_host` records identify the runner and cannot claim a device, while `physical_device` records must identify model, firmware, OS build and evidence files.

Host regression tests cover oversized JSON and FIFO input. Actual RG35XX H display, controls, memory and performance remain unverified until a physical run is recorded.
