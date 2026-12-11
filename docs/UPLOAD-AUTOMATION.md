🌐 [English](../README.md) · [Deutsch](../README.de.md)

# Upload automation - Chrome-CDP, private-first

A deterministic YouTube-Studio upload runner: **one** Python file (standard library only) that
talks directly to an already-running, already-logged-in Chrome/Edge over the Chrome DevTools
Protocol (CDP) on `localhost:<port>`. No browser-automation framework, no screenshotting, no
base64, no binary content in arguments.

![Upload sequence](diagrams/upload-sequence.svg)

## Why CDP and not the YouTube Data API

- **Studio settings that the API does not cover.** The AI-disclosure ("altered or synthetic
  content") toggle and some audience settings live in the Studio UI; driving the real UI keeps
  behaviour identical to what a human would set.
- **One security posture.** The runner *reuses the operator's already-authenticated session*
  (the browser is already logged in). No credentials, tokens or cookies are stored, passed or
  logged by the script - there is nothing to leak because the script holds no secret.
- **Verifiable, not fire-and-forget.** Because it drives the real UI, it can read back the list
  row and confirm the result.

## On YouTube's Terms (stated openly)

Driving the YouTube Studio UI is a **grey area** in YouTube's Terms of Service, which restrict
automated access. This project does not hide that - it states the rationale:

- It runs against the **channel owner's own, already-logged-in browser** (the owner *is* the
  account holder), never a third party's session.
- **One upload per job**, strictly sequential - not an unattended mass-publisher.
- **Private-first**: the runner only ever produces a *private* video; the public release is a
  separate, deliberate human click.
- The channel is a **non-monetized demonstration** - the pipeline is the subject, not revenue.
- The alternative (the YouTube Data API) does not cover the AI-disclosure toggle, so the real UI is
  the only place to set it deterministically.

This is a deliberate, bounded choice for a personal, non-commercial demonstration channel - it is
**not** a claim that the practice is uncontroversial.

## The run, step by step

1. Open the Shorts studio page; recover from a stale `beforeunload` dialog if one blocks.
2. Click **Create → Upload video** (the button lives in a closed shadow-DOM, so the helper walks
   `shadowRoot` recursively).
3. Put the finished MP4 into the hidden file input `input[name=Filedata]` - no click required.
4. Write title + description from the metadata JSON into the light-DOM `#textbox` contenteditable.
5. Set the audience radio to **"not made for kids"**.
6. **Set visibility = PRIVATE.** This step is the critical one: without selecting the private
   radio, Studio saves only a *draft* - not a saved private video.
7. **Save** (never "Publish") and wait for "all changes saved".
8. Set the **AI-disclosure** flag to "yes" on the edit page, then save.
9. **Verify** against the studio list: the row must read `Visibility = Private`, `date = today`,
   correct title, and the AI state must be confirmed. The script exits `0` **only** when private
   and AI-labelled are both verified.

## Properties of the runner

- **Idempotent.** If the metadata DB already holds a video id for the episode, it is not
  uploaded again - only the AI label and visibility are checked / corrected.
- **Strictly sequential.** One upload per job, no parallel tabs, no tab hopping - Studio is a
  SPA and parallel state is a race condition.
- **Fail-safe.** Always private-first; nothing is ever auto-published. `--probe` shows state
  without writing; `--verify` only re-checks visibility and the AI flag.
- **Self-verifying.** A successful tool call is not a successful upload: the runner reads back
  the actual row before it reports success.

Sanitized excerpts of the CDP client and the step sequence are in [`../examples/`](../examples).

> **Not published here:** the live channel id, the operator's paths and any session data are
> replaced in the examples. The runner itself contains no credentials by design.
