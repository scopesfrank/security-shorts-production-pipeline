# Examples - sanitized excerpts

These files illustrate the **mechanics** of the pipeline. They are deliberately **excerpts, not
the live tooling**: operator paths, the channel identifier and any environment-specific data have
been replaced with placeholders. No credentials, session data or model artefacts appear anywhere.

| File | Shows |
|---|---|
| `state.json` | the per-episode resumable state machine (build phases, gates, retry/budget limits) |
| `api_upload_excerpt.py` | the OAuth client + the private-first API upload sequence, condensed |

Nothing here can be run as-is against a live channel - that is intentional.
