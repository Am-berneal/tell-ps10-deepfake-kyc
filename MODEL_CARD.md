# Model card — Tell (all four PS-10 pillars)

PS-10 explicitly asks for a fairness report and model card alongside the
decision system itself. This document covers all four implemented
pillars — capture integrity, face liveness, voice authenticity,
challenge-response — fused by `decision.fuse()`. It follows the honesty
standard used throughout this project: no number appears here unless it
was actually measured, and no capability is claimed unless it was
actually tested. *(This card originally covered capture integrity alone,
from when it was the only implemented pillar; updated here once the
other three caught up, rather than left to silently go stale.)*

## Model details

| | |
|---|---|
| **Project** | Tell — PS-10, Cyber Security Innovation Challenge 2.0 (MeitY / ISEA / C-DAC / DSCI) |
| **Model type** | Four independent rule/threshold-based classifiers, fused by a hand-written decision layer — **not** a single trained model |
| **Version covered by this card** | Matches the build described in [`README.md`](README.md) as of this card's last update (all four pillars implemented and fused; three live-wired to real browser telemetry; voice authenticity has one real-data validation run — see Evaluation table below) |
| **License** | [MIT](LICENSE) — see [README §12](README.md#12-license) |
| **Repository** | [`tell-ps10-deepfake-kyc`](https://github.com/Am-berneal/tell-ps10-deepfake-kyc) |
| **Primary contact** | See [Maintainers](#maintainers) below |

## Intended use

Flag a video-KYC capture session as `clean`, `suspicious`, or
`inconclusive` across four independent signals — RTP packet
arrival-timing regularity + known virtual-camera device-label signatures
(capture integrity), eye-blink Eye-Aspect-Ratio dynamics (face liveness),
pitch-period jitter (voice authenticity), and server-issued
look-direction challenge compliance via head pose (challenge-response) —
fused into one human-reviewable allow/escalate/reject decision. All four
pillars are implemented and fused for real (see README §3); three of the
four are now also fed by real, live browser-side telemetry extraction
(README §10 has what's unverified about that specifically — real camera
hardware, not the classification logic).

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

**None, for any of the four pillars.** All four are threshold/rule-based
classifiers — RFC 3550 jitter statistics + a device-label substring match
(capture integrity), Eye-Aspect-Ratio dip detection (face liveness),
pitch-period jitter (voice authenticity), and signed head-pose motion
against a server-issued challenge (challenge-response) — not trained
models. There is no training set for any of them, so there is no
training-data provenance, licensing, or consent question to answer —
stated here because a reviewer would otherwise reasonably ask. (AASIST,
a *trained* model, was evaluated and deliberately not shipped for voice
authenticity — see that module's own docstring for why.)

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
| Voice-authenticity jitter technique separates real from fake speech | A real, peer-reviewed IEEE Access paper (Li et al. 2023, DOI 10.1109/ACCESS.2023.3301616) measured this on real datasets (ADD2022/2023) — cited in [`voice_authenticity.py`](voice_authenticity.py), not re-run here | Their finding that *shimmer* separates better than jitter alone, which this build doesn't implement yet |
| Our jitter calculation tracks the real Praat "jitter (local)" algorithm on real audio | Actually executed: [`real_data_validation.py`](real_data_validation.py) runs `classify_voice()` against a real human speech recording and a real `espeak` TTS sample, cross-checked against Praat's native call (2.605%/2.074% and 0.938%/0.865% respectively) | Validation against the official ASVspoof 2019 database (DOI 10.7488/ds/2555) at full scale — identified as the right real benchmark, not run here (tens of GB, beyond this environment's limits) |
| EAR ≈ 0.2 is a real, literature-corroborated blink threshold | Multiple independent peer-reviewed studies (not this project's own run) report ~0.2 as the working cutoff on real annotated datasets (Eyeblink8, ZJU, CEW, TalkingFace) — cited in [`face_liveness.py`](face_liveness.py) | This project running its own `classify_blinks()` against one of those real datasets itself — not done (no licensed, redistributable real blink video available to this build) |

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

The same structural argument, and the same caveat, extends to the other
three pillars, each with its own honest asterisk: face liveness (EAR)
measures eyelid geometry, not skin tone or facial structure, but blink
*rate* and eyelid shape both have known real demographic and age-related
variation in the literature — untested here. Voice authenticity (pitch
jitter) is pitch-independent by construction (it's a ratio, not an
absolute F0 value), which should make it largely invariant across
voice pitch ranges — also untested here, and the real-data run described
below did not include a demographically varied speaker set. Pose-based
challenge-response measures head rotation in degrees, not appearance —
the most demographically-neutral of the four by construction, same
caveat on real-world testing applying regardless.

**What a real fairness evaluation would need, stated honestly rather than
invented:** sessions from a demographically diverse, consented participant
pool, captured on a representative range of real camera hardware (not
just one test webcam), with disparate-impact analysis comparing
false-reject rates for `capture_integrity` across groups and camera types.
None of that exists for this submission. A judge asking "did you test for
bias" deserves this answer, not a fabricated metric.

## Known limitations (consolidated from [README §10](README.md#10-known-limitations-and-roadmap), full table there — not duplicated here)

- Capture integrity: validated on synthetic timing data only; the real
  webcam-vs-OBS hardware check is the single highest-priority remaining
  validation step.
- Face liveness / voice authenticity / challenge-response: live browser
  extraction is now built, but never run against a real face or
  microphone in this environment — the pose axis-sign convention and the
  EAR/jitter thresholds are unverified on real sensor noise.
- Voice authenticity specifically now has one real-data result (see
  Evaluation table above): it ships jitter only, when real IEEE research
  found shimmer the stronger of the two — a named upgrade, not yet built.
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

## How to reproduce these results

Every number in the Evaluation table above comes from a command that can
be re-run, not a one-off figure copied in by hand:

```bash
python -m unittest discover -v && (cd backend && python -m unittest discover -v)  # 63 tests, incl. synthetic jitter/EAR/pose/challenge cases
python demo.py --auto                        # seeded 4-scenario CLI walkthrough
python real_network_probe.py                 # the 0.678ms real-but-unrelated-network figure
python backend/benchmark_latency.py          # the 4.5ms/7.1ms latency figures
pip install praat-parselmouth                # extra, optional (not in requirements.txt)
python real_data_validation.py               # the real human-speech vs. real-TTS jitter figures
```

Anyone re-running `real_data_validation.py` should expect numbers close
to, but not bit-identical to, the ones recorded in this card and in
[`voice_authenticity.py`](voice_authenticity.py)'s docstring — `espeak`'s
output and Praat's own pitch-tracking settings aren't bitwise
deterministic across machines/versions, so small drift is expected and
is not itself a sign anything broke.

## Ethical considerations

- **This is an open-source anti-spoofing tool.** Its thresholds, its
  exact classification logic, and now a real-data validation run are all
  public in this repository — the same openness PS-10 and the judging
  process reward also means anyone, including a would-be spoofer, can
  read exactly what this build looks for (the jitter cutoff, the EAR
  cutoff, the challenge compliance angle). This is a known, structural
  tension in open-sourcing a detection system, not something this
  project can resolve unilaterally — the honest mitigation is
  requiring multiple independent pillars plus a human reviewer, not
  secrecy in a single threshold.
- **No biometric data is persisted.** Camera and microphone frames are
  processed transiently in the browser (MediaPipe landmarks, Web Audio
  pitch) and only derived numbers (EAR series, pose series, f0 contour,
  frame timestamps) ever reach the backend — see
  [`LiveSession.jsx`](frontend/src/screens/LiveSession.jsx). No raw
  video or audio is stored, logged, or included in the audit trail.
- **A reject decision should never be the end of the line for a real
  user.** See "Out-of-scope uses" above — this is designed as one input
  to a human-reviewable process, not an automated final denial, and
  `decision.py`'s own reason codes exist specifically so a human
  reviewer can see *why*, not just *that*.

## Caveats and recommendations

For anyone considering this build beyond a hackathon demo, in priority
order (full detail and sources in [README §10](README.md#10-known-limitations-and-roadmap)):

1. **Run the real webcam-vs-OBS hardware check before trusting
   capture-integrity's separation claim** — it is currently synthetic-only.
2. **Run the live browser telemetry against a real face and voice** at
   least once — the pose sign convention specifically needs a real-camera
   check, not just a code review (see `pose.js`'s own calibration note).
3. **Add a shimmer feature to voice authenticity** before relying on it
   alone — real IEEE research (cited above) found it the stronger signal,
   and this project's own real-data run found jitter alone insufficient
   to flag one real TTS sample.
4. **Do not treat any single pillar, or this build as a whole, as a
   substitute for a demographically diverse fairness evaluation** — none
   has been performed (see Fairness above), and that is a precondition
   for any production claim, not an afterthought.
5. **Key the repeated-offender escalation on something sturdier than a
   device label** before relying on it against a motivated adversary.

## Maintainers

Built as a submission for PS-10, Cyber Security Innovation Challenge 2.0
(MeitY / ISEA / C-DAC / DSCI) — see
[`PROMPTS.md`](PROMPTS.md) for the prompt log and
[README §2](README.md#2-how-we-got-to-this-solution) for the full
build/decision trail. Issues and questions: open an issue on the
[repository](https://github.com/Am-berneal/tell-ps10-deepfake-kyc), or
see [README §13 Acknowledgments](README.md#13-acknowledgments) for the
prior-art and third-party sources this build depends on.
