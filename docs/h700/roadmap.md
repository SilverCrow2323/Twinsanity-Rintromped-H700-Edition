![H700 porting roadmap](assets/hero.svg)

# Porting roadmap

**A staged route from proven hardware access to a stable, reproducible handheld release.**

> [!IMPORTANT]
> Each milestone has an evidence gate. A green compile job does not imply that shaders, images or gameplay work on the device.

## 🧭 Milestone map

~~~mermaid
flowchart TD
    A["1 · Hardware preflight"] --> B["2 · GLES compile + link"]
    B --> C["3 · Production shader tests"]
    C --> D["4 · GS surfaces + image validation"]
    D --> E["5 · First NativeEE frame"]
    E --> F["6 · Game boot + title"]
    F --> G["7 · Input · audio · disc · saves"]
    G --> H["8 · Performance · packaging · release"]
~~~

## 📍 Current progress

## 🧪 Physical full-runner bring-up — 13 November 2026

An earlier full runner was installed and launched on a physical H700/Mali-G31 using the user's own disc image. The launcher passed `--iso`; NativeEE identified the PAL `SLES-52568` image, loaded the retail ELF, initialised the muOS gamepad and SDL audio, and created an ES 3.2 context. The first PS2 vertex shader then failed because the raw GLSL source contained a leading newline before `#version`. The GLES source normaliser was subsequently fixed and its production shader library now passes the blocking Mesa GLES smoke. A separate first-run `userdata/` creation bug was fixed and covered by host regression tests.

The 13 November report does not record an exact firmware build, package SHA-256 or Actions artifact for that physical runner; do not attach the later CI package hash to this older test.

## 🧪 Later physical PAL run — partial game boot, OOM blocked

A subsequent H700/Mali-G31 report records the user's PAL image reaching `levels/earth/hub/beach`, so a NativeEE-rendered game scene and partial game boot were achieved on an earlier package. The Linux OOM killer later terminated `te-game`; the recorded peak was approximately 706 MiB file-backed RSS plus 127 MiB anonymous RSS. This is a confirmed memory-pressure termination, not evidence of a GLES shader crash.

The report did not preserve the exact muOS build, source commit or package SHA-256. Do not attribute this physical result to the current CI artifact. The current 0.2.5-dev candidate adds first-draw texture decoding, smaller retained texture-pool budgets and RSS telemetry, but those mitigations have not yet been re-tested on the device. The first-frame milestone is therefore **historically demonstrated**, while the current package, sustained gameplay, controller, audio/video, disc streaming, saves and thermal behavior remain open.

**Milestone boundary:** physical runner startup and disc/retail-ELF initialisation were demonstrated, but the first NativeEE-rendered frame, title screen and gameplay were **not**. The shader normaliser fix has not yet been retested on the physical Mali device.

## ✅ CI evidence — 16 November 2026

