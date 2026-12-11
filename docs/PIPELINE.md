🌐 [English](../README.md) · [Deutsch](../README.de.md)

# Pipeline & gates

From an IT-security topic to a released short: five build stages, hard gates between them,
two human checkpoints, and a resumable state file per episode.

![Per-episode pipeline](diagrams/pipeline.svg)

## The 5 build stages (3D line)

1. **Script + JSON.** A master production prompt turns a topic into a validated package:
   title, punchline ("Merksatz"), three overlay bullets, a 55–65 word voice-over, and exactly
   **4 shots**. Structure is fixed by a JSON schema (`validate_paket.py`); an invalid package
   never reaches a render.
2. **Voice-over first.** The narration is generated *before* any image, so the exact second
   boundaries of every section are known and the video is cut to the audio - not the other way
   round. Narrator voice = **own-voice clone** (see [COMPLIANCE.md](COMPLIANCE.md)).
3. **Blender scene.** The scene is built in Blender, not generated as a flat image. Four
   phases - normalize → layout → posing/camera → light/render (details in
   [BLENDER-RUNPOD.md](BLENDER-RUNPOD.md)).
4. **Render.** Frame rendering runs on a metered RunPod GPU; the runner uploads inputs, renders,
   pulls the MP4 back and **terminates the pod** as a mandatory last step.
5. **Assembly.** `assemble_episode.py` concatenates the 4 clips to the voice-over timings,
   drops in the punchline (gold on black, lower safe zone) and normalizes to **−14 LUFS**.

## Gates - code, not good intentions

A perfect script does not protect against an image model rendering six fingers, a foreign logo
or garbled text. So the checks are separate, isolated steps that return a hard `pass` or `fail`
plus concrete correction instructions:

![Automated QA & compliance - the four check families](diagrams/qa-checks.svg)

| Stage | Gate | Typical defect | Automatic reaction |
|---|---|---|---|
| Script & facts | second-opinion + fact + language review | outdated tip, panic tone, >65 words, topic seen before | up to 2 correction loops, then abort |
| **Script approval** | **human** (Frank) | off tone, weak punchline, wrong framing | script released → production starts (else back to script) |
| Voice-over | Whisper transcription + loudness check | mispronounced anglicism, <24 s or >32 s | apply pronunciation dict., regenerate once |
| Keyframes | vision-QA vs. reference sheets | brand logo, text artefacts, character drift, blocked safe zones | re-roll only the affected keyframe, max 2× |
| Video clips | vision-QA on start/mid/end frame | face melts, hands morph, wrong motion | one re-render at lower motion, else quarantine |
| Release (after upload) | **human** (Frank) | tone slip, restless timing, bad thumbnail | private-first upload + approval click |

**Architecture principle:** automate ~98% of the work, but never blind auto-publish. There are
**two human checkpoints**: the script is approved **before** production, and the finished short is
uploaded **private** and released by a deliberate human action **after** the upload.

## Resumable state machine

Each episode owns `episodes/ep_XXX/state.json`:

```
script → review ★ → audio → keyframes → video → cut → ready_for_approval ★
```

★ = human checkpoint: script approval at `review`, release approval at `ready_for_approval`.

Every stage records its status, the artefact path, the seed and the attempt count, plus a
per-episode budget cap (`episode_cap_usd`). If a run dies at shot 3, the next run resumes at
shot 3 - it does **not** re-pay for the script, the audio, or shots 1–2. The budget cap is a
hard circuit-breaker in the state, not a wish in a prompt.

## Cost & runaway protection

- Hard retry limits: **2** automatic retries per keyframe, **1** per video clip.
- A hard job timeout per RunPod run, plus a daily/weekly budget breaker.
- Deterministic logging (script version, prompt JSON, seed, cost, review verdict) so a single
  broken shot can be re-rendered without restarting the episode.
- Idle auto-shutdown on pods; only **one** pod job at a time.
