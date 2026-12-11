🌐 Case study: [EN](../README.md) · [DE](../README.de.md)

# Governance - automation with bounded authority

The design question this project answers is not "how much can we automate?" but **"how much
authority should the automation have?"** The answer is baked into the architecture: heavy
automation, deterministic verification, and a human who holds the release key.

![Automation with bounded authority](diagrams/governance.svg)

## The three authority levels

| Level | Scope | Enforced by |
|---|---|---|
| **Fully automatic** | topic intake, script, voice-over, scene generation, render, assembly, metadata | the pipeline itself |
| **Deterministic checks** | schema, duration/word count, loudness, vision-QA, retry limits, budget breaker | code with a hard pass/fail |
| **Human decides** | script approval (before production), release / go-public (after upload), final tone, flagging a take for re-render | a deliberate human action |

The middle row is the important one: the checks are **not** the same model that produced the
output. A separate call gets only the artefact plus the checklist and must return
`status: pass|fail` with concrete fix instructions - and images are passed in as an argument, not
loaded into the checker's own context, so the checker cannot be talked into approving its own
homework.

## Fail-closed, not fail-open

- **Invalid package → no render.** The script JSON is schema-validated before anything costs GPU
  time.
- **Failed gate → abort or quarantine.** After the hard retry limits (2× keyframe, 1× clip) the
  job stops cleanly and the shot lands in a quarantine list with a report - it does not loop and
  burn GPU.
- **Budget exceeded → stop.** A per-episode cap and a daily/weekly breaker are hard circuit
  breakers in the state file.
- **Unverified upload → non-zero exit.** The uploader only reports success after reading back
  the actual visibility and AI flags.

## The human-in-the-loop is a governance decision, not a limitation

There are **two deliberate human stops per episode**, both tracked in the state machine:

1. **Script approval (before production).** Once the script package passes its automated gates
   (second-opinion + fact + language), it goes to a human for review. Production does **not**
   start until it is released (`review` phase → ready).
2. **Release approval (after upload).** The finished short is uploaded **private**, and a human
   releases it to the public. Nothing is auto-published (`ready_for_approval` → released).

Everything between the two stops runs unattended. This is the same *bounded authority* pattern
used elsewhere in this portfolio (governance gates around autonomous agents, fail-closed release
gates) applied to media production:

- the machine does the labour;
- deterministic code does the checking;
- the human does the judging - at the two points that matter.

## Disclosure as versioned policy

The AI-transparency label and the platform disclosure are not settings a person has to remember
- they live in the upload template and are verified per episode (see
[COMPLIANCE.md](COMPLIANCE.md)). Policy that is only written down drifts; policy that is enforced
by the runner does not.

## Honest limits

- The 3D line's per-episode automation is not complete - the single-shot builder is done, the
  episode-level driver is in progress.
- The in-content autoplay disclosure is recommended but not yet shipped.
- Face/lip-sync realism needs a real mouth rig; the current jaw shape key is deliberately subtle.

These limits are documented next to the things that work, because a case study that hides its
own gaps is not evidence.
