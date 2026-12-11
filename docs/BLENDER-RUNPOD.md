🌐 [English](README.md) · [Deutsch](README.de.md)

# Blender + RunPod workflow (3D line)

The 3D line builds the scene as **real geometry in Blender** — the earlier "generate keyframes
with an image model, animate with a video model" route was **abandoned** (2026-12-06) because the
figures drifted and colours shifted between shots. A deterministic Blender scene does not
invent anything.

![Blender character close-up](<../assets/renders/blender-closeup.png>)

*A real Blender render of the stylized cast (720×1280) — subsurface skin, 4K base/normal maps,
warm key light + petrol/cyan rim.*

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

## Mouth / lip-sync — NOT solved yet (open, stated honestly)

This is the weak point of the 3D line, and it is not presented as working. The character assets
carry **no facial rig**, so mouth movement is built as an audio-driven `jaw_open` shape key. In
practice it **does not yet work cleanly**: the approach still leaves a visible artefact — a dark
spot on the chin from the mouth-interior region — so no lip-synced shot is shown here as a
finished example.

What it needs: a **real mouth rig** (a mouth cut into the mesh with an interior and rigged lips)
instead of a parametric shape key. Until that exists, the 3D shots stay narration-driven and the
character does **not** visibly speak. The earlier image-model + LatentSync lip-sync route was
abandoned (colour drift, composition shift) — see the note above.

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

## Cast (stylized assets — static, no facial rig)

Three characters, ~50k tris each, 4K base/normal maps, normalized height. They are **static**
(no skeleton, no shape keys), which is exactly why mouth animation has to be built (see above).

| Protagonist | Antagonist ("Hacker") | Side character |
|---|---|---|
| ![protagonist](<../assets/renders/cast-protagonist-front.png>) | ![antagonist](<../assets/renders/cast-antagonist-front.png>) | ![lisa](<../assets/renders/cast-lisa-front.png>) |

## Open work (stated honestly)

- A thin per-episode driver that wires the 4 shots + audio segments automatically — the single-
  shot builder is done, the episode-level driver is in progress.
- Set placement (office desk set) calibrated to real metres in every scene.
- A real mouth rig for cinematic lip-sync (currently a subtle jaw shape key).
