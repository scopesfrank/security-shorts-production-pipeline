🌐 [English](README.md) · [Deutsch](README.de.md)

# security-shorts-production-pipeline

[![docs-ci](https://github.com/scopesfrank/security-shorts-production-pipeline/actions/workflows/docs-ci.yml/badge.svg)](https://github.com/scopesfrank/security-shorts-production-pipeline/actions/workflows/docs-ci.yml)

> **Status: sanitized case study of a live production system.** The pipeline runs in production; this
> repository is a **sanitized snapshot** - architecture, gates and method, plus example artefacts. It
> is **not the full production code**, data or credentials - see [SECURITY.md](SECURITY.md).

A technical case study of an **automated short-video production system** with built-in
**governance and two deliberate human checkpoints**. Not a content channel - the pipeline behind one.

The channel itself is the proof of concept: [Frank Scopes on YouTube](https://www.youtube.com/channel/UCJNamCLkcXF6uTaJfUu63yA)
(IT-security / fraud-prevention, *"security must never be boring"*). It runs **two segments**:

- **9:16 Shorts** - the live line (2D comic look): **60+ episodes online and public**
  (as of December 2026; see the channel linked above), planned to **170**.
- **16:9 videos** - the stylized **3D-CGI** line (**alpha**): the same topics in a different look
  and for a different target audience, also planned to **170**.

This repository documents and demonstrates the **system** that produces them.

> **Focus of this repo is the engineering:** two parallel production lines (2D comic / 3D-CGI),
> a Blender/RunPod render path, a YouTube Data API v3 upload runner, deterministic QA gates, and
> EU-AI-Act transparency - operated with two deliberate human checkpoints per episode.

## The problem

Producing short security-education videos with max 45 s length at a steady cadence by hand
does not scale, and
fully automated generation without checks is worse than useless - a video model will happily
render six fingers, a foreign logo, garbled text or a data-drifted character. The goal was a
pipeline that is **fast and automatic where it is safe to be, deterministic where it checks, and
human where it decides**.

## Architecture - two production lines, one governance model

![Two production lines, one governance model](docs/diagrams/architecture.svg)

- **9:16 line - 2D comic look (narrated, no lip-sync).** Live and complete: **60+ episodes
  online and public** (as of December 2026), planned to **170**. Built with an image model + ffmpeg, narrated by the
  owner's **own voice clone**.
- **16:9 line - stylized 3D-CGI (lip-sync planned).** Still **alpha**. Real Blender scenes rendered on
  RunPod, the same topics in a new look for a different target audience; also planned to **170**.
  Its rendered videos will land in the channel's **16:9 segment**.

Both share the **same concept rules, the same read-only reference sheets, and the same uploader**
- so the guardrails cannot drift apart between lines, while the build paths stay independent.

**Two human checkpoints per episode - in both lines:** the script is approved by a human
**before** production starts, and the finished video is released by a human **after** the private
upload. Details in [GOVERNANCE.md](docs/GOVERNANCE.md).
Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Pipeline & gates

![Per-episode pipeline](docs/diagrams/pipeline.svg)

Five build stages (script JSON → voice-over → Blender scene → RunPod render → assembly) with
**hard gates between them**, and a resumable `state.json` per episode so a crash resumes at the
failed stage instead of re-paying for finished work. Retry limits and a budget breaker are baked
into the state. Details: [docs/PIPELINE.md](docs/PIPELINE.md).

The 3D line builds the scene as **real geometry in Blender** - four phases
(normalize → layout → posing → light), phases 1–3 and all QA renders local at zero GPU cost,
only the final render on a metered pod. Details: [docs/BLENDER-RUNPOD.md](docs/BLENDER-RUNPOD.md).

### Real output - one example per line

<table>
<tr>
<td align="center" width="50%"><img src="assets/renders/comic-panel-ep01-phishing.png" width="280" alt="2D comic panel"></td>
<td align="center" width="50%"><img src="assets/renders/blender-render.png" width="280" alt="3D Blender render"></td>
</tr>
<tr>
<td align="center"><b>2D comic line - (final)</b></td>
<td align="center"><b>3D-CGI line - (alpha)</b></td>
</tr>
</table>

*Left: real 2D output - a comic panel from the panel pipeline (1080×1920).*
*Right: real 3D output (alpha) - a 720×1280 Blender render returned by the pod runner. These alpha test renders are still 9:16; the segment's target format is 16:9.*

## Where it runs: local, pod, or hosted

The pipeline is **modular**: every stage has a defined artefact and its own gate, so it runs
**local, on a pod, or against a hosted API** behind the same interface. "Does it run locally?" is
therefore a **per-stage** choice, not a yes/no - and it goes **fully local** once the hardware fits
([docs/LOCAL-ONLY.md](docs/LOCAL-ONLY.md) · [DE](docs/LOCAL-ONLY.de.md)).

![Deployment topologies](docs/diagrams/topologies.svg)

Fully local means **four stages** move on-device (script LLM, image generation, phase-4 render,
vision-QA); the own-voice TTS, the Blender build and the Whisper re-check already run locally.

## Automation level - bounded authority

![Automation with bounded authority](docs/diagrams/governance.svg)

- **Fully automatic:** topic intake, script, voice-over, scene generation, render, assembly,
  metadata.
- **Deterministic checks (code):** schema validation, shot count / duration / word count,
  −14 LUFS loudness, retry limits, budget circuit-breaker, and an uploader that verifies the
  result before reporting success. The vision-QA is a *probabilistic* reviewer (pinned model +
  fixed checklist) behind a *deterministic* gate: hard pass/fail, limits and quarantine.
- **Human decides:** **script approval before production**, release / go-public after upload,
  final tone, flagging a take for re-render.
  **Nothing is ever auto-published.** Details: [docs/GOVERNANCE.md](docs/GOVERNANCE.md).

## Upload automation - YouTube Data API v3, private-first

![Upload sequence](docs/diagrams/upload-sequence.svg)

`api_upload_one.py` (the production runner - not part of this snapshot) delivers each episode over the **official YouTube Data API v3** (OAuth 2.0,
`videos.insert`): one upload per job, strictly sequential, and **verified by reading the row back**
- it exits non-zero unless visibility = private *and* the AI-disclosure is set. All safety flags
are written explicitly (`privacyStatus=private`, `selfDeclaredMadeForKids=false`,
`containsSyntheticMedia=true`). Details: [docs/UPLOAD-AUTOMATION.md](docs/UPLOAD-AUTOMATION.md)
· sanitized excerpt: [`examples/api_upload_excerpt.py`](examples/api_upload_excerpt.py).

> **On YouTube's Terms:** the upload uses the platform's **own sanctioned path** - the YouTube
> Data API v3 with the channel owner's explicit OAuth consent - not UI automation. The AI
> disclosure (`status.containsSyntheticMedia`) is set through the API, so the runner never has to
> drive the Studio UI. Rationale in [docs/UPLOAD-AUTOMATION.md](docs/UPLOAD-AUTOMATION.md).

## Voice-clone governance

The narrator is a clone of the **channel owner's own voice**, used in **both production lines**
(Line A panel voice-over and Line B planned lip-sync voice-over) - no third party's voice is imitated,
consent is inherent. **No raw voice data and no clone model weights are published**: a voice
embedding is biometric-adjacent and is kept out of this repository entirely. Only the *method* is
documented. Details: [docs/COMPLIANCE.md](docs/COMPLIANCE.md).

## QA & compliance

The checks below run **automatically between the stages, in both lines**. The **gate** is
deterministic code with a hard pass/fail (a failure re-rolls, max 2×, then aborts or quarantines the
shot). One check inside it is *not* deterministic - the **style & likeness** reviewer is a
probabilistic vision-LLM (pinned model + fixed checklist), so its verdict is a **scored** check
behind a fixed threshold, not a hard rule; the gate around it stays deterministic:

![Automated QA & compliance - the four check families](docs/diagrams/qa-checks.svg)

- **Style & likeness (Stiltreue):** vision-LLM vs. reference sheets - character / style drift,
  palette (petrol + gold); stylized look, no real-person or brand likeness.
- **Rights & text (Markenrechte):** no third-party logos / trademarks, no real card numbers, no
  garbled text; reserved example domains only (`.example`, `.test`).
- **Media QA:** word count & timing, Whisper transcript vs. script (anglicisms), loudness −14 LUFS
  + ducking, safe zones.
- **Compliance (EU AI Act Art. 50 (4)/(5)):** synthetic content is disclosed as AI-generated to
  viewers and to the platform; YouTube "altered/synthetic" flag and "not made for kids" are set per
  episode and verified by the uploader. **Not high-risk** - no Art. 6 classification applies.
- **Process guards:** schema validation (`validate_paket.py`), retry limits (2× render / 1×
  final render), budget circuit-breaker, topic memory (anti-repetition), deterministic logging.

## Operations & impact

- **Two segments, 170 episodes planned for each:** the **9:16 Shorts** line (2D comic look -
  live, **60+ episodes online and public** as of December 2026) and the **16:9 videos** line
  (stylized 3D-CGI - **alpha**, same topics, different look, different target audience).
- **Private-first, human-gated delivery.** Every episode is uploaded **private**, with the
  AI-disclosure label set and "not made for kids"; going public is an explicit release step.
  **One upload per job, strictly sequential**, and the delivery step reports success **only after
  read-back verification** (visibility *and* the AI label confirmed).
- **Fail-safe by design:** a failed check or a crash leaves the episode private, never
  half-published.

## Repository layout

```
README.md / README.de.md   this case study (EN / DE)
docs/
  ARCHITECTURE.md          two production lines, shared governance
  PIPELINE.md              5 build stages, gates, resumable state
  BLENDER-RUNPOD.md        the 3D build & render workflow
  UPLOAD-AUTOMATION.md     YouTube Data API v3 upload runner
  COMPLIANCE.md            EU AI Act, YouTube disclosure, voice-clone governance
  GOVERNANCE.md            automation with bounded authority
  LOCAL-ONLY.md            fully local setup: models, hardware, migration path (EN + .de)
  diagrams/*.svg           architecture diagrams
assets/renders/            real pipeline output (renders)
examples/                  sanitized excerpts (state machine, uploader)
```

## Honest limits

Stated next to what works, because a case study that hides its gaps is not evidence:

- The **3D line is alpha.** Its per-episode automation is not complete (the single-shot builder is
  done, the episode-level driver is in progress) and it will land in the dedicated **16:9** segment.
- **In-content autoplay disclosure** is recommended but not yet shipped (platform-level label is).
- **Lip-sync does not work yet.** The audio-driven mouth shape key still produces artefacts (a
  dark spot on the chin), so no lip-synced shot is shown as a finished example; the target is a
  real mouth rig. The 3D shots stay narration-driven until then.
- This repo is a **sanitized snapshot** - it does not contain the original private commit history.

## Development & provenance

This system was initially developed in an isolated local environment for security reasons. This
public repository starts with a sanitized snapshot: environment-specific data, operator paths and
session data were removed before publication (the public channel is linked intentionally - it is
the proof of concept). All secrets and credentials are removed; see [SECURITY.md](SECURITY.md). Future development is done
incrementally here.

**Evidence over claims:** what counts is what actually runs - the pipeline output shown above is
real, and the limits are documented alongside it.

## License

MIT - see [LICENSE](LICENSE). © 2026 Frank Scotti
