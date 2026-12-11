# Examples - sanitized excerpts

These files illustrate the **mechanics** of the pipeline. They are deliberately **excerpts, not
the live tooling**: operator paths, the channel identifier and any environment-specific data have
been replaced with placeholders. No credentials, session data or model artefacts appear anywhere.

| File | Shows |
|---|---|
| `state.json` | a sample snapshot of the per-episode resumable state machine (build phases, gates, retry/budget limits) |
| `state_machine.py` | runnable validation of that state machine's contract - phase order, budget breaker, retry limits, release governance (stdlib only) |
| `test_state_machine.py` | unit tests for `state_machine.py` |
| `api_upload_excerpt.py` | the OAuth client + the private-first API upload sequence, condensed |
| `test_upload_excerpt.py` | unit tests for the safety contract (`build_body`) - stdlib `unittest`, no test dependency |
| `requirements.txt` | the three dependencies `api_upload_excerpt.py` needs |

Dependencies: `python -m pip install -r examples/requirements.txt`.
Tests (stdlib, no pytest needed): `python -m unittest discover -s examples -t examples -p 'test_*.py'`.
State machine: `python examples/state_machine.py examples/state.json` (exit 0 = contract holds).

Nothing here can be run as-is against a live channel - that is intentional.
