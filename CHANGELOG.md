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
