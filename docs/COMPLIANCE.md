🌐 Case study: [EN](../README.md) · [DE](../README.de.md)

# Compliance & AI governance

Automated media production touches two rulebooks at once: **EU law** (AI Act transparency) and
the **platform** (YouTube synthetic-content disclosure). This repository treats both as
**versioned policy**, not as a one-off setting someone remembered to click.

## 1. EU AI Act - transparency (Art. 50)

- The channel publishes **synthetic media** (AI-generated images/video, a cloned narrator voice).
  Under **Art. 50 (4)/(5)** that content must be transparently disclosed as AI-generated.
- This use case is **not high-risk** - it is a public-safety education channel, not a biometric,
  critical-infrastructure or law-enforcement system. No Art. 6 classification applies.
- The disclosure is embedded in the upload template so it travels with every episode instead of
  depending on memory.
- **Open item (honest):** an *in-content* autoplay disclosure (an overlay or pinned comment) is
  recommended as a hardening step beyond the platform-level label. Tracked, not yet done.

## 2. YouTube synthetic-content disclosure

- The uploader sets the **"altered or synthetic content"** flag on every episode - enforced in
  [UPLOAD-AUTOMATION.md](UPLOAD-AUTOMATION.md), verified by read-back, and the runner exits
  non-zero if the flag is not confirmed.
- **Audience = "not made for kids"** is set explicitly.
- The legally-questioned "repetitious content" pattern is countered with deliberate variation
  (different scene entry points, varied cut tempo) driven by the topic memory.

## 3. Voice-clone governance

The narrator is a **clone of the channel owner's own voice**, used in **both production lines**
(Line A panel voice-over, Line B planned lip-sync voice-over). This is the ethically clean choice:
no third party's voice is imitated, and consent is inherent - the owner *is* the voice.

Rules that the system enforces:

- **Consent is the owner's, explicitly.** The voice clone is not offered as a service and not
  applied to anyone else's voice.
- **No raw voice data and no clone model weights are published.** A voice embedding is
  **biometric-adjacent** data; it is treated like sensitive material and kept out of this
  repository entirely - only the *method* is documented, never the artefact.
- **Transparency to viewers.** AI narration is disclosed (see §1/§2), not disguised as a real
  human recording.

No synthetic likeness of a real, non-consenting person is generated; characters are the channel's
own stylized cast.

## 4. Data & secret hygiene

Publishing a case study about an automated pipeline risks leaking exactly what the pipeline uses.
The rules applied to this repository:

- **No secrets.** No API keys, cookies, OAuth client credentials, refresh tokens or platform
  credentials are stored in this repository - the OAuth refresh token lives locally, outside the
  repo, in the operator's environment.
- **No operator paths / ids** in code examples - replaced with placeholders.
- **No raw voice data, no model weights, no embeddings.**
- **Sanitized excerpts, not the full live tooling.** Architecture and the mechanics are shown;
  environment-specific data is removed. See [SECURITY.md](../SECURITY.md).

## 5. Governance is enforced by code

The point of this repository is not a policy document - it is that the **gates are code**
(see [GOVERNANCE.md](GOVERNANCE.md)): deterministic checks, hard retry and budget limits, and a
human release gate that no automated path can bypass.
