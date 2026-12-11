🌐 [English](LOCAL-ONLY.md) · [Deutsch](LOCAL-ONLY.de.md)

# Running the pipeline 100% locally - analysis & path

The current build is **hybrid**. Blender scene-building (phases 1-3), the own-voice TTS and the
Whisper re-check already run **locally**; only the metered render (phase 4), the image generation
and the vision-QA go off-device. This document lays out what a **fully local** setup looks like -
per stage, with concrete model choices, hardware tiers, minimum requirements, a throughput/cost
picture and a step-by-step migration path.

> **Evidence note.** The VRAM/speed figures below are **vendor / model-card / community-measured**
> values (linked under [Sources](#sources)), **not** measurements on this machine - treat them as
> planning figures. Our one measured local datapoint is the ~4 GB render GPU, which is exactly why
> phase 4 went to RunPod.

![100% local - what already runs here, what moves on-device](diagrams/local-only.svg)

## Evolution - from "local-first" to modular placement

The project did **not** start as a hybrid. The original goal was a **fully local** pipeline -
everything on-device, for data sovereignty and zero per-call cost. The blocker was **hardware**:
the local render GPU (~4 GB) cannot run the compute-heavy stages (phase-4 render, large video/vision
models) at a usable speed.

The response was not to drop the local goal but to make the pipeline **modular**: every stage is a
self-contained step with a defined input/output artefact and its own gate, so it can run **local, on
a pod, or against a hosted API** behind the same interface. Compute-heavy stages were then
**offloaded** (phase-4 render → RunPod; image generation and vision-QA → hosted), while the cheap and
privacy-sensitive stages stayed on-device (Blender build, own-voice TTS, Whisper).

The result: "local" is **not a binary** - it is a **placement decision per stage**, and the boundary
can move without rewiring the pipeline.

## Wege zum Ziel - deployment topologies

Because the stages are modular, the same pipeline runs in several placements:

![Deployment topologies](diagrams/topologies.svg)

| Preset | Script LLM | TTS (voice) | Image / video | Vision-QA | Render (ph4) | Assembly |
|---|---|---|---|---|---|---|
| **A. All local** (needs 24 GB+) | local | local | local | local | local | local |
| **B. Voice on pod** | local | pod | local | local | local | local |
| **C. Render on pod** (today) | hosted | local | hosted | hosted | pod | local |
| **D. Assembly on pod** | local | local | local | local | local | pod |
| **E. Thin client** | hosted | pod | hosted | hosted | pod | pod |

- **A - All local:** 100% on-device up to the upload click. Needs the recommended/optimal hardware (see section 3).
- **B - Voice on pod:** minimal offload - only the own-voice TTS runs on a pod (it can run on CPU, just slowly).
- **C - Render on pod (current):** build + TTS + Whisper local, generation + QA hosted, phase-4 render on RunPod.
- **D - Assembly on pod:** everything local except the ffmpeg assembly/encode on a pod.
- **E - Thin client:** the laptop is only an orchestrator; just the uploader stays local.

**The 3D line is no different.** With suitable hardware it runs **100% local up to the upload** - the
uploader (`api_upload_one.py`) runs on-device and calls the **YouTube Data API v3 over HTTPS** (the
only cloud touchpoint), so nothing else in the chain needs a cloud once the render GPU is big enough.

Only the **uploader** is always on-device by design; its single off-device call is the platform API.

## 1. What runs where today (baseline)

| Stage | Today | 100% local option |
|---|---|---|
| Script + second opinion (facts/language) | LLM (hosted) | local LLM (Qwen3 / gpt-oss) |
| Panels / keyframes (2D line) | image model (hosted) | FLUX.1 in ComfyUI |
| Voice-over (own-voice clone) | **local** (Qwen3-TTS) | same, on GPU for speed |
| 3D scene build (phases 1-3) | **local** (Blender 4.5) | unchanged |
| Final render (phase 4) | RunPod (metered GPU) | local GPU (Eevee / Cycles) |
| Vision-QA (style, brands, safe zones) | vision-LLM (hosted) | Qwen2.5-VL (Ollama) |
| Whisper re-check + timestamps | **local** (faster-whisper) | unchanged |
| Lip-sync (optional) | RunPod (LatentSync, abandoned) | LatentSync 1.5/1.6 local |

So **"100% local" is a matter of four stages** - LLM, image/video generation, phase-4 render and
vision-QA. The rest is already on-device.

## 2. Local model choices per stage

| Role | Recommended local model | License | VRAM (planning) | Note |
|---|---|---|---|---|
| Script + QA LLM | **Qwen3-30B-A3B** (MoE, 3.3B active) Q4_K_M | Apache-2.0 | ~19-21 GB | fits one 24 GB card; ~177 tok/s (4090). Smaller: Qwen3-14B, gpt-oss-20b |
| Own-voice TTS | **Qwen3-TTS 1.7B** | Apache-2.0 | ~4 GB | already used; 3 s voice clone; 0.6B variant ~2-4 GB |
| Image (panels / keyframes) | **FLUX.1-dev** (12B) | FLUX.1 non-commercial* | FP16 ~24 GB / FP8 ~12 GB / Q4 GGUF ~7 GB | *FLUX.1-**schnell** is Apache-2.0 for commercial use |
| Vision-QA | **Qwen2.5-VL 7B** | Apache-2.0 | Q4 ~6 GB / Q8 ~9 GB / FP16 ~17 GB | 32B Q4 ~21 GB if more quality is needed |
| Speech-to-text | **faster-whisper large-v3** | MIT | int8 ~3 GB / fp16 ~4-5 GB | turbo ~2-3 GB; already local |
| 3D video (optional b-roll) | **Wan 2.2 TI2V-5B** | Apache-2.0 | Q8 5.4 GB / Q4 3.4 GB (with offload) | ~9 min per 5 s @720p on a 4090 |
| Lip-sync | **LatentSync 1.5 / 1.6** | Apache-2.0 code / OpenRAIL++ weights | 1.5 ~8 GB / 1.6 ~18 GB | only if the rig route is dropped |
| Frame render | **Blender** Eevee / Cycles | GPL | GPU-bound | Eevee for video, Cycles for stills |

## 3. Hardware tiers

| Tier | GPU | CPU / RAM | Storage | What it handles |
|---|---|---|---|---|
| **Minimum** | 1x 12-16 GB (RTX 3060 12 GB / 4060 Ti 16 GB) | 8-core, 32 GB | 1 TB NVMe | every stage, one at a time; video only quantized and slow; FLUX FP8/Q4 |
| **Recommended** | 1x 24 GB (RTX 3090 / 4090) | 12-core, 64 GB | 2 TB NVMe | comfortable: LLM + FLUX FP8 + vision-QA + Blender render; short video clips |
| **Optimal** | 2x 24 GB or 1x 48 GB (RTX 6000 Ada / A6000) | 16-core, 128 GB | 2-4 TB NVMe | concurrent stages, 3D video in higher precision, batch episodes |

**Minimum requirement in one line:** a single **12-16 GB NVIDIA (CUDA) GPU, 32 GB RAM, ~1 TB NVMe**
runs the whole chain, one stage at a time. **24 GB is the comfortable target** (LLM + FLUX + QA +
render without juggling). Beyond that it is throughput, not capability.

## 4. Throughput & cost

- **Capex vs opex.** A 24 GB card plus a host (~2-2.5k EUR) buys the whole chain outright; the
  current RunPod path costs *cents per short* but is variable and needs egress. Local trades capex
  for zero marginal cost and full data control.
- **Power.** A 4090-class rig draws ~450 W under load - an episode render is minutes, so the energy
  per episode is small.
- **Per-episode time (estimate, 24 GB tier):** render (Eevee, minutes) + LLM script/QA (seconds) +
  FLUX keyframes (seconds each) + vision-QA (seconds per frame) + TTS + Whisper (seconds) →
  **an episode fully local in single-digit minutes** of GPU time, with no network round-trip.

## 5. The path - migrate one stage at a time

Each step is independent, so the hosted fallback stays until the local step is verified (the same
gate discipline as the pipeline itself):

1. **LLM local** - Ollama or llama.cpp + `qwen3:30b-a3b` (Q4). Script generation + the
   second-opinion/fact check.
2. **Vision-QA local** - Ollama + `qwen2.5vl:7b` (Q8). The four pixel checks (style/likeness,
   brands/text, safe zones, coherence).
3. **Image local** - ComfyUI + FLUX FP8 (16 GB) or Q4 GGUF (8-12 GB). Panels + keyframes.
4. **Render local** - Blender 4.5 on the local GPU (Eevee for video). Replaces phase 4.
5. **Optional** - Wan 2.2 TI2V-5B for generated b-roll; LatentSync 1.5 for lip-sync (if the mouth
   rig is not used).

TTS and Whisper are already local - no migration needed.

## 6. Honest limits

- **Video generation is the wall.** Comfortable local video needs **24 GB+**; on 12-16 GB it runs
  only quantized and slowly.
- **LatentSync 1.6 needs ~18 GB** - on a 12 GB card only 1.5 is realistic.
- **Our local ~4 GB card cannot do phase 4** cleanly, which is why RunPod remains the pragmatic
  choice until the GPU is upgraded.
- **Determinism** needs pinned weights + seeds, or "local" is just a different kind of drift.
- Figures are planning values, not measurements here; verify on the target card before committing
  hardware.

## Sources

Model cards and vendor/community VRAM figures used above:

- Wan 2.2 TI2V-5B VRAM & GPU fit - <https://localaimaster.com/blog/wan-vram-requirements-by-gpu>
- FLUX.1 dev VRAM by precision - <https://localaimaster.com/blog/flux-vram-requirements-by-gpu>
- Qwen3-TTS local setup & VRAM - <https://localaimaster.com/blog/qwen3-tts-local-setup>
- Qwen2.5-VL 7B/32B VRAM - <https://local-ai.net/models/qwen2-5-vl-7b>
- Qwen3-30B-A3B VRAM - <https://localmodel.run/model/qwen3-30b-a3b>
- faster-whisper large-v3 VRAM - <https://nexgpu.net/en/models/faster-whisper>
- LatentSync 1.5/1.6 VRAM - <https://cnaps.ai/blog/latentsync-1-6>

## Deutsch (Kurzfassung)

Der Aufbau ist heute **hybrid**: Blender-Szenenbau (Phase 1-3), der eigene Stimmen-Klon (TTS) und
die Whisper-Rückprüfung laufen **lokal**; nur der abgerechnete Render (Phase 4), die
Bildgenerierung und die Vision-QA laufen extern. **Vollständig lokal** betrifft also vier Stufen.

- **LLM (Skript + QA):** Qwen3-30B-A3B (MoE) Q4_K_M, ~19-21 GB VRAM → eine 24-GB-Karte.
- **TTS:** Qwen3-TTS 1.7B, ~4 GB (bereits lokal).
- **Bild:** FLUX.1-dev - FP8 ~12 GB / FP16 ~24 GB; (FLUX.1-**schnell** Apache-2.0).
- **Vision-QA:** Qwen2.5-VL 7B, Q4 ~6 GB / Q8 ~9 GB.
- **Whisper:** faster-whisper large-v3, int8 ~3 GB (bereits lokal).
- **3D-Video (optional):** Wan 2.2 TI2V-5B, Q8 5.4 GB / Q4 3.4 GB, ~9 min pro 5 s @720p (4090).
- **Lip-Sync:** LatentSync 1.5 ~8 GB / 1.6 ~18 GB.

**Mindestanforderung:** eine einzelne **12-16-GB-NVIDIA-GPU (CUDA), 32 GB RAM, ~1 TB NVMe** -
alle Stufen, aber nacheinander. **Komfortabel bei 24 GB**; darüber nur noch Durchsatz.

**Weg (stufenweise, Fallback bleibt bis verifiziert):** LLM → Vision-QA → Bild → lokaler Render →
optional Video/Lip-Sync. TTS und Whisper sind schon lokal.
