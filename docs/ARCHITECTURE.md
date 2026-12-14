🌐 Case study: [EN](../README.md) · [DE](../README.de.md)

# Architecture

The production system is deliberately split into **two independent lines** that map to the
channel's **two segments** (9:16 Shorts / 16:9 videos) and share one concept, one rule set and
one uploader - but not a code path. This is what lets the live 9:16 library keep growing while the
new 16:9 3D line is built from scratch.

![Two production lines, one governance model](diagrams/architecture.svg)

## Line A - 2D comic look, 9:16 (narrated, no lip-sync) - live

The live **9:16 segment**. Episodes are built in a comic / graphic-novel style with burnt-in
subtitles and a narrator voice-over - the narrator is the **owner's own voice clone**, but there
is no on-screen lip-sync (the characters do not visibly speak). **60+ episodes are online and
public** (as of December 2026), planned to **170**. Recent episodes use **6 panels + an end card** (earlier ones used a
7-beat format). It is a **finished, repeatable pipeline**:

| Stage | Tooling | Output |
|---|---|---|
| Script package | LLM, de-duplicated against the topic memory | title, punchline, shot list |
| Panels | image model from fixed reference sheets | 6 panels + end card, 9:16 |
| Voice-over | **own-voice clone** (Voicebox) + timing fit measured against the audio | narration per panel |
| Assembly | ffmpeg - concat, subtitles, loudness | short video (< 1 min) |
| Delivery | `api_upload_one.py` (private-first) | private short on YouTube |

This is the **live 9:16 segment**: **60+ episodes online and public** (as of December 2026), planned to **170**.
Delivery is private-first (upload), and the public release is a second, explicit human checkpoint.

## Line B - stylized 3D-CGI, 16:9 (lip-sync planned) - alpha

The new production, still **alpha**. Same channel rules, real Blender scenes, never
photorealistic, never 2D/anime. It will land in the channel's **16:9 segment** with the same
topics in a different look and for a different target audience, also planned to **170**. This is
the line this repository's 3D documentation describes.

| Stage | Tooling | Where |
|---|---|---|
| Script JSON | master prompt → exactly 4 shots, 55–65 words | local |
| Voice-over | own-voice clone TTS (Qwen3-TTS) | local |
| Scene build | Blender 4.5 LTS, 4 build phases | local (phases 1–3 + QA) |
| Render | Blender headless on a metered GPU | RunPod (phase 4) |
| Assembly | `assemble_episode.py` - 4 clips + VO + punchline, −14 LUFS | local |
| Delivery | `api_upload_one.py` | local |

See [PIPELINE.md](PIPELINE.md) and [BLENDER-RUNPOD.md](BLENDER-RUNPOD.md) for the details.

## What both lines share

- **Concept & rules:** short videos (max 45 s) in the channel's two segments (9:16 Shorts,
  16:9 videos); the villain is always "Hacker", the victim has no name (the viewer *is* the
  victim), message *"security must never be boring"*.
- **The narrator is the owner's own voice clone - in both lines.** Line A uses it for the panel
  voice-over, Line B for the planned lip-sync voice-over. No third party's voice is used.
- **Palette:** petrol/cyan = danger, gold/amber = protection - fixed, not per-episode choice.
- **Read-only references:** character bible, prop catalogue, BSI fact base, legal disclaimer
  and the master production prompt are read by the agent, never written to.
- **Living project memory:** an episode DB (topic, punchline, metaphor, title) that prevents
  re-telling the same story, plus a pronunciation dictionary for TTS pitfalls.
- **The uploader - one code path, one security posture** ([UPLOAD-AUTOMATION.md](UPLOAD-AUTOMATION.md)).
- **Two human checkpoints per episode** - script approval **before** production, release approval
  **after** the private upload ([GOVERNANCE.md](GOVERNANCE.md)).

## Design decisions (and why)

- **Deterministic code around a non-deterministic core.** The creative steps (LLM, image/video
  models) are probabilistic; everything that *checks* their output is deterministic code with a
  hard pass/fail. See [PIPELINE.md](PIPELINE.md) (gates) and [GOVERNANCE.md](GOVERNANCE.md).
- **Separate lines, shared governance.** Two pipelines would drift into two safety levels if
  they shared nothing; sharing the *rules, references and uploader* keeps the guardrails
  identical while the build paths stay independent.
- **Files as the state.** Every episode carries its own `state.json`; a crash resumes at the
  failed stage instead of re-paying for finished work. Explicitly *not* an in-memory agent
  state that dies with the session.
