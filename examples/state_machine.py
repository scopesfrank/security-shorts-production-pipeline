#!/usr/bin/env python3
"""Runnable miniature of the episode state machine (standard library only).

`state.json` in this folder is a sample snapshot of one episode. This module turns the
governance *contract* the pipeline enforces in code into something you can actually run
and test - so the repo "demonstrates", not just "documents":

  * canonical phase order - a later phase may not be `done` while an earlier one is not,
  * script approval - no production phase runs before the `review` phase is `done`,
  * budget circuit-breaker - `spent_usd` must not exceed the per-episode cap,
  * retry limits - per-stage `attempts` must not exceed the stage maximum,
  * "nothing is ever auto-published" - a *public* video requires explicit human approval.

It is an illustration, not the live tooling: the real orchestrator is larger and drives
Blender / RunPod / TTS; this file captures only the invariants it must never break.

Run it:   python examples/state_machine.py examples/state.json
Test it:  python -m unittest discover -s examples -t examples -p 'test_*.py'
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any

# The stages an episode moves through, in order (see state.json -> "phases").
PHASE_ORDER: tuple[str, ...] = (
    "script",
    "review",
    "audio",
    "scene",
    "qa_render",
    "pod_render",
    "assemble",
    "ready_for_approval",
)

PHASE_STATES = {"open", "running", "done", "blocked", "quarantined"}
PRIVACY_STATES = {"private", "public"}
APPROVED = "approved"


def load(path: str) -> dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def phase_violations(state: dict[str, Any]) -> list[str]:
    """A later phase must not be `done` while an earlier phase is still open."""
    out: list[str] = []
    phases = state.get("phases", {})
    if not isinstance(phases, dict):
        return ["phases must be an object"]

    for name in phases:
        if name not in PHASE_ORDER:
            out.append(f"unknown phase: {name!r}")

    earlier_open = False
    for name in PHASE_ORDER:
        st = phases.get(name)
        if st is None:
            continue
        if st not in PHASE_STATES:
            out.append(f"invalid phase state for {name!r}: {st!r}")
        if st != "done":
            earlier_open = True
        elif earlier_open:
            out.append(f"phase {name!r} is 'done' but an earlier phase is not")
    return out


def script_approval_violations(state: dict[str, Any]) -> list[str]:
    """Production phases require the earlier `review` phase (script approval) to be done."""
    out: list[str] = []
    phases = state.get("phases", {})
    production = PHASE_ORDER[PHASE_ORDER.index("review") + 1:]
    for name in production:
        st = phases.get(name)
        if st in {"running", "done", "blocked", "quarantined"} and phases.get("review") != "done":
            out.append(f"phase {name!r} active while script review is not done")
    return out


def budget_violations(state: dict[str, Any]) -> list[str]:
    budget = state.get("budget", {})
    spent = budget.get("spent_usd", 0.0)
    cap = budget.get("episode_cap_usd", 0.0)
    if spent > cap:
        return [f"budget exceeded: spent {spent} > cap {cap}"]
    return []


def retry_violations(state: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for shot in state.get("shots", []):
        shot_id = shot.get("shot_id", "?")
        for stage in ("scene", "pod_render"):
            stage_state = shot.get(stage, {})
            attempts = stage_state.get("attempts", 0)
            maximum = stage_state.get("max_attempts", 0)
            if attempts > maximum:
                out.append(f"{shot_id}:{stage} attempts {attempts} > max {maximum}")
    return out


def delivery_violations(state: dict[str, Any]) -> list[str]:
    """The release invariant: a public video requires explicit human approval."""
    out: list[str] = []
    delivery = state.get("delivery", {})
    privacy = delivery.get("privacy_status")
    approval = delivery.get("human_approval", "")
    if privacy is not None and privacy not in PRIVACY_STATES:
        out.append(f"delivery: invalid privacy_status {privacy!r}")
    if privacy == "public" and approval != APPROVED:
        out.append("auto-publish: privacy is 'public' without human approval")
    return out


def validate(state: dict[str, Any]) -> list[str]:
    """Return every violation of the state machine's safety contract (empty = valid)."""
    return (
        phase_violations(state)
        + script_approval_violations(state)
        + budget_violations(state)
        + retry_violations(state)
        + delivery_violations(state)
    )


def release_allowed(state: dict[str, Any]) -> bool:
    """True only when a finished, uploaded video may be flipped public (human click)."""
    delivery = state.get("delivery", {})
    return (
        bool(delivery.get("youtube_video_id"))
        and delivery.get("human_approval") == APPROVED
        and not delivery_violations(state)
    )


def main(argv: list[str]) -> int:
    default = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state.json")
    path = argv[1] if len(argv) > 1 else default
    state = load(path)
    problems = validate(state)
    if problems:
        print(f"state machine INVALID ({len(problems)} violation(s)):")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("state machine valid: phases ordered, script approval ok, budget ok, retries ok, delivery governance ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
