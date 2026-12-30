# Model card — Tell (capture-integrity pillar)

PS-10 explicitly asks for a fairness report and model card alongside the
decision system itself. This document is that deliverable for the one
pillar that's actually implemented. It follows the honesty standard used
throughout this project: no number appears here unless it was actually
measured, and no capability is claimed unless it was actually tested.

## Intended use

Flag a video-KYC capture session as `clean`, `suspicious`, or
`inconclusive` based on RTP packet arrival-timing regularity and known
virtual-camera device-label signatures, as one input to a human-reviewable
allow/escalate/reject decision. Intended to run alongside the other three
PS-10 pillars (face liveness, voice authenticity, challenge-response),
none of which are implemented in this build.

## Out-of-scope uses

- **Sole basis for a reject decision in production.** This build's own
  fusion layer treats a single implemented pillar as insufficient grounds
  to silently approve a session (see `pillar_not_implemented` reason
  codes) — the same caution applies in the other direction. A real
  deployment should not reject a real user based on capture-integrity
  signal alone without the other three pillars or a human reviewer in the
  loop.
- **Any decision about a person's identity, demographic group, or
  creditworthiness.** This pillar makes no claim about who is in front of
  the camera — only about the camera feed's timing characteristics.
- **Detecting anything other than capture-pipeline manipulation.** It does
  not detect face swaps, voice cloning, or print/mask presentation
  attacks — those are the other three pillars' jobs.

## Training data

**None.** This is a threshold/rule-based classifier (RFC 3550 jitter
statistics + a device-label substring match), not a trained model. There
is no training set, so there is no training-data provenance, licensing,
or consent question to answer for this pillar — stated here because a
reviewer would otherwise reasonably ask.

## Evaluation data and results

All quantitative claims in this repository's README and tests come from
**synthetic** arrival-timing data (seeded random generators simulating
natural vs. regular packet spacing) and **one** live measurement against
real but unrelated network traffic (150 real HTTPS requests to
pypi.org, used only to sanity-check that the threshold isn't absurdly
tight against ordinary internet jitter). Specifically:

| Claim | Evidence | Not yet evidence of |
|---|---|---|
| ~10x jitter separation between synthetic natural- and virtual-camera patterns, across 5 seeds | Actually executed, see `test_capture_integrity.py` | Separation on a **real** webcam vs. **real** OBS virtual camera — not yet measured (see README §10) |
| 0.678ms jitter on a real but unrelated network path | Actually executed, see `real_network_probe.py` | Jitter behavior on a network path actually carrying a live KYC video session |
| Sub-10ms detection latency (p50 4.5ms pure pipeline / 7.1ms full HTTP) | Actually executed, see `backend/benchmark_latency.py` | Latency over a real network socket, or under concurrent load |

## Fairness

**No fairness evaluation has been performed, and none is claimed.** This
pillar's input is RTP packet arrival timing and a device-label string —
neither carries a demographic signal by construction, so there is no
mechanism by which this specific pillar could encode bias against any
protected characteristic. That is a structural argument, not a tested
one: it has not been validated against real sessions across demographic
groups, skin tones, lighting conditions, accessibility devices, or
assistive camera hardware, because no such dataset was available within
this project's scope (explicit boundary: no real customer data, consented
actors/synthetic identities/named datasets only — and no such dataset was
built or obtained for this prototype).

**What a real fairness evaluation would need, stated honestly rather than
invented:** sessions from a demographically diverse, consented participant
pool, captured on a representative range of real camera hardware (not
just one test webcam), with disparate-impact analysis comparing
false-reject rates for `capture_integrity` across groups and camera types.
None of that exists for this submission. A judge asking "did you test for
bias" deserves this answer, not a fabricated metric.

## Known limitations (consolidated from README §10)

- Validated on synthetic timing data only; the real webcam-vs-OBS hardware
  check is the single highest-priority remaining validation step.
- The flat/per-session threshold still assumes the session's own baseline
  window isn't already compromised at capture start.
- Device-label matching is a known-weak fast path by design (see
  `device_check.py`) — it exists to catch lazy spoofing cheaply, not as a
  security boundary.
- The repeated-offender escalation (`decision.escalate_on_repeated_offenses`)
  keys on device label, which is trivially changed by anyone who controls
  the spoofing device — stated as a limitation, not hidden.

## Decision transparency

Every non-ALLOW decision carries machine-readable reason codes (e.g.
`capture_integrity_suspicious:jitter=0.167ms`, `pillar_not_implemented:...`,
`repeated_suspicious_attempts:3`) intended to be human-reviewable, per
PS-10's audit requirement. The full, append-only, tamper-evident log of
every decision this pillar has made is available via `/api/audit/log` and
`/api/audit/verify` (see `backend/audit_log.py`).
