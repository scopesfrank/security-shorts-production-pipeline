🌐 Case study: [EN](../README.md) · [DE](../README.de.md)

# Upload automation - YouTube Data API v3, private-first

A deterministic upload runner: **one** Python file that delivers a finished episode to YouTube
over the **official YouTube Data API v3** (OAuth 2.0, `videos.insert`). One upload per job,
strictly sequential, and the result is **read back and verified** before the runner reports
success - it exits non-zero unless visibility = private *and* the AI-disclosure is set.

![Upload sequence](diagrams/upload-sequence.svg)

## Why the API (and not the Studio UI)

An earlier revision of this runner drove the YouTube Studio UI over the Chrome DevTools Protocol,
because the AI-disclosure ("altered or synthetic content") toggle was believed to be Studio-only.
What changed was not the disclosure field - `status.containsSyntheticMedia` has existed since
**2024-10-30** - but the upload constraint:

- **The private-lock for unverified projects was lifted.** Per the YouTube Data API revision
  history (2026-11-02), videos inserted by *unverified* API projects are no longer restricted to
  private viewing mode. That reverses the 2020-07-28 rule. The API is therefore the platform's
  own, sanctioned automation path - no grey area, no UI scraping.
- **The disclosure field is API-writable.** `videos.insert` accepts `status.containsSyntheticMedia`
  - the same disclosure the Studio toggle sets - alongside `status.selfDeclaredMadeForKids`, so
  the platform settings this pipeline needs are all writable through the API.

So the automation moved from "drive the real UI and hope the DOM holds" to "call the documented
endpoint and verify the documented response".

## Authentication - OAuth 2.0, owner-consented

- The channel owner grants **explicit, per-app consent** via OAuth 2.0 (a Desktop OAuth client);
  the user *is* the account holder, and the grant is revocable at any time.
- Scope is kept minimal: `youtube.upload` (write) plus `youtube.readonly` for the read-back check.
- The refresh token is stored **locally, outside this repository**; no credentials, cookies or
  tokens are committed here (see [SECURITY.md](../SECURITY.md)).

## The run, step by step

1. Load the episode metadata (`title`, `description`) and the finished MP4.
2. **Idempotency:** if the metadata already holds a video id, nothing is uploaded - only the
   visibility and the AI label are re-checked.
3. Build the `videos.insert` body - **all safety defaults are set explicitly**:
   - `status.privacyStatus = "private"` (set explicitly: since 2026-11-02 the API default is
     public, so omitting it would publish),
   - `status.selfDeclaredMadeForKids = false`,
   - `status.containsSyntheticMedia = true` - the EU-AI-Act / YouTube AI disclosure,
   - `paidProductPlacementDetails.hasPaidProductPlacement = false` (set explicitly: since
     2026-11-16 the field no longer defaults to `false`).
4. Upload the file as a **resumable** media upload.
5. **Verify (not optional):** read the row back with `videos.list` and assert **both**
   `privacyStatus == "private"` **and** `containsSyntheticMedia == true`. The runner reports success
   **only** after both read-back checks pass.

## Properties of the runner

- **Idempotent** - one episode, one video id; no duplicate uploads on a retry.
- **Private-first** - the runner only ever produces a *private* video; the public release is a
  separate, deliberate human click, and nothing is ever auto-published.
- **Strictly sequential** - one upload per job, no parallel uploads.
- **Self-verifying** - a successful API call is not a successful upload; the row is read back
  before success is reported. `--probe` shows state without writing; `--verify` only re-checks
  visibility and the AI flag.
- **Fail-safe** - a failed check or a crash leaves the episode private, never half-published.

A sanitized excerpt of the insert body, the upload and the read-back is in
[`../examples/api_upload_excerpt.py`](../examples/api_upload_excerpt.py).

> **Not published here:** the live channel id, the OAuth client credentials and the refresh token
> are all kept out of this repository; the excerpt contains no secrets by design.
