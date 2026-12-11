🌐 [English](README.md) · [Deutsch](README.de.md)

# Blender + RunPod workflow (3D line)

The 3D line builds the scene as **real geometry in Blender** — the earlier "generate keyframes
with an image model, animate with a video model" route was **abandoned** (2026-12-06) because the
figures drifted and colours shifted between shots. A deterministic Blender scene does not
invent anything.

![Blender render — protagonist, medium shot](<../assets/renders/blender-shot.gif>)

*Loop of a real Blender render (720×1280, 9:16) from the pipeline — the protagonist, warm
gold key light + petrol/cyan rim.*

## Four build phases — never one-shot

1. **Normalize.** Import the GLB, apply transforms, scale to real metres (character ≈ 1.75 m),
   put the origin at the feet, ground at Z = 0.
2. **Layout / blocking.** Place furniture and props by bounding box; collision-check before
   moving on.
3. **Posing & camera.** Poses come from rigged base poses (Mixamo/AccuRIG/A-Pose), not from
   guessed bone angles — an LLM guessing Euler/quaternion angles produces contorted arms.
4. **Light & shading.** Only once geometry and positions are final. This phase is where the
   gold/cyan channel palette is applied.

After phases 2 and 3 a **visual QA pass** (vision agent) renders a fast Eevee/Workbench view and
checks four categories: gravity (things resting on surfaces), clipping (limbs through furniture),
anatomy/rig (joints natural), proportions (props vs. body size). Only QA-clean stills are shown
to Frank.

Phases 1–3 and all QA renders run **locally at zero GPU cost**; only phase 4 (the final light +
render) goes to RunPod.

## Headless Blender — hard-won pitfalls

These are the failure modes that cost real time, recorded so they are not repeated:

- **`--python-exit-code 1` on every `blender -b` call.** Without it Blender exits 0 on a Python
  crash and the chain believes the render succeeded.
- **Pin the version (4.5 LTS).** Do not guess 3.x API names for Principled inputs / Eevee.
- **Pack textures before saving** (`bpy.ops.file.pack_all()`) — otherwise moving files yields
  pink "missing texture" faces.
- **GLB origins are often not at the mesh** — set the origin to geometry *before* camera
  tracking / animation, or the camera looks past the object.
- **The Tripo GLBs are static** (one mesh + one texture, no skeleton, no shape keys). Mouth
  movement has to be built: a parametric `jaw_open` shape key driven by the loudness envelope of
  the voice-over.
- **Face detail is texture-painted** in the raw assets — facial animation needs texture variants
  or real geometry (eyeballs, eyelids, a jaw segment). This is an open item.

## The mouth / lip-sync approach

Variant 2: only the "solution" shot and the "payoff" shot speak visibly; the other two run as
narration with voice-over. The jaw shape key is driven from the audio envelope — deliberately
*subtle* (matches the narrator register: the narrator stays off, the character only reacts in
short exclamations). Real cinematic lip-sync would need a real mouth rig; that is documented as
open work rather than claimed as done.

![Mouth key-shape: closed / closed / open](<../assets/renders/mouth-keyshapes.png>)

*Mouth shape key, driven from the audio envelope — closed, closed, open.*

## RunPod (phase 4)

- The pod runs Blender 4.5 headless behind a small transfer/run server; inputs (script + GLB +
  WAV) are uploaded, `run/run.sh` is started, the output MP4 is polled and downloaded, then the
  pod **terminates itself** — enforced as the last mandatory step.
- A network volume holds the models across runs, so the GPU is only paid for rendering minutes,
  not for downloads.
- Cost is cent-range per short; the runner carries a `--max-min` hard timeout that terminates the
  pod even on a hang.

## Proven

The pod runner has been executed end to end (setup ≈ 31–87 s, render, MP4 returned, pod
terminated, account empty afterwards). The loop below is that first clean pod output.

![Blender pod render](<../assets/renders/blender-pod-render.gif>)

*First clean render returned by the RunPod runner — real Blender output, not a description of one.*

## Open work (stated honestly)

- A thin per-episode driver that wires the 4 shots + audio segments automatically — the single-
  shot builder is done, the episode-level driver is in progress.
- Set placement (office desk set) calibrated to real metres in every scene.
- A real mouth rig for cinematic lip-sync (currently a subtle jaw shape key).