Exact code HEAD `681f0b3249cbb4e3f900ff55db4db252c949e3e3`, H700 run [#310](https://github.com/SilverCrow2323/Twinsanity-Rintromped-H700-Edition/actions/runs/43844953315), passed all six jobs: host checks, GLES renderer compile, blocking Mesa production-shader smoke, full AArch64 runner link, diagnostic package and full muOS muxapp package.

The full runner is ELF64 little-endian AArch64 PIE and requires symbols up to `GLIBC_2.30`, within the pinned Bullseye GLIBC 2.31 baseline. FFmpeg 6.1.2's minimal MPEG-1/2 decoder + parser + swscale subset is statically linked with the LGPL recipe.

The full runner-candidate `.muxapp` was downloaded and inspected: valid ZIP, exact `TwinsanityRintromped/` root, launcher/language files, diagnostics, runtime and licence payload. Inner package SHA-256:

```text
f243a70cd66cdcab65f2cbc1dd8f1750536bbb21dfb31a4c388ef35369b54e53
```

Actions artifact ID `14214608053`; outer ZIP digest `3a53eed01fd3e43583bb13b3758aafd48b5800ce1fecc61c32b01353d5b5d8e9`.

**Critical build boundary:** this CI run had no title ELF or disc image. Title-specific recompilation, game composition and title-dependent EE/CDVD tests were skipped. The linked NativeEE runner and complete package are not proof of a playable game or first frame. The Mesa shader smoke validates compile/link on llvmpipe only, not Mali rendering.

| Stage | Exit criteria | State |
|---|---|---|
| 1 · Hardware preflight | EGL 1.4, GLES 3.2, SDL Mali window and visible swaps | **Passed on physical H700** |
| 2 · GLES compile + link | Renderer and SDL source objects cross-compile for AArch64; NativeEE runner links against ARM64 GLES and static LGPL FFmpeg | **Passed in CI** (`681f0b32`) |
| 3 · Production shaders | Required NativeEE programs compile/link in Mesa and on Mali-G31 | **Mesa CI passed**; an earlier physical game scene rendered, but current-package shader retest is pending |
| 4 · GS surfaces | Mesa CI covers RGBA8 + DEPTH24_STENCIL8 FBO, texture upload/mipmaps, blit and pixel readback; Mali validation pending | **Mesa CI only** |
| 5 · First engine frame | NativeEE presents a deterministic renderer-generated frame | **Historical physical pass** on an unpinned PAL package; current candidate retest pending |
| 6 · Game boot | Game reaches title and first interactive scene | **Partial** — beach hub reached, then OOM termination |
| 7 · Runtime systems | Controls, audio, ISO streaming, saves and clean exit | Pending |
| 8 · Release | Stable frame pacing, thermals, install/update and docs | **Runner candidate packaged**; title-specific build and physical validation pending |

## 1 — Hardware preflight · PASSED

- EGL 1.4 and GLES 3.2 initialise on the tested H700.
- SDL selects the `mali` video backend.
- A real SDL window creates an ES 3.2 context and presents six visible colour frames.
- Device profile and extension list are recorded in the engineering docs.

## 2 — GLES compile and link

- [x] Cross-compile the selected real NativeEE renderer and SDL source units for AArch64 against ARM64 GLES/SDL headers.
- [x] Build and link the NativeEE shader diagnostic executable against the ARM64 EGL/GLES sysroot.
- [x] Keep desktop, Windows and Vita paths covered by their separate build workflows.
- [x] Link the NativeEE AArch64 runner candidate against the Bullseye-compatible sysroot; CI checks the GLIBC 2.31 baseline (runner requires up to GLIBC 2.30). The latest run had no title ELF/disc input, so title-specific recompilation and game composition were skipped.
- [x] Build pinned FFmpeg 6.1.2 for AArch64 with the minimal static LGPL MPEG-1/2 + parser + swscale recipe.
- [x] Verify no dynamic FFmpeg libraries remain in the runner and retain the FFmpeg licence/build proof in the app archive.
- [x] Package the NativeEE runner candidate and three hardware diagnostics into a ZIP-based muOS `.muxapp`; verify root layout, executable modes, archive integrity and absence of user disc data.
- [x] Make renderer compile, Mesa shader smoke, full AArch64 link and full package gates blocking in CI.
- [ ] Run the packaged production shader smoke on the physical Mali-G31 and inspect its report.
- [ ] Retest the packaged runner on Mali after the shader normaliser fix; reach the first NativeEE frame, then validate title screen, controls, audio, streaming, saves and clean exit.

## 3–4 — Production shaders and GS surfaces

- [x] Execute the real `GlShaderLibrary::Build()` under Mesa GLES 3.2 in blocking CI.
- [x] Package the same NativeEE shader smoke as an AArch64 executable in the muOS diagnostic `.muxapp`.
- [ ] Execute the packaged `GlShaderLibrary::Build()` on the Mali-G31 and inspect `logs/gles-shader-report.txt`.
- [ ] Confirm every required shader program on the device and resolve any Mali-specific compiler differences.
- [x] Exercise an RGBA8 color target with a DEPTH24_STENCIL8 attachment, clear and pixel readback in the blocking Mesa GLES smoke.
- [x] Exercise texture upload, mip generation, framebuffer blit and pixel readback in the blocking Mesa GLES smoke.
- [ ] Test the full GS color/depth/stencil format matrix, Mali-specific filtering and synchronization, and compare deterministic images on the physical device.
- [ ] Capture deterministic images and compare them against desktop references.

## 5 — First NativeEE frame

- [ ] Initialise the renderer through the actual engine composition root.
- [ ] Draw a small deterministic scene using production buffers, shaders and render targets.
- [ ] Present through the normal SDL application path.
- [ ] Record GPU/API, shader results, frame time and memory footprint.
- [ ] Validate the captured image before moving to game boot.

## 6–8 — Game runtime and release candidate

The NativeEE runner-candidate `.muxapp` now exists as a reproducible CI artifact. A previous physical PAL run reached the beach hub but was terminated by OOM; its package identity was not recorded. The latest CI build still had no title ELF/disc input, so title-specific recompilation and game composition were skipped. The next test is to install the exact current package, retest Mali shaders, repeat the beach-hub boot and measure whether the memory mitigations prevent OOM.

The final stable-release gate still includes repeatable cold boot, correct rendering, controller mapping, audio, disc streaming, save/load, clean shutdown, stable frame pacing/thermals, upgrade-safe muOS packaging, user-data preservation, clear troubleshooting guides and a reproducible CI artifact.

## Definition of done

A playable H700 release must repeatedly boot the user's own game image, render representative scenes correctly, accept controls, play audio, stream disc data, save/load, exit cleanly and sustain an agreed performance/thermal target. Every claim must be backed by physical-device evidence.

[Back to the H700 hub](README.md) · [Graphics port](graphics-port.md) · [Build guide](building.md)

## Evidence verifier and complete H700 CI candidate — 2026-11-29

- [x] Verify the offline evidence bundle against file sizes and SHA-256 fingerprints; reject missing, modified, symlinked and unexpected evidence paths, including symlinked package parents.
- [x] Complete host checks, ARM64 GLES renderer/SDL cross-compilation, Mesa production-shader smoke, AArch64 package build, full NativeEE/game runner link and full muOS muxapp assembly.
- Evidence: [H700 workflow run #46280190221](https://github.com/SilverCrow2323/Twinsanity-Rintromped-H700-Edition/actions/runs/46280190221) passed all six jobs.
- This is reproducible host/CI evidence. It does not replace a fresh physical H700 installation, game boot, sustained gameplay, audio/input, memory-pressure or thermal test.
