#!/usr/bin/env python3
"""Unit tests for the episode state machine (standard library only - unittest).

Run locally:
    python -m unittest discover -s examples -t examples -p 'test_*.py'

pytest also collects this file, but pytest is NOT required - the repo stays dependency-free
in CI by design.

The tests pin the *governance contract*: the sample state is valid, and every way of breaking
a rule (over-budget, retry overrun, phase out of order, auto-publish) is caught.
"""

from __future__ import annotations

import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from state_machine import (  # noqa: E402
    APPROVED,
    PHASE_ORDER,
    budget_violations,
    delivery_violations,
    load,
    phase_violations,
    release_allowed,
    retry_violations,
    script_approval_violations,
    validate,
)

SAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state.json")


class SampleStateTests(unittest.TestCase):
    def test_shipped_sample_is_valid(self) -> None:
        self.assertEqual(validate(load(SAMPLE)), [])

    def test_phase_order_is_complete(self) -> None:
        self.assertEqual(set(load(SAMPLE)["phases"]), set(PHASE_ORDER))


class BudgetBreakerTests(unittest.TestCase):
    def test_over_budget_is_flagged(self) -> None:
        state = load(SAMPLE)
        state["budget"]["spent_usd"] = state["budget"]["episode_cap_usd"] + 0.01
        self.assertTrue(budget_violations(state))

    def test_at_cap_is_ok(self) -> None:
        state = load(SAMPLE)
        state["budget"]["spent_usd"] = state["budget"]["episode_cap_usd"]
        self.assertEqual(budget_violations(state), [])


class RetryLimitTests(unittest.TestCase):
    def test_retry_overrun_is_flagged(self) -> None:
        state = load(SAMPLE)
        state["shots"][0]["scene"]["attempts"] = state["shots"][0]["scene"]["max_attempts"] + 1
        self.assertTrue(retry_violations(state))

    def test_within_limit_is_ok(self) -> None:
        state = load(SAMPLE)
        state["shots"][0]["scene"]["attempts"] = state["shots"][0]["scene"]["max_attempts"]
        self.assertEqual(retry_violations(state), [])


class PhaseOrderTests(unittest.TestCase):
    def test_later_phase_done_before_earlier_is_flagged(self) -> None:
        state = load(SAMPLE)
        state["phases"]["script"] = "open"
        state["phases"]["audio"] = "done"
        self.assertTrue(any("earlier phase" in v for v in phase_violations(state)))

    def test_unknown_phase_is_flagged(self) -> None:
        state = load(SAMPLE)
        state["phases"]["bogus"] = "open"
        self.assertTrue(any("unknown phase" in v for v in phase_violations(state)))


class ScriptApprovalTests(unittest.TestCase):
    def test_production_before_review_is_flagged(self) -> None:
        state = load(SAMPLE)
        state["phases"]["review"] = "open"
        state["phases"]["audio"] = "done"
        self.assertTrue(any("script review" in v for v in script_approval_violations(state)))
        self.assertTrue(any("script review" in v for v in validate(state)))

    def test_production_after_review_is_ok(self) -> None:
        state = load(SAMPLE)
        state["phases"]["review"] = "done"
        state["phases"]["audio"] = "done"
        self.assertEqual(script_approval_violations(state), [])


class ReleaseGovernanceTests(unittest.TestCase):
    def test_public_without_approval_is_flagged(self) -> None:
        state = load(SAMPLE)
        state["delivery"]["privacy_status"] = "public"
        state["delivery"]["human_approval"] = ""
        self.assertTrue(any("auto-publish" in v for v in delivery_violations(state)))
        self.assertFalse(release_allowed(state))

    def test_public_with_approval_is_allowed(self) -> None:
        state = load(SAMPLE)
        state["delivery"]["youtube_video_id"] = "vid123"
        state["delivery"]["privacy_status"] = "public"
        state["delivery"]["human_approval"] = APPROVED
        self.assertEqual([v for v in delivery_violations(state) if "auto-publish" in v], [])
        self.assertTrue(release_allowed(state))

    def test_uploaded_but_not_approved_is_not_released(self) -> None:
        state = load(SAMPLE)
        state["delivery"]["youtube_video_id"] = "vid123"
        state["delivery"]["privacy_status"] = "private"
        state["delivery"]["human_approval"] = ""
        self.assertFalse(release_allowed(state))

    def test_invalid_privacy_status_is_flagged(self) -> None:
        state = copy.deepcopy(load(SAMPLE))
        state["delivery"]["privacy_status"] = "unlisted"
        self.assertTrue(any("invalid privacy_status" in v for v in delivery_violations(state)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
