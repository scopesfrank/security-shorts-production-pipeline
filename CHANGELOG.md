# Changelog

All notable changes to this repository (the case-study documentation) are recorded here.
Format loosely follows [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Changed
- **Upload path moved to the official YouTube Data API v3.** The runner now uses OAuth 2.0 and
  `videos.insert` (explicit `privacyStatus=private`, `selfDeclaredMadeForKids=false`,
  `containsSyntheticMedia=true`, no paid placement) instead of driving the Studio UI over CDP.
  `docs/UPLOAD-AUTOMATION.md`, the READMEs and the upload-sequence / topologies diagrams were
  updated; the sanitized excerpt is now `examples/api_upload_excerpt.py`.

### Fixed
- **Documentation consistency pass.** Removed the abandoned keyframe/video-model gates from
  `PIPELINE.md`, `README.md`/`README.de.md` and the diagrams; the 3D line's build chain is now
  `script → review → audio → scene → qa_render → pod_render → assemble → ready_for_approval`
  (four Blender QA categories: gravity, clipping, rig, proportions). Retry limits stated once
  (2× render, 1× final render). Line B relabelled "lip-sync planned" (it is not working yet).
  Length (max 45 s), format (Line A 9:16 / Line B 16:9), stage count (5) and TTS placement
  (local) unified. Credential wording fixed (`SECURITY.md`, `COMPLIANCE.md`) - the refresh token
  lives locally outside the repo, it is not "none by design". `UPLOAD-AUTOMATION.md` no longer
  implies `containsSyntheticMedia` is new (it exists since 2024-10-30; the 2026-11-02 private-lock
  reversal is the reason for the API move). Repo layout "key-shape, GIFs" corrected; German
  umlauts restored in the SVGs; `examples/state.json` uses English keys.
- **Upload excerpt hardened.** `examples/api_upload_excerpt.py` now runs the OAuth consent
  flow on a first run (no `token.json` yet), uses explicit non-zero exits instead of `assert`
  (stripped under `python -O`), and checks the AI-disclosure flag strictly (`is True`).

### Added
- English + German case-study README.
- `docs/ARCHITECTURE.md` - two production lines, shared governance.
- `docs/PIPELINE.md` - 5 build stages, gates, resumable state machine.
- `docs/BLENDER-RUNPOD.md` - 3D build & render workflow, headless pitfalls, honest limits.
- `docs/UPLOAD-AUTOMATION.md` - YouTube Data API v3 upload runner, private-first.
- `docs/COMPLIANCE.md` - EU AI Act Art. 50, YouTube disclosure, voice-clone governance.
- `docs/GOVERNANCE.md` - automation with bounded authority.
- Architecture diagrams (`docs/diagrams/*.svg`).
- Real pipeline output (`assets/renders/`) and sanitized excerpts (`examples/`).
- `SECURITY.md`, `LICENSE` (MIT), `.gitignore`.
