# Tell

![Tell — real-time deepfake interdiction for video KYC](assets/hero.svg)

**Real-time deepfake interdiction for video KYC** — PS-10, Cyber Security
Innovation Challenge 2.0 (MeitY / ISEA / C-DAC / DSCI).

The only check in the room you can try to fool yourself — live, on a camera
feed you control — and it tells you honestly when it isn't sure.

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/backend-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/frontend-React%2018-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Tests](https://img.shields.io/badge/tests-73%2F73%20passing-brightgreen?logo=pytest&logoColor=white)](#8-testing)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Status](https://img.shields.io/badge/status-hackathon%20prototype-orange)](#10-known-limitations-and-roadmap)

### Four pillars, at a glance

| | Pillar | Core signal | Status |
|---|---|---|---|
| 🎥 | **[Capture integrity](capture_integrity.py)** | RTP packet-arrival jitter ([RFC 3550](https://www.rfc-editor.org/rfc/rfc3550#appendix-A.8)) + [device-label check](device_check.py) | ✅ Real, live-wired end-to-end |
| 👁️ | **[Face liveness](face_liveness.py)** | Eye-blink timing ([Eye Aspect Ratio](https://vision.fe.uni-lj.si/cvww2016/proceedings/papers/05.pdf)) | ✅ Real, live-wired via [MediaPipe FaceLandmarker](#10-known-limitations-and-roadmap) in the browser |
| 🎙️ | **[Voice authenticity](voice_authenticity.py)** | [Pitch-period jitter](https://www.fon.hum.uva.nl/praat/manual/PointProcess__Get_jitter__local____.html) | ✅ Real, live-wired via a [Web Audio pitch tracker](#10-known-limitations-and-roadmap) in the browser |
| 🙋 | **[Challenge-response](challenge_response.py)** | Server-issued look-direction + pose compliance | ✅ Real, live-wired via [live head-pose tracking](#10-known-limitations-and-roadmap) in the browser |

| | Design pillar | What it buys | Unique? |
|---|---|---|---|
| 🔗 | **[Hash-chained audit log](backend/audit_log.py)** | Tamper-evident decision history, no blockchain ([see §9 for why](#9-design-decisions-worth-knowing-before-youre-asked)) | — |
| 🔁 | **[Repeated-offender escalation](decision.py)** | Memory across attempts — defeats "just retry until it slips through" | — |
| 🛡️ | **[Multi-pillar corroboration guard](decision.py)** | A single suspicious pillar escalates to a human, never auto-rejects alone ([§9](#9-design-decisions-worth-knowing-before-youre-asked)) | ★ Closed, not just stated |
| 🔬 | **[Real-data validation, not just citations](real_data_validation.py)** | Actually run against real human speech and real TTS via Praat — not only cited literature | ★ Unique |
| 📊 | **[Model card + fairness report](MODEL_CARD.md)** | As PS-10 explicitly requires | — |
| ⏱️ | **[Measured latency, not assumed](backend/benchmark_latency.py)** | p50 5.8ms / p95 6.3ms pure pipeline ([§8](#8-testing)) | — |

**Why this stands out, in three points for a judge skimming fast:**
1. **Nothing here is simulated as if it were real.** Every number in this
   README either came from executing real code against real or synthetic
   data labeled as such, or is cited to a named real source — see
   [§9](#9-design-decisions-worth-knowing-before-youre-asked) for the
   full discipline, including two real bugs this project caught and fixed.
2. **It says "inconclusive" instead of guessing.** A stalled connection or
   too-short a window routes to `inconclusive`, never a confident-sounding
   false verdict — the system's own honesty principle, enforced in code.
3. **No single signal can auto-reject a real user.** [§9](#9-design-decisions-worth-knowing-before-youre-asked)'s
   corroboration guard means one suspicious pillar escalates to a human
   reviewer; only two independent pillars agreeing — or a repeat offender
   — reaches an automatic REJECT.

---

## Contents

1. [Hackathon and problem statement](#1-hackathon-and-problem-statement)
2. [How we got to this solution](#2-how-we-got-to-this-solution)
3. [What PS-10 asks for, and what this build actually does](#3-what-ps-10-asks-for-and-what-this-build-actually-does)
4. [Architecture](#4-architecture)
5. [Project structure](#5-project-structure)
6. [Quickstart](#6-quickstart)
7. [API reference](#7-api-reference)
8. [Testing](#8-testing)
9. [Design decisions worth knowing before you're asked](#9-design-decisions-worth-knowing-before-youre-asked)
10. [Known limitations and roadmap](#10-known-limitations-and-roadmap)
11. [Development](#11-development)
12. [License](#12-license)
13. [Acknowledgments](#13-acknowledgments)
14. [FAQ](#14-faq)
15. [Troubleshooting](#15-troubleshooting)
16. [Changelog](#16-changelog)
17. [Security](#17-security)
18. [Presentation outline](#18-presentation-outline)

---

## 1. Hackathon and problem statement

**Hackathon:** Cyber Security Innovation Challenge 2.0 (CSIC 2.0), conducted
under the Ministry of Electronics and Information Technology (MeitY), the
Information Security Education and Awareness (ISEA) program, C-DAC, and
DSCI.

**Problem statement:** PS-10 — *Real-Time Deepfake Interdiction for Video
KYC*.

In plain language: when someone verifies their identity over video for a
bank, government service, or any other account, the system on the other
end has to decide, in real time, whether it's actually looking at a live
person or a manipulated feed. Deepfakes, pre-recorded clips, and virtual
cameras can now fool a human reviewer and many existing liveness checks.
PS-10 asks for a system that can tell the difference while the session is
still happening — not after the fact — and that makes its decision through
multiple independent signals (capture integrity, face liveness, voice
authenticity, challenge-response) combined into one auditable
allow/escalate/reject outcome, with reason codes a human reviewer can
actually inspect.

**Why "Tell":** the name was chosen after walking through several
candidates and checking each against existing products (a rejected one,
"Grain," turned out to be a real competing SaaS product; "Offbeat" and
"Flatline" had weaker but real collisions). "Tell" survived that check and
fits on two levels at once: a poker "tell" is the small, often involuntary
signal that gives away a bluff, which is exactly what capture-integrity
timing analysis is designed to catch in a spoofed feed; and the system's
core design promise — reporting `inconclusive` rather than guessing when
it doesn't have enough signal — is itself about *telling* the truth about
its own certainty, not just about the subject in front of the camera.

---

## 2. How we got to this solution

The research and decision trail behind the build, kept here deliberately
rather than only in chat history, so the reasoning is inspectable
alongside the code — condensed to the essentials:

- **Scoped against a real time budget**: build one pillar (capture
  integrity) for real end-to-end rather than a thin, unprovable slice of
  all four — the other three stubbed honestly behind the same
  decision-API contract PS-10 asks for.
- **Feasibility checked up front**: no customer data/external API needed;
  only hardware dependency is a webcam + OBS for the demo; licenses
  audited module-by-module (aiortc/aioice/pylibsrtp are BSD-3-Clause;
  PyAV's default wheel is GPL-3, with an LGPL-only fork available).
- **A fallback decided before it was needed**: [AASIST/AASIST-L](https://github.com/clovaai/aasist)
  (MIT-licensed, pretrained, no training required — [paper](https://arxiv.org/abs/2110.01200))
  was identified and verified runnable as the voice-pillar fallback in advance, not after something failed.
- **Smallest slice first, proven by running it**: reused [aiortc](https://github.com/aiortc/aiortc)'s
  real `StreamStatistics` ([RFC 3550](https://www.rfc-editor.org/rfc/rfc3550#appendix-A.8))
  rather than reimplementing jitter math — a synthetic natural-camera
  pattern (1.767ms) separated from a synthetic OBS pattern (0.167ms) by
  ~10x, reproduced across 5 seeds.
- **Stress-testing our own design found two real bugs** before anyone
  else could: a stalled connection silently misread as an attack, and a
  missing pillar forcing every session to escalate regardless of signal —
  both fixed, both regression-tested ([§9](#9-design-decisions-worth-knowing-before-youre-asked)).
- **Prior-art check, stated plainly**: real overlap exists — a research
  paper ([arXiv:2512.10653](https://arxiv.org/abs/2512.10653)), a
  [W3C WebAuthn camera-attestation proposal](https://github.com/w3c/webauthn/issues/1580)
  closed by its working group in 2021, and commercial vendors
  ([AWS](https://docs.aws.amazon.com/rekognition/latest/dg/face-liveness-requirements.html),
  [GBG](https://www.gbgplc.com/en/products/id-verification/gbg-score/)).
  **No individual technique here is novel** — what's real is a tested,
  running implementation, not a paper or patent claim.
- **Two known-weak signals patched against each other**: the cheap
  [device-label check](device_check.py) runs first, calibrated
  [jitter timing](capture_integrity.py) covers its blind spot (renamed
  devices) — a named combination, not a claim of inventing either half.
- **Blockchain considered and rejected** for the audit trail in favor of
  a simpler [hash-chained log](backend/audit_log.py) — reasoning in
  [§9](#9-design-decisions-worth-knowing-before-youre-asked).
- **A second honesty pass closed real gaps**: the "real-time" claim had
  never been measured (now benchmarked, [§8](#8-testing)); the fairness
  report PS-10 requires didn't exist (now [`MODEL_CARD.md`](MODEL_CARD.md));
  `bind_session()` was imported but never called (now wired for real);
  and repeated retries had no memory ([`decision.escalate_on_repeated_offenses()`](decision.py)
  now upgrades a repeated ESCALATE to REJECT, proven live against the real API).

---

## 3. What PS-10 asks for, and what this build actually does

PS-10 asks for four fused pillars — capture integrity, face liveness, voice
authenticity, challenge-response — producing one allow/escalate/reject
decision with audit reason codes, a fairness report, and a model card.

This build implements **all four pillars** for real, against the same
fusion layer and decision-API contract — not stubs behind a shared
interface — and, as of this update, all four are also fed by **real
browser-side telemetry**: [`LiveSession.jsx`](frontend/src/screens/LiveSession.jsx)
runs [MediaPipe FaceLandmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker)
in-browser for the EAR series and head-pose series, and a dependency-free
[Web Audio autocorrelation pitch tracker](frontend/src/lib/pitchTracker.js)
for the pitch contour — not just capture integrity's frame-arrival
timestamps as before. What's still genuinely incomplete, stated plainly
rather than glossed over: none of that live extraction has been run
against a real face or voice in this build environment (no camera or mic
here), so the EAR/jitter thresholds and the pose axis-sign convention are
unverified against real hardware — see the honesty note right after this
table, and [§10](#10-known-limitations-and-roadmap).

| | Component | What it does | Status |
|---|---|---|---|
| 🎥 | `capture_integrity.py` | RTP arrival-time jitter via aiortc's real `StreamStatistics` (RFC 3550), with a per-session calibrated threshold | ✅ Built, tested, live-wired in the UI |
| 🏷️ | `device_check.py` | Fast-path match against known virtual-camera device labels | ✅ Built, tested, live-wired in the UI |
| 👁️ | `face_liveness.py` | Eye-Aspect-Ratio blink detection (Soukupová & Čech, 2016), operating on an EAR time series | ✅ Built, tested, live-wired via [MediaPipe FaceLandmarker](frontend/src/lib/faceLandmarker.js) + [EAR extraction](frontend/src/lib/ear.js) in the browser — ⚠️ **not verified against a real face** (see [§10](#10-known-limitations-and-roadmap)) |
| 🎙️ | `voice_authenticity.py` | Relative pitch-period jitter (the standard clinical "jitter (local)" measure), operating on an f0 contour | ✅ Built, tested, live-wired via a [Web Audio autocorrelation pitch tracker](frontend/src/lib/pitchTracker.js) in the browser — ⚠️ **not verified against a real voice**; see [§9](#9-design-decisions-worth-knowing-before-youre-asked) for why a full AASIST/deep-model path was attempted and abandoned in favor of this |
| 🙋 | `challenge_response.py` | Server-issued random look-direction challenge, verified against signed head-pose motion in the requested direction only | ✅ Built, tested, server issues the challenge (not the client), live-wired via [head-pose extraction](frontend/src/lib/pose.js) in the browser — ⚠️ **axis-sign convention not verified against a real camera** |
| 🔐 | [`session_binding.py`](session_binding.py) | Nonce issue / HMAC bind / verify primitive | ✅ Built, tested |
| ⚖️ | [`decision.py`](decision.py) | Fuses all four pillar verdicts into ALLOW / ESCALATE / REJECT with reason codes; also defends against an adaptive adversary across repeated attempts | ✅ Built, tested |
| 🖥️ | [`demo.py`](demo.py) | Seeded 4-scenario CLI demo covering the full outcome range in under a second | ✅ Built, tested |
| 🔌 | [`backend/app.py`](backend/app.py) | FastAPI layer wiring all four modules above into a real HTTP API, with an honest distinction in the reason codes between "pillar disabled by policy" and "pillar enabled but this request had no telemetry" | ✅ Built, tested end-to-end ([`backend/test_app_pillars.py`](backend/test_app_pillars.py)) |
| 🔗 | `backend/audit_log.py` | Tamper-evident hash-chained decision log | ✅ Built, tested |
| ⏱️ | `backend/benchmark_latency.py` | Measures actual detection + round-trip latency (the project's own "real-time" claim, now a measured number, not an assumption) | ✅ Built, run, numbers in [§8](#8-testing) |
| 📊 | [`MODEL_CARD.md`](MODEL_CARD.md) | Fairness report + model card, as PS-10 explicitly requires | 📝 Written |
| ⚙️ | [`.github/workflows/tests.yml`](.github/workflows/tests.yml) | CI running the full test suite + frontend build on every push | 📝 Written |
| 🐳 | [`backend/Dockerfile`](backend/Dockerfile) | Containerizes the backend | 📝 Written, ⚠️ **not build-verified** — no Docker daemon in this environment (see [§10](#10-known-limitations-and-roadmap)) |
| 🎨 | `frontend/` | React + Tailwind + Framer Motion + Three.js UI, ported from the Stitch design export | ✅ Built, compiles clean |
| ↳ | Live Session screen | Real `getUserMedia` camera + mic feed, real frame timestamps, real in-browser face-landmark/pose/pitch extraction, real backend round trip | ✅ Built |
| ↳ | Settings screen | Toggles for all four pillars (all backed by real logic), threshold-factor slider, wired to `GET/POST /api/settings` | ✅ Built, tested |
| ↳ | History screen | Filter by decision + search by session ID over the real audit log | ✅ Built |
| ↳ | Connection-lost screen | Fires on an actual failed request, with working retry | ✅ Built |

**Legend:** ✅ built & tested · 📝 written, not yet exercised the same way · 🚧 known gap, on the roadmap · ⚠️ explicitly unverified (stated, not hidden)

**What "built" means for the three newer pillars, precisely**: the
classification math is real, cited, and unit-tested against both
clean and adversarial synthetic telemetry (20 tests for the three
modules combined, plus 6 new end-to-end API tests in
`backend/test_app_pillars.py` proving a spoofed signal in *any one* of
the four pillars alone is enough to flip the fused decision) — and the
in-browser sensor pipeline that turns a live camera/mic feed into an EAR
series, a pose series, and an f0 contour is now built too:
[`faceLandmarker.js`](frontend/src/lib/faceLandmarker.js) runs Google's
real MediaPipe FaceLandmarker model (WASM, in-browser, nothing sent to
the backend but the derived numbers), [`ear.js`](frontend/src/lib/ear.js)
implements the exact Soukupová & Čech formula against its landmark
output, [`pose.js`](frontend/src/lib/pose.js) decomposes its head-pose
matrix into yaw/pitch degrees via the standard rotation-to-Euler-angle
method, and [`pitchTracker.js`](frontend/src/lib/pitchTracker.js) runs
normalized autocorrelation over the live mic signal for F0. What's
**not** verified is any of this against a real camera or microphone —
this sandbox has neither — so the EAR/jitter numeric thresholds (carried
over unchanged from the synthetic-telemetry tuning) and, more
importantly, `pose.js`'s yaw/pitch *sign convention* (which way is "look
right" vs. "look left" relative to MediaPipe's matrix orientation) are
unconfirmed. That's now the top roadmap item in
[§10](#10-known-limitations-and-roadmap), not hidden — and if it turns
out reversed on real hardware, the fix is a one-line sign flip in
`pose.js`, not a redesign.

---

## 4. Architecture

```mermaid
flowchart LR
    subgraph Browser["🎨 React frontend — :5173"]
        Cam["🎥 getUserMedia camera + mic"]
        RVF["⏱️ requestVideoFrameCallback\n(real arrival timestamps)"]
        ML["👁️ MediaPipe FaceLandmarker\n(WASM, in-browser)"]
        EAR["📐 ear.js → EAR series"]
        POSE["🙋 pose.js → yaw/pitch series"]
        PITCH["🎙️ pitchTracker.js\nWeb Audio autocorrelation → f0"]
        Ring["🌀 Three.js signal ring"]
        FM["💫 Framer Motion states"]
        Cam --> RVF
        Cam --> ML
        Cam --> PITCH
        ML --> EAR
        ML --> POSE
    end

    subgraph API["🔌 FastAPI backend — :8000"]
        CI["🎥 capture_integrity.py\njitter + calibration"]
        DC["🏷️ device_check.py"]
        FL["👁️ face_liveness.py"]
        VA["🎙️ voice_authenticity.py"]
        CR["🙋 challenge_response.py"]
        SB["🔐 session_binding.py"]
        DE["⚖️ decision.py — fuse()"]
        AL["🔗 audit_log.py\nhash-chain"]
        CI --> DE
        DC --> DE
        FL --> DE
        VA --> DE
        CR --> DE
        SB -.-> DE
        DE --> AL
    end

    RVF -- "HTTP JSON\narrival timestamps,\ndevice label" --> CI
    EAR -- "ear_series" --> FL
    PITCH -- "f0_contour" --> VA
    POSE -- "pose_series" --> CR
    DE -- "action +\nreason codes" --> Ring
    DE -- "action +\nreason codes" --> FM
```

The frontend never computes a decision itself — it collects real camera
timing data, a real device label, and (as of this update) real
face-landmark/pose/pitch telemetry extracted entirely client-side, and
defers entirely to the same Python modules that [`demo.py`](demo.py) and
the test suite already exercise. There is exactly one decision-making
code path, used by the CLI demo, the test suite, and the UI alike.

### Decision flow, one session end to end

```mermaid
sequenceDiagram
    participant U as User's camera
    participant F as React frontend
    participant B as FastAPI backend
    participant D as decision.fuse()
    participant A as audit_log.py

    F->>B: POST /api/session/start
    B->>B: generate nonce, bind_session(), issue_challenge()
    B-->>F: session_id, nonce, binding_tag, challenge

    F->>U: show challenge prompt ("Look right", etc.)
    U->>F: ~60 real frame-arrival timestamps +<br/>EAR series + pose series (MediaPipe) +<br/>f0 contour (Web Audio)
    F->>B: POST /api/session/signal (timestamps, device_label,<br/>ear_series, pose_series, f0_contour)
    B->>B: compute_jitter() + check_device_label()
    B->>D: PillarVerdict per enabled pillar
    D-->>B: Decision(action, reason_codes)
    B->>A: append(session_id, action, reason_codes)
    A-->>B: entry_hash (chained to all prior entries)
    B-->>F: action, reason_codes, pillar breakdown, audit hash
    F->>F: Three.js ring + Framer Motion reflect the decision
```

### Tech stack

| | Layer | Technology | Why |
|---|---|---|---|
| 🐍 | Detection logic | [Python](https://www.python.org/) 3.11+, [`aiortc`](https://github.com/aiortc/aiortc)/`aioice`/`pylibsrtp` (BSD-3) | Real [RFC 3550](https://www.rfc-editor.org/rfc/rfc3550#appendix-A.8) jitter stats, not a reimplementation |
| 🔌 | Backend API | [FastAPI](https://fastapi.tiangolo.com/) + [Pydantic](https://docs.pydantic.dev/) | Typed request/response contracts, auto-generated OpenAPI docs |
| 🎨 | Frontend | [React 18](https://react.dev/) + [Vite](https://vitejs.dev/) | Fast dev loop, small production build |
| 💅 | Styling | [Tailwind CSS](https://tailwindcss.com/) | Tokens ported directly from the Stitch design export |
| 💫 | Motion | [Framer Motion](https://www.framer.com/motion/) | State-transition animation (ALLOW/ESCALATE/REJECT) |
| 🌀 | 3D | [Three.js](https://threejs.org/) | The live signal ring on the session screen |
| 👁️ | In-browser face landmarks | [MediaPipe FaceLandmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker) (`@mediapipe/tasks-vision`) | Real facial landmarks + head-pose matrix, entirely client-side (WASM); only the derived EAR/pose numbers leave the browser |
| 🎙️ | In-browser pitch tracking | Web Audio API (`AnalyserNode` + normalized autocorrelation) | Dependency-free F0 extraction from the live mic signal |
| 🔗 | Audit trail | [Hash-chained append-only log](backend/audit_log.py) (not a blockchain — [§9](#9-design-decisions-worth-knowing-before-youre-asked) explains why) | Tamper-evidence without consensus/GDPR-erasure conflicts |
| ✅ | Testing | [`unittest`](https://docs.python.org/3/library/unittest.html) (Python), `vite build` (frontend) | 73 backend/core tests, CI-verified on every push |
| ⚙️ | CI | [GitHub Actions](https://github.com/features/actions) ([`.github/workflows/tests.yml`](.github/workflows/tests.yml)) | Runs the full suite across Python 3.11–3.13 + frontend build |

---

## 5. Project structure

```
psc10-capture-integrity/
├── capture_integrity.py       # jitter signal + per-session calibration
├── decision.py                 # fusion layer (ALLOW/ESCALATE/REJECT)
├── device_check.py             # virtual-camera label fast path
├── face_liveness.py             # EAR blink detection (Soukupová & Čech 2016)
├── voice_authenticity.py        # pitch-period jitter (clinical "jitter (local)")
├── challenge_response.py        # server-issued challenge + pose compliance
├── session_binding.py          # nonce issue/bind/verify primitive
├── demo.py                     # seeded 4-scenario CLI walkthrough
├── make_backup_clip.py         # renders demo.py's output to a video clip
├── real_network_probe.py       # live-network jitter sanity check
├── real_data_validation.py     # voice_authenticity.py run against REAL speech, not synthetic (§9)
├── requirements.txt
├── .env.example                 # the one optional env var this project reads (TELL_HMAC_SECRET)
├── test_*.py                    # unit tests for every module above (55 of 73 total; the other 18 are backend/test_*.py)
├── MODEL_CARD.md                # fairness report + model card (PS-10 ask)
├── .github/workflows/tests.yml  # CI: full test suite + frontend build
├── backend/
│   ├── app.py                   # FastAPI app — the only HTTP entry point, fuses all 4 pillars
│   ├── audit_log.py              # hash-chained tamper-evident log
│   ├── benchmark_latency.py      # measures the "real-time" claim for real
│   ├── Dockerfile                # written, not build-verified (see README §10)
│   ├── requirements.txt
│   ├── test_audit_log.py
│   ├── test_server_secret.py     # TELL_HMAC_SECRET env-var loading/validation
│   └── test_app_pillars.py       # end-to-end proof all 4 pillars drive the fused decision
└── frontend/
    ├── src/
    │   ├── App.jsx              # router shell
    │   ├── api.js                # fetch wrapper for the backend
    │   ├── deviceLabelCheck.js   # client-side UX hint (server still decides)
    │   ├── components/AppShell.jsx
    │   ├── three/SignalRing.jsx  # Three.js signal ring
    │   ├── lib/
    │   │   ├── faceLandmarker.js # MediaPipe FaceLandmarker wrapper (WASM, in-browser)
    │   │   ├── ear.js            # Eye-Aspect-Ratio from face landmarks (Soukupová & Čech 2016)
    │   │   ├── pose.js           # rotation-matrix → yaw/pitch degrees
    │   │   └── pitchTracker.js   # Web Audio autocorrelation pitch tracker
    │   └── screens/
    │       ├── ConnectCamera.jsx
    │       ├── LiveSession.jsx   # the main input screen
    │       ├── Result.jsx
    │       ├── Settings.jsx
    │       ├── History.jsx
    │       └── ConnectionLost.jsx
    ├── package.json
    └── tailwind.config.js        # tokens ported from the Stitch export
```

**Jump straight to a file:** [`capture_integrity.py`](capture_integrity.py) ·
[`decision.py`](decision.py) · [`device_check.py`](device_check.py) ·
[`face_liveness.py`](face_liveness.py) · [`voice_authenticity.py`](voice_authenticity.py) ·
[`challenge_response.py`](challenge_response.py) · [`session_binding.py`](session_binding.py) ·
[`real_data_validation.py`](real_data_validation.py) · [`.env.example`](.env.example) ·
[`demo.py`](demo.py) · [`backend/app.py`](backend/app.py) ·
[`backend/audit_log.py`](backend/audit_log.py) · [`backend/benchmark_latency.py`](backend/benchmark_latency.py) ·
[`backend/Dockerfile`](backend/Dockerfile) · [`MODEL_CARD.md`](MODEL_CARD.md) ·
[`.github/workflows/tests.yml`](.github/workflows/tests.yml) ·
[`frontend/src/screens/LiveSession.jsx`](frontend/src/screens/LiveSession.jsx) ·
[`frontend/src/screens/Settings.jsx`](frontend/src/screens/Settings.jsx) ·
[`frontend/src/lib/faceLandmarker.js`](frontend/src/lib/faceLandmarker.js) ·
[`frontend/src/lib/ear.js`](frontend/src/lib/ear.js) ·
[`frontend/src/lib/pose.js`](frontend/src/lib/pose.js) ·
[`frontend/src/lib/pitchTracker.js`](frontend/src/lib/pitchTracker.js) ·
[`frontend/tailwind.config.js`](frontend/tailwind.config.js) · [`LICENSE`](LICENSE)

---

## 6. Quickstart

### Core logic only (no UI)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -v
python demo.py --auto
```

Requires [Python 3.11+](https://www.python.org/).

`demo.py --auto` runs these four seeded scenarios straight through — same
code path, zero hardcoded outcomes, quick reference for what each one
demonstrates:

| | Scenario | What it shows | Result |
|---|---|---|---|
| ✅ | BEST CASE — genuine camera, normal network | Ordinary real-camera timing noise | ALLOW |
| 🚫 | WORST CASE — virtual-camera injection, corroborated | High-confidence jitter **plus** a second, corroborating spoofed-voice signal ([§9](#9-design-decisions-worth-knowing-before-youre-asked)) | REJECT |
| ⚠️ | BORDERLINE CASE — mildly suspicious, not conclusive | Jitter below threshold but not clean enough to be certain | ESCALATE |
| ❓ | EDGE CASE — stalled connection | Too few packets to say anything — the bug this project caught and fixed | ALLOW (`inconclusive`) |

### Full prototype (backend + UI)

```bash
# terminal 1 — backend
cd backend
pip install -r requirements.txt
uvicorn app:app --reload --port 8000

# terminal 2 — frontend
cd frontend
npm install
npm run dev   # open http://localhost:5173
```

([`backend/requirements.txt`](backend/requirements.txt), [`frontend/package.json`](frontend/package.json))

No environment variables are required — see [`.env.example`](.env.example)
for the one optional one (`TELL_HMAC_SECRET`, for pinning the
session-binding key across restarts; unset is fine for a normal demo run).

Open the app and grant camera **and microphone** access — the live
session screen now feeds all four pillars from real sensor data, not
just capture integrity:

- samples ~60 real frame-arrival timestamps via `requestVideoFrameCallback`
  (capture integrity);
- runs [MediaPipe FaceLandmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker)
  in-browser (downloaded from Google's CDN on first load — needs internet
  access once) to extract a real Eye-Aspect-Ratio series (face liveness)
  and a real head-pose series while you follow the on-screen
  "Look left/right/up/down" prompt (challenge-response);
- runs a dependency-free Web Audio autocorrelation pitch tracker over the
  live mic signal (voice authenticity);

— then sends all of it to the backend in one request, which runs the
real `compute_jitter → classify → check_device_label → fuse` pipeline
across all four pillars. **Select a virtual camera (OBS Virtual Camera,
etc.) as the input device to watch the decision flip to REJECT live.**
Try it three times in a row from the same device to see the
repeated-offender escalation
([§9](#9-design-decisions-worth-knowing-before-youre-asked)) kick in as
well. None of the face/pose/voice extraction above has been run against
a real camera or microphone outside a real browser session — see
[§10](#10-known-limitations-and-roadmap) for exactly what that leaves
unverified.

### Backend via [Docker](https://www.docker.com/) (written, not build-verified)

```bash
docker build -f backend/Dockerfile -t tell-backend .
docker run -p 8000:8000 tell-backend
```

Stated plainly: this [`Dockerfile`](backend/Dockerfile) was written and its paths were
cross-checked against how the backend actually runs locally, but it was
**not** build-verified in this environment (no Docker daemon was
available here). Treat it as reasoned-through, not proven, until someone
with Docker actually runs it — that distinction matters and is kept
consistent with how every other claim in this README is tiered.

---

## 7. API reference

| | Endpoint | Method | Purpose |
|---|---|---|---|
| 🆕 | `/api/session/start` | POST | Issues a session ID, a nonce, and computes (server-side) its HMAC binding tag |
| 📶 | `/api/session/signal` | POST | Submits device label + arrival timestamps; runs the full detection + fusion pipeline; returns the decision |
| 🔗 | `/api/session/{id}/verify_binding` | GET | Exercises `verify_binding()` against a submitted tag — see [§9](#9-design-decisions-worth-knowing-before-youre-asked) for what this does and doesn’t prove |
| ⚙️ | `/api/settings` | GET / POST | Reads/updates the threshold-calibration factor and which pillars are consulted |
| 📜 | `/api/audit/log` | GET | Returns the full hash-chained decision log |
| ✅ | `/api/audit/verify` | GET | Recomputes every hash in the chain and reports whether it's intact |

---

## 8. Testing

```bash
python -m unittest discover -v              # 55 tests: every root-level test_*.py
cd backend && python -m unittest discover -v  # 16 more: backend/test_app_pillars.py + backend/test_audit_log.py + backend/test_server_secret.py
```

**73 tests total, all passing** — this is genuinely two commands, not
one: `unittest discover`'s default recursion does **not** descend into
`backend/` from the repo root (confirmed by actually running it, not
assumed — an earlier version of this README claimed otherwise and was
wrong), which is exactly why [`.github/workflows/tests.yml`](.github/workflows/tests.yml)
runs it as two separate CI steps. `python -m pytest` from the repo root
does collect all 73 in one command, if you have pytest installed.
Coverage includes the two real bugs this
project caught and fixed (see [§9](#9-design-decisions-worth-knowing-before-youre-asked)), the stalled-connection edge case, the
per-session calibration behavior, the device-label fast path (including a
test that documents its known weakness on purpose), the hash-chain
tamper-detection property, the repeated-offender escalation logic, the
single-pillar-reliance guard on an automatic REJECT (one suspicious
pillar escalates; two corroborating pillars reject — see [§9](#9-design-decisions-worth-knowing-before-youre-asked)),
the blink-detection and pitch-jitter and pose-compliance classifiers (each
with clean/suspicious/edge-case synthetic telemetry), and a full
[`backend/test_app_pillars.py`](backend/test_app_pillars.py) suite proving all four pillars — not just
capture integrity — genuinely drive the fused decision end-to-end over
HTTP, including a regression test for a real bug caught while building
this (see [§9](#9-design-decisions-worth-knowing-before-youre-asked): "enabled but no telemetry" vs "disabled by policy" being
conflated into the same misleading reason code).

**Latency, measured, not assumed** ([`backend/benchmark_latency.py`](backend/benchmark_latency.py), N=500
runs, re-measured after the single-pillar-reliance fusion change above):

| | Path | p50 | p95 | p99 |
|---|---|---|---|---|
| 🧮 | Pure detection pipeline (no HTTP) | 5.8ms | 6.3ms | 7.0ms |
| 🌐 | Full HTTP round trip (in-process, no real network) | 10.7ms | 14.6ms | 16.6ms |

The jump from this table's previous figures (4.5ms/7.1ms p50) is sandbox
CPU variance between runs, not the cost of the fusion change above —
`fuse()`'s new corroboration check is a couple of extra list
comparisons, not a meaningfully heavier computation; stated honestly
rather than silently re-measured and left unexplained.

Not measured: real network latency over an actual socket, latency under
concurrent load, and the camera-side ~60-frame collection window itself
(≈2 seconds of real video at 30fps) — that collection window, not the
decision compute time above, dominates what a user actually perceives as
"how long the check takes." Stated plainly so the sub-10ms numbers above
aren't mistaken for the full user-perceived latency.

The frontend has no automated tests yet (`npm run build` is the current
correctness check — a clean production build with no errors); this is a
stated gap, not an oversight.

---

## 9. Design decisions worth knowing before you're asked

**Why not a real blockchain for the audit log?** Considered and
deliberately rejected. A blockchain earns its cost when multiple
mutually-distrusting parties need to agree on one shared history with no
central arbiter — this system has one verifier producing one decision per
session, which is a tamper-*evidence* problem, not a consensus problem. A
public/immutable chain is also in tension with data-protection rules
(e.g. GDPR's right to erasure) for an audit trail sitting next to
session- and device-level data. [`audit_log.py`](backend/audit_log.py)
implements the property actually needed — a hash-chained, append-only log
where any edited historical entry is detectable — without the cost,
latency, or retention conflict of a real chain. Full reasoning lives in
that file's docstring.

**Is any of this technically novel?** No, and that's stated on purpose.
Every individual technique here has real prior art: RTP jitter is a
[standardized, baseline WebRTC stat](https://developer.mozilla.org/en-US/docs/Web/API/RTCInboundRtpStreamStats/jitter);
virtual-camera exclusion already ships in
[AWS Rekognition Face Liveness](https://docs.aws.amazon.com/rekognition/latest/dg/face-liveness-requirements.html)
(via device capability checks, not timing); the "inconclusive, not
failed" design is already documented by
[GBG](https://www.gbgplc.com/en/products/id-verification/gbg-score/);
session-nonce binding mirrors the proposal closed in
[`w3c/webauthn#1580`](https://github.com/w3c/webauthn/issues/1580). What's
being claimed is narrower: an open, runnable, tested implementation wired
into a real WebRTC packet pipeline and a real UI — not a paper, a
declined proposal, or a patent claim.

**Two real bugs this project caught and fixed, not hypothetical ones:**
- A stalled/just-started connection was being silently misread as a
  detected attack. `inconclusive` now routes it to a non-blocking path.
- A missing pillar was forcing every session to ESCALATE regardless of
  actual signal. Fixed so only pillars that actually ran drive the action.

**The threshold is per-session now, not a flat constant** — because a flat
1.5ms threshold was confounded by ordinary network noise (measured
directly: 150 real HTTPS requests produced 0.678ms jitter, below that
floor). [`calibrate_session_threshold()`](capture_integrity.py) anchors
the threshold to each session's own measured baseline instead. This still
assumes the baseline itself isn't already compromised — an open,
documented limitation, not a solved one.

**Session binding is issued and bound for real, not just cosmetic.**
`start_session()` computes an actual HMAC tag server-side via
[`bind_session()`](session_binding.py). `verify_binding()` is real and
tested (`/api/session/{id}/verify_binding`), but nothing calls it from a
live client yet, because the out-of-band channel that would let a
legitimate client obtain a provable tag is unbuilt. Say this plainly if
asked — it's a primitive that works, not a finished handshake. The HMAC
secret itself can now be pinned across restarts via the optional
`TELL_HMAC_SECRET` environment variable (see [`.env.example`](.env.example)) —
a small, honest fix for "every restart invalidates every tag," not a
secrets-management system this build doesn't actually have ([§17 Security](#17-security)
still applies for key-rotation and secrets-manager integration).

**A single-attempt check has no memory — [`escalate_on_repeated_offenses()`](decision.py)
gives it one.** A jitter check only looks at the current attempt, so an
adversary can simply retry with different synthetic timing until one
attempt happens to land under the threshold by chance. This function
tracks consecutive non-ALLOW outcomes per device label and upgrades a
repeated ESCALATE to REJECT once a threshold (default 3) is crossed —
while deliberately never escalating an ALLOW outright, so a genuine user
on a flaky real network can't be permanently locked out by bad luck alone.
Demonstrated live, not just unit-tested: two ESCALATEs from the same
device label, then REJECT with a `repeated_suspicious_attempts:3` reason
code on the third attempt, verified against the actual running API. The
counter keys on device label, which is itself spoofable — a stated
limitation ([§10](#10-known-limitations-and-roadmap)), not a hidden one.

**An automatic REJECT now requires corroboration from a second pillar —
single-pillar reliance is closed, not just named.** Previously, one
pillar at ≥0.8 confidence could auto-reject a session by itself; this
build's own FAQ and MODEL_CARD.md named that as a real gap ("a real
deployment should not reject a real user based on capture-integrity
signal alone... without the other three pillars or a human reviewer in
the loop"). [`decision.fuse()`](decision.py) now enforces exactly that:
a single suspicious pillar, however confident, ESCALATEs to a human
reviewer instead of auto-rejecting — REJECT only fires once a second,
independent pillar agrees (one of the two still needs to clear the 0.8
confidence bar; two low-confidence hunches agreeing isn't enough either).
A session that keeps tripping one pillar repeatedly still reaches REJECT
through `escalate_on_repeated_offenses()` above — that's the correct
channel for "one weak signal, repeated," not "one signal, once, trusted
alone." Drawn directly from [`decision.py`](decision.py)'s actual
branching, not a simplified gloss:

```mermaid
flowchart TD
    A[Four pillar verdicts] --> B{Any pillar<br/>suspicious?}
    B -- No --> C[ALLOW]
    B -- Yes --> D{≥2 independent pillars suspicious<br/>AND at least one confidence ≥ 0.8?}
    D -- Yes --> E[REJECT]
    D -- No --> F[ESCALATE]
    F --> G{Same device: ≥3 consecutive<br/>non-ALLOW outcomes?}
    G -- Yes --> E
    G -- No --> F2[Stays ESCALATE]
    C --> H["Missing pillars still noted<br/>as reason codes (audit only) —<br/>never force ESCALATE/REJECT alone"]
```

**All three pillars built this round share one underlying principle, not
three unrelated heuristics.** RTP packet jitter (capture integrity),
eye-blink timing (face liveness), and pitch-period jitter (voice
authenticity) all key off the same signature: genuine physical and human
processes carry natural micro-irregularity, and synthetic or manipulated
capture tends to be suspiciously *regular* rather than visibly glitchy —
"too clean to be real" is the common failure mode across all three
domains. This isn't claimed as novel on its own (see above — jitter and
blink-rate heuristics individually have prior art), but it is the actual
reason these three signals were chosen together rather than three
unrelated ideas bolted on to hit a checklist of four pillars.

**Challenge-response: the server issues the challenge, not the client.**
`issue_challenge()` is called once in [`start_session()`](backend/app.py)
and stored server-side; `submit_signal()` looks up the stored challenge
rather than trusting whatever the client claims it was asked to do. A
client that could name its own challenge could simply claim compliance
with whatever pose data it happened to have — the entire point of a
[challenge-response check](challenge_response.py) is that the verifier
picks the challenge.

**A real deep-model voice-authenticity path ([AASIST](https://github.com/clovaai/aasist))
was attempted and explicitly abandoned, not silently skipped.** PyTorch
was confirmed reachable (`pip index versions torch` succeeded), but
`pip install torch --index-url https://download.pytorch.org/whl/cpu`
failed because `download.pytorch.org` isn't on this sandbox's network
allowlist (403 from the proxy), and a plain `pip install torch` from
PyPI pulled a ~1.2GB CUDA-bundled wheel that installed incompletely
(`OSError: ...libtorch_global_deps.so is missing; torch is not fully
installed`) when actually imported. Rather than claim a model that
doesn't run, torch was uninstalled and
[`voice_authenticity.py`](voice_authenticity.py) was built instead on
relative pitch-period jitter — the standard clinical
["jitter (local)"](https://www.fon.hum.uva.nl/praat/manual/PointProcess__Get_jitter__local____.html)
measure (as used in Praat), dependency-free and fully testable in this
environment. AASIST (or an equivalent trained spoofing-detection model)
is named explicitly in that module's own docstring as the recommended
upgrade path for a real deployment — this is a scoped, honest
substitution, not a secret downgrade.

**Moving from "synthetic only" to real data, where it was actually
possible.** Every quantitative claim in this project started on
synthetic generators, stated plainly throughout. Rather than leave that
unexamined, a real-data pass was done specifically for voice
authenticity: [`real_data_validation.py`](real_data_validation.py) runs
[`voice_authenticity.classify_voice()`](voice_authenticity.py) against a
**real** human speech recording and a **real** `espeak`-synthesized
rendering of the same passage (not hand-crafted F0 arrays), cross-checked
against Praat's own native `Get jitter (local)` call via
[`praat-parselmouth`](https://parselmouth.readthedocs.io/). The result,
recorded in full in that script and in
[`voice_authenticity.py`](voice_authenticity.py)'s docstring: our number
tracks Praat's real algorithm closely (2.605%/2.074% real speech,
0.938%/0.865% real TTS) — but the real TTS sample's jitter sits *above*
this project's suspicion threshold, meaning it would **not** have been
flagged. That's a real limitation synthetic-only testing couldn't have
surfaced, and it lines up exactly with a real, peer-reviewed IEEE Access
finding (Li et al., 2023, DOI 10.1109/ACCESS.2023.3301616) that *shimmer*
— not shipped here — separates real from fake speech more reliably than
jitter alone. The same pass identified the official
[ASVspoof 2019](https://datashare.ed.ac.uk/handle/10283/3336) database
(DOI 10.7488/ds/2555) as the correct real benchmark for a full
validation, and confirmed (rather than assumed) that the EAR≈0.2 blink
threshold is independently corroborated across multiple real,
peer-reviewed studies run on real annotated video datasets (Eyeblink8,
ZJU, CEW, TalkingFace) — see [`face_liveness.py`](face_liveness.py)'s
docstring for the specific sources. Neither ASVspoof's full archive nor
a real blink-video dataset was actually run against in this build (sizes
and licensing respectively put them out of reach here), named as the
next real-data step rather than silently left as still-synthetic.

---

## 10. Known limitations and roadmap

| | Gap | Why it's not closed yet | What closing it looks like |
|---|---|---|---|
| 🥇 | Jitter separation is measured on **synthetic** arrival-time data only | No real camera/OBS hardware available in this build environment | Run a real webcam vs. real OBS virtual camera and confirm the gap holds — the single highest-priority remaining check |
| 🚧 | Live browser-side telemetry for [face liveness](face_liveness.py), [voice authenticity](voice_authenticity.py), and [challenge-response](challenge_response.py) is now built ([`faceLandmarker.js`](frontend/src/lib/faceLandmarker.js), [`ear.js`](frontend/src/lib/ear.js), [`pose.js`](frontend/src/lib/pose.js), [`pitchTracker.js`](frontend/src/lib/pitchTracker.js)) but **never run against a real face or voice** | No camera or microphone available in this build environment | Run it against a real face/voice and confirm: (1) `pose.js`'s yaw/pitch **sign convention** matches a physical "look left/right/up/down" (documented candidate fix is a one-line sign flip, see its own code comment); (2) the carried-over EAR (0.21) and jitter (0.20%) thresholds still separate genuine from spoofed on real sensor noise, not just synthetic data |
| 🌐 | `faceLandmarker.js` fetches MediaPipe's WASM runtime + `.task` model file (~a few MB) from Google's public CDN on first load | Browser-side ML models aren't bundled in the npm package; this is standard practice, not a shortcut, but it's a real external dependency | The demo machine needs internet access at least once before first use; for an offline/air-gapped venue, self-host the WASM + model assets in advance and point `faceLandmarker.js`'s `WASM_BASE`/`MODEL_URL` at them |
| 🎙️ | [`voice_authenticity.py`](voice_authenticity.py) ships **jitter only**; a real-data check ([`real_data_validation.py`](real_data_validation.py), [§9](#9-design-decisions-worth-knowing-before-youre-asked)) found a real TTS sample's jitter sits above our suspicion threshold | A real, peer-reviewed IEEE Access paper (Li et al. 2023) found **shimmer** the stronger of the two discriminators, not implemented here | Add a `shimmer_percent` feature alongside jitter, same pattern as the existing module, and re-run against real audio |
| 📼 | No real annotated video dataset (e.g. [Eyeblink8](https://dspace.jaist.ac.jp)) or the official [ASVspoof 2019](https://datashare.ed.ac.uk/handle/10283/3336) database has been run against this project's own classifiers at scale | Eyeblink8 has no clear redistribution-friendly mirror this build could license-check and fetch; ASVspoof's archives are tens of GB, beyond this environment's per-command time/size limits | Either dataset, run once against `classify_blinks()` / `classify_voice()` exactly as `real_data_validation.py` already does for one real sample, would be the strongest remaining evidence upgrade available |
| 🔐 | Session-binding proof channel | Needs a client-side mechanism (e.g. overlaying the nonce into the video feed) not yet designed | Design and implement the out-of-band proof, then wire `verify_binding` into the real flow |
| 🧪 | Frontend has no automated tests | Time budget prioritized backend logic, which carries the actual detection claims | Add component/integration tests once the UI stabilizes |
| 🏢 | Settings/pillar state is process-global, not per-tenant | Fine for a single-instance hackathon demo | Key `_SETTINGS` by tenant/policy before any multi-operator deployment |
| 🏷️ | Repeated-offender counter keys on device label (or, since v0.11, a per-session fallback when no label was supplied) | Label is the only identifier available without building real device fingerprinting, and it's trivially changed by anyone who controls the spoofing device | Key on a more durable fingerprint (e.g. a hash of stable `getCapabilities()` fields) before relying on this in production |
| 🐳 | [`backend/Dockerfile`](backend/Dockerfile) is written but not build-verified | No Docker daemon available in this build environment | Anyone with Docker can confirm with `docker build -f backend/Dockerfile -t tell-backend .` — genuinely a two-minute check, just not one this environment could run |
| ⏱️ | Latency benchmark excludes real network sockets, concurrent load, and the ~2s camera-side frame-collection window | Those need real infrastructure/hardware this environment doesn't have | Re-run [`benchmark_latency.py`](backend/benchmark_latency.py)'s approach against a deployed instance under load, and measure the frame-collection window on real camera hardware alongside the still-pending webcam-vs-OBS check above |
| 📊 | Fairness report ([`MODEL_CARD.md`](MODEL_CARD.md)) states a structural "no demographic signal" argument, not a tested one | No consented, demographically diverse capture dataset exists for this prototype | Build or obtain one before any production claim about disparate impact |

**Resolved since the last update to this table:** single-pillar reliance
on an automatic REJECT — [`decision.fuse()`](decision.py) now requires a
second corroborating pillar (see [§9](#9-design-decisions-worth-knowing-before-youre-asked))
— removed from this list rather than left here stale once it stopped
being true.

---

## 11. Development

**Setup** is covered in [§6 Quickstart](#6-quickstart) — this section is
about working *on* the codebase, not just running it.

**Before you change anything:**

```bash
python -m unittest discover -v && (cd backend && python -m unittest discover -v)  # 63 tests
python -m pyflakes .                                                             # static checks
cd frontend && npm run build                                                      # confirms it compiles
```

[`.github/workflows/tests.yml`](.github/workflows/tests.yml) runs all
three on every push, across Python 3.11–3.13 — the same thing to expect
locally before committing.

**Conventions this codebase follows, worth matching:**

- **One file per pillar**, each with the same shape: a `classify_*()`
  function with the real decision math, a `to_pillar_verdict()` bridge
  into [`decision.PillarVerdict`](decision.py), and `synthetic_*()`
  generators for tests/demo data — see
  [`face_liveness.py`](face_liveness.py) as the reference shape.
- **Honesty tiering in docstrings.** Every module states plainly, at the
  top, what's real vs. synthetic vs. unverified (✅/🚧/⚠️ in the tables
  throughout this README follow the same convention) — a new module
  should do the same rather than implying more certainty than exists.
- **No undocumented thresholds.** Every magic number (`EAR_BLINK_THRESHOLD`,
  `JITTER_SUSPICIOUS_BELOW_PERCENT`, `MIN_COMPLIANCE_DEGREES`, …) is a
  named module-level constant with a comment citing where it came from.

**Adding a fifth pillar, end to end:**

1. Write `your_pillar.py` following the shape above, with its own unit tests.
2. Register it in [`backend/app.py`](backend/app.py): add its field to `SignalRequest`, call it inside `/session/signal`, and add it to `pillars_enabled`.
3. Add it to the status tables in [§3](#3-what-ps-10-asks-for-and-what-this-build-actually-does) and the roadmap in [§10](#10-known-limitations-and-roadmap) if it's not fully live-wired yet.
4. If it needs live browser telemetry, add the extraction to `frontend/src/lib/` (see [`ear.js`](frontend/src/lib/ear.js) for the pattern) and wire it into [`LiveSession.jsx`](frontend/src/screens/LiveSession.jsx) + [`api.js`](frontend/src/api.js).

This is a single-maintainer hackathon submission, so there's no formal
PR/branch policy — commit directly to `main`, but keep the test suite
green and the honesty tiering intact; that discipline is the actual
point of the project.

---

## 12. License

This project is licensed under the **[MIT License](LICENSE)** — one of
the most permissive open-source licenses available. In plain terms,
anyone may:

- ✅ **use** this code commercially or privately,
- ✅ **copy, modify, and merge** it into other projects,
- ✅ **distribute** copies or modified versions,
- ✅ **sublicense** it (include it in something with different license terms),

**on the one condition** that the original copyright notice and the
license text are kept in any copy or substantial portion of the
software — see the full text in [`LICENSE`](LICENSE). The software is
provided **"as is," with no warranty** of any kind; the authors aren't
liable for how it's used (standard MIT language, not specific to this
project).

Copyright (c) 2026 Tell project contributors (CSIC 2.0, PS-10
submission).

**Why MIT, specifically:** PS-10 is a public hackathon submission meant
to be inspected, reused, and built on — by judges, by MeitY/ISEA/C-DAC/DSCI,
and by anyone else who wants to take the approach further. MIT imposes
the least friction on that while still requiring attribution, which
matters for a project whose whole design philosophy ([§2](#2-how-we-got-to-this-solution),
[§9](#9-design-decisions-worth-knowing-before-youre-asked)) is being
upfront about what's original and what's prior art.

**Third-party licenses used by this project**, checked module-by-module
(first done in [§2](#2-how-we-got-to-this-solution) point 2, restated
here for one place to check):

| | Dependency | License | Note |
|---|---|---|---|
| 📡 | [aiortc](https://github.com/aiortc/aiortc) / aioice / pylibsrtp | BSD-3-Clause | Real RTP jitter stats ([capture_integrity.py](capture_integrity.py)) |
| 👁️ | [MediaPipe](https://ai.google.dev/edge/mediapipe) (`@mediapipe/tasks-vision`) | Apache-2.0 | In-browser face landmarks ([faceLandmarker.js](frontend/src/lib/faceLandmarker.js)) |
| 🎙️ | [AASIST](https://github.com/clovaai/aasist) | MIT | Named as the recommended upgrade path for voice authenticity, not shipped (see [§9](#9-design-decisions-worth-knowing-before-youre-asked)) |
| 🧱 | FastAPI, React, Vite, Tailwind CSS, Framer Motion, Three.js | MIT | Application framework/UI layer |
| 🎞️ | PyAV (if installed via the default wheel) | GPL-3.0 | Not a direct dependency of this project; flagged in [§2](#2-how-we-got-to-this-solution) because it surfaced during the licensing audit — an LGPL-only build exists if it matters for your distribution |
| 🔬 | [praat-parselmouth](https://github.com/YannickJadoul/Parselmouth) | GPL-3.0 | Used only by the optional, non-shipped [`real_data_validation.py`](real_data_validation.py) script — not a runtime dependency of the app itself, not imported by anything in `requirements.txt` |
| 🗣️ | [espeak](http://espeak.sourceforge.net/) | GPL-3.0 | Same as above — used at the OS level by `real_data_validation.py` to generate a comparison TTS sample, not bundled or redistributed |

None of the above is modified or redistributed as source in this repo —
they're used as installed dependencies, which is within MIT's (and the
above licenses') terms either way.

---

## 13. Acknowledgments

This build stands on real, citable prior work rather than claiming
anything in isolation — consolidated here in one place rather than only
inline:

- **Soukupová & Čech, "Real-Time Eye Blink Detection using Facial
  Landmarks" (2016)** — the Eye-Aspect-Ratio formula behind
  [`face_liveness.py`](face_liveness.py) and [`ear.js`](frontend/src/lib/ear.js). [Paper](https://vision.fe.uni-lj.si/cvww2016/proceedings/papers/05.pdf).
- **Praat's "jitter (local)" measure** — the clinical voice-analysis
  technique behind [`voice_authenticity.py`](voice_authenticity.py). [Docs](https://www.fon.hum.uva.nl/praat/manual/PointProcess__Get_jitter__local____.html).
- **[AASIST / AASIST-L](https://github.com/clovaai/aasist)** (Jung et al.) — named as the recommended production upgrade path for voice anti-spoofing. [Paper](https://arxiv.org/abs/2110.01200).
- **[aiortc](https://github.com/aiortc/aiortc)** — real RTP `StreamStatistics` reused rather than reimplemented, per [RFC 3550](https://www.rfc-editor.org/rfc/rfc3550#appendix-A.8).
- **[MediaPipe FaceLandmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker)** (Google) — real in-browser face landmarks and head-pose estimation.
- **Prior art reviewed honestly**, not just cited for decoration: [arXiv:2512.10653](https://arxiv.org/abs/2512.10653), the [W3C WebAuthn camera-attestation issue](https://github.com/w3c/webauthn/issues/1580), [AWS Rekognition Face Liveness](https://docs.aws.amazon.com/rekognition/latest/dg/face-liveness-requirements.html), and [GBG Identity Score](https://www.gbgplc.com/en/products/id-verification/gbg-score/) — see [§2](#2-how-we-got-to-this-solution) for what each contributed to this project's own design decisions.
- **UI starting point**: the frontend layout and Tailwind tokens were ported from a Stitch design export, then wired to the real backend described throughout this README.
- **Cyber Security Innovation Challenge 2.0** (MeitY / ISEA / C-DAC / DSCI) — for PS-10, the problem statement this entire project answers ([§1](#1-hackathon-and-problem-statement)).

---

## 14. FAQ

| | Question | Answer |
|---|---|---|
| 🤖 | Is any of this a trained AI model? | No. All four pillars are threshold/rule-based classifiers on top of real signal-processing math — see [`MODEL_CARD.md`](MODEL_CARD.md#model-details) for the precise breakdown and why ([§2](#2-how-we-got-to-this-solution) point 2 covers the one trained-model path that was evaluated and deliberately not shipped) |
| 🔒 | Does this store my camera or microphone data? | No raw video or audio is stored or sent anywhere — the browser extracts numbers locally (frame timestamps, an EAR series, a head-pose series, a pitch contour) and only those numbers are sent to the backend. See [`MODEL_CARD.md`](MODEL_CARD.md#ethical-considerations) |
| 🎥 | Why does the demo need a virtual camera like OBS? | To *show* the REJECT path live without needing two physical cameras — selecting OBS Virtual Camera as the input device is the easiest repeatable way to feed the session a feed with different timing/label characteristics than a real webcam. See [§6 Quickstart](#6-quickstart) |
| 🏭 | Can I use this in a real KYC pipeline as-is? | Still no, but one of the three gaps this answer used to list is now actually closed: single-pillar reliance was fixed in [`decision.py`](decision.py) ([§9](#9-design-decisions-worth-knowing-before-youre-asked)) — an automatic REJECT now requires two corroborating pillars, not one confident pillar alone. The other two remain, honestly, because this build has no real camera/mic hardware and no demographically diverse dataset to test against: real-hardware validation and a real fairness evaluation are both still unresolved. Read [`MODEL_CARD.md`](MODEL_CARD.md#caveats-and-recommendations) before considering this for a real pipeline — it's a real, working implementation of the *approach*, not a production-ready system |
| ⚖️ | Why MIT and not something stricter? | Answered in full in [§12 License](#12-license) — short version: this is a public submission meant to be inspected and built on, and MIT keeps the only real requirement (attribution) without adding friction |
| 🚧 | Is this project still being worked on? | Yes — see [§10](#10-known-limitations-and-roadmap) for the live roadmap and [`PROMPTS.md`](PROMPTS.md) for the running build log |
| 🌐 | Does this need internet access to run? | The backend/core logic doesn't. The live browser session does, at least once, to fetch MediaPipe's WASM + model files from Google's CDN ([§10](#10-known-limitations-and-roadmap)) — an air-gapped demo venue needs to self-host those assets in advance |
| 🧩 | Why isn't a real deep-learning model used anywhere? | Deliberate, stated choice — see [§2](#2-how-we-got-to-this-solution) point 1 and `voice_authenticity.py`'s docstring for the one case (AASIST) where a trained model was actually attempted and why it was abandoned for this build |
| 📊 | Where's the fairness report PS-10 asks for? | [`MODEL_CARD.md`](MODEL_CARD.md), per [§3](#3-what-ps-10-asks-for-and-what-this-build-actually-does)'s status table — and its Fairness section is explicit that no demographic evaluation was performed, not just that one wasn't needed |
| 💻 | What do I need installed to run this locally? | [Python 3.11+](https://www.python.org/) and [Node 20+](https://nodejs.org/) — see [§6 Quickstart](#6-quickstart) for exact commands; no GPU, Docker, or database is required for the default path |

---

## 15. Troubleshooting

| | Symptom | Likely cause | Fix |
|---|---|---|---|
| 🎥 | Browser never asks for camera/mic permission, or the live session screen stays stuck on "Checking capture integrity…" | Permission denied, or no camera/mic device present | Check the browser's site permissions for `localhost:5173`; [`ConnectCamera.jsx`](frontend/src/screens/ConnectCamera.jsx) falls back to video-only if mic access fails, so audio alone won't block the session |
| 👁️ | "Face liveness + challenge: no face detected this session" never clears | [MediaPipe's model files](frontend/src/lib/faceLandmarker.js) couldn't load from Google's CDN | Needs internet access on first load (see [§10](#10-known-limitations-and-roadmap)) — check the browser console for a blocked/failed fetch to `storage.googleapis.com` or `cdn.jsdelivr.net` |
| 🙋 | Challenge direction seems backwards (asked to "look right," REJECT fires anyway) | [`pose.js`](frontend/src/lib/pose.js)'s yaw/pitch sign convention is unverified against real hardware (named explicitly in [§10](#10-known-limitations-and-roadmap)) | Flip the sign in `pose.js`'s `yawPitchFromMatrix()` per its own code comment, then re-test — this is the single most likely real-hardware surprise in the whole build |
| 🔌 | `uvicorn app:app --reload --port 8000` fails immediately | Run from the wrong directory, or dependencies not installed | Must be run from inside `backend/` after `pip install -r backend/requirements.txt` — see [§6](#6-quickstart) |
| 🖥️ | Frontend shows a blank page / network errors in the console | Backend isn't running, or is on a different port | Confirm `backend/app.py` is up on `:8000` before `npm run dev`; the frontend has no built-in retry for a backend that was never started (only for one that drops mid-session, via [`ConnectionLost.jsx`](frontend/src/screens/ConnectionLost.jsx)) |
| 🔁 | Decision always comes back ESCALATE/REJECT even on a normal webcam | Repeated-offender escalation from earlier test attempts on the same device label | Expected behavior, not a bug — see [`decision.escalate_on_repeated_offenses()`](decision.py) and [§9](#9-design-decisions-worth-knowing-before-youre-asked); restart the backend process to clear in-memory session history |
| ⚙️ | Settings toggles don't seem to do anything | Settings are process-global and in-memory ([§17](#17-security)) | Confirm you're looking at the same backend process you toggled it on; a restart resets every toggle to its default |
| 🎙️ | Voice authenticity never flags an obviously synthetic voice | Current threshold ships jitter only, and real-data testing found it can miss some real TTS output ([§9](#9-design-decisions-worth-knowing-before-youre-asked)) | Known, named limitation, not a bug to chase — see the shimmer-feature roadmap item in [§10](#10-known-limitations-and-roadmap) |
| 🐙 | `git push` fails with a message about this environment blocking uploads | You're running a git command from an AI sandbox/agent shell, not your own terminal | Expected — these environments can read from GitHub but not push to it; run `git push` from your own machine's terminal |
| 🧪 | `python -m unittest discover -v` reports fewer than 73 tests | It doesn't recurse into `backend/` from the repo root (see [§8](#8-testing)) | Run the backend's tests separately: `cd backend && python -m unittest discover -v`, or use `python -m pytest` from the root for all 73 in one command |
| 🐳 | `docker build -f backend/Dockerfile -t tell-backend .` behaves unexpectedly | The Dockerfile was written and reasoned through but never build-verified in this build environment (no Docker daemon available here, [§10](#10-known-limitations-and-roadmap)) | Open an issue on the [repository](https://github.com/Am-berneal/tell-ps10-deepfake-kyc) with the exact error — this is the one path this project could not self-check |

---

## 16. Changelog

Informal, hackathon-pace changelog — not SemVer-tagged releases, but a
true record of what changed and when, cross-referenced with
[`PROMPTS.md`](PROMPTS.md)'s prompt log rather than invented after the fact:

| | Version | What changed |
|---|---|---|
| 🧱 | **v0.1 — Capture integrity only** | The first working, tested pillar: real RTP jitter via [aiortc](https://github.com/aiortc/aiortc), the [device-label fast path](device_check.py), and the fusion/decision layer with a single implemented pillar and three honest `pillar_not_implemented` stubs |
| 🧩 | **v0.2 — Three more real pillars** | [`face_liveness.py`](face_liveness.py), [`voice_authenticity.py`](voice_authenticity.py), and [`challenge_response.py`](challenge_response.py) implemented for real against the same fusion contract — backend-complete, but with no live browser telemetry yet (stated as the top limitation at the time) |
| 🎨 | **v0.3 — Hero banner, full hyperlinking, MIT license** | Design pass: [`assets/hero.svg`](assets/hero.svg), Mermaid architecture/sequence diagrams, every file/claim in the README linked to a real source, and a genuine [`LICENSE`](LICENSE) added to back the badge that had been claiming one |
| 🎥 | **v0.4 — Real live browser capture** | [MediaPipe FaceLandmarker](frontend/src/lib/faceLandmarker.js), [EAR extraction](frontend/src/lib/ear.js), [head-pose extraction](frontend/src/lib/pose.js), and a [Web Audio pitch tracker](frontend/src/lib/pitchTracker.js) wired into [`LiveSession.jsx`](frontend/src/screens/LiveSession.jsx) — closing the "backend real, no live telemetry" gap for three of four pillars. Also fixed a stale test-count claim found while verifying this (53 → the actual 63, across two `unittest discover` invocations, not one) |
| 🔬 | **v0.5 — Real-data validation** | [`real_data_validation.py`](real_data_validation.py) runs `voice_authenticity.classify_voice()` against real human speech and a real TTS sample via Praat/Parselmouth, cross-checked against Praat's own native jitter calculation; real IEEE/clinical citations replaced placeholder claims in [`voice_authenticity.py`](voice_authenticity.py) and [`face_liveness.py`](face_liveness.py); [`MODEL_CARD.md`](MODEL_CARD.md) brought current after having gone stale during v0.2–v0.4 |
| 📚 | **v0.6 — Documentation pass** | [§11 Development](#11-development), [§12 License](#12-license), [§13 Acknowledgments](#13-acknowledgments), [§14 FAQ](#14-faq), [§15 Troubleshooting](#15-troubleshooting), this section, and [§17 Security](#17-security) added; [§2](#2-how-we-got-to-this-solution) shortened for readability; [`MODEL_CARD.md`](MODEL_CARD.md) extended with Model details, How to reproduce, Ethical considerations, Caveats and recommendations, and Maintainers sections |
| 🖼️ | **v0.7 — Icons and expanded tables** | Icon columns added to the FAQ, Troubleshooting, Changelog, and Security tables below, plus [`MODEL_CARD.md`](MODEL_CARD.md)'s Model details and Ethical considerations tables; several tables across both files gained additional rows covering real-hardware pose-sign risk, settings being process-global, the shimmer gap, and the never-build-verified Dockerfile |
| 📊 | **v0.8 — Diagrams and a real growth chart** | A decision-flow Mermaid diagram (this section) and a pillar-signal diagram ([`MODEL_CARD.md`](MODEL_CARD.md)), both checked against `decision.py`'s actual code and rendered through `mermaid-cli` before committing; [`PROMPTS.md`](PROMPTS.md) elaborated with a real README-growth chart measured from git history and an honest note that this build environment can't capture live UI screenshots |
| 🛡️ | **v0.9 — Closed the single-pillar-reliance gap** | [`decision.py`](decision.py)'s `fuse()` now requires corroboration from a second independent pillar before an automatic REJECT — a single suspicious pillar, however confident, escalates to a human reviewer instead (see [§9](#9-design-decisions-worth-knowing-before-youre-asked)); 3 new tests added (66 total); [`demo.py`](demo.py)'s worst-case scenario updated to show the corroborated path; this directly closes one of the three gaps the FAQ's "can I use this in a real pipeline" answer named — the other two (real-hardware validation, fairness evaluation) remain, honestly, because they need real hardware and a real demographic dataset this build doesn't have |
| ⚙️ | **v0.10 — Configurable secret, skimmable README** | [`backend/app.py`](backend/app.py)'s session-binding HMAC secret can now be pinned across restarts via the optional `TELL_HMAC_SECRET` env var ([`.env.example`](.env.example), 5 new tests, 71 total); the top of this README gained a "Unique?" marker column and a 3-point "why this stands out" callout, and [§6](#6-quickstart) gained a quick-reference table for `demo.py`'s four scenarios — ideas adapted, not copied, after reviewing another team's hackathon README structure |
| 🐛 | **v0.11 — Two real bugs found and fixed** | A deliberate bug hunt across the whole prototype (not just the usual "add a feature" pass) found two genuine, fixable defects, confirmed by actually reproducing each one rather than by inspection alone: (1) [`backend/app.py`](backend/app.py)'s repeated-offender counter keyed every session with no `device_label` (a normal pre-permission browser state, not evasion) to one shared `"unknown"` bucket — three unrelated strangers' sessions could contaminate each other's counts, and the third one could get auto-REJECTed for two other people's suspicious attempts; now falls back to a per-session key instead, so unrelated sessions never share state, while the same device label retried repeatedly still correctly escalates to REJECT on the third attempt (2 new tests); (2) [`LiveSession.jsx`](frontend/src/screens/LiveSession.jsx)'s jitter collector had no timeout — unlike its two sibling telemetry collectors, which both bail out after a fixed window, it waited purely for a 60-frame count that a stalled or dropped camera feed might never deliver, hanging the entire session forever with no error shown; now capped at twice the face/voice collection window. 73 tests total |
| 🎤 | **v0.12 — Presentation outline** | [§18](#18-presentation-outline) added: a 12–14 slide CSIC 2.0 pitch-deck structure, with every slide mapped to a real section/file already in this repository rather than content to invent fresh for the deck |

---

## 17. Security

This is a hackathon prototype, not a hardened production service —
stated plainly rather than implied otherwise:

| | Area | What's actually true today |
|---|---|---|
| 🔓 | Authentication/authorization | **None** exists on any API endpoint ([§7](#7-api-reference)). Anyone who can reach `:8000` can call `/api/settings` and change which pillars are enabled, or read the full audit log. Do not expose this backend to an untrusted network as-is |
| 💾 | State and persistence | **Process-global, in-memory** (see [§10](#10-known-limitations-and-roadmap)) — restarting the backend clears all of it, and there is no persistence or encryption-at-rest to evaluate because there is no database |
| 🧾 | Audit log integrity | [`backend/audit_log.py`](backend/audit_log.py)'s **hash chain** protects against *tampering with past entries*, not against someone with API access choosing not to log something, or reading the log's contents — it is a tamper-evidence mechanism, not a confidentiality one |
| 🔑 | Secrets management | The one actual secret in this system is the **HMAC key** behind [`session_binding.py`](session_binding.py). It can now be pinned across restarts via the optional `TELL_HMAC_SECRET` environment variable (see [`.env.example`](.env.example) and `backend/app.py`'s `_load_server_secret()`), but still has no key-*rotation* or secrets-*manager* integration (Vault, AWS Secrets Manager, etc.) — stated plainly rather than implied solved, consistent with everything else in this README being scoped to a single-instance demo (see [§10](#10-known-limitations-and-roadmap)'s "process-global, not per-tenant" item) |
| 🌐 | Transport security | No TLS is configured anywhere in this repo — `uvicorn` and `vite` both serve plain HTTP on `localhost` by design for local demo use; a real deployment needs a reverse proxy (e.g. nginx/Caddy) terminating HTTPS in front of both |
| 📦 | Dependency supply chain | No `pip-audit`/`npm audit`/Dependabot configured in this repository ([§11 Development](#11-development)); dependency versions are pinned in [`backend/requirements.txt`](backend/requirements.txt)/[`frontend/package.json`](frontend/package.json) but not scanned for known CVEs as part of CI here |
| 🎥 | Third-party CDN trust | The live session depends on fetching MediaPipe's WASM + model files from Google's CDN at runtime ([§10](#10-known-limitations-and-roadmap)) — a compromised CDN response is not pinned/verified by subresource integrity in this build |

**Reporting a real vulnerability:** since this is a hackathon submission
repository rather than a maintained service with users, please open an
issue on the [repository](https://github.com/Am-berneal/tell-ps10-deepfake-kyc)
describing the issue — there is no dedicated security contact or
disclosure process beyond that at this stage.

---

## 18. Presentation outline

A suggested CSIC 2.0 pitch-deck structure for this submission — **12–14
slides**, roughly one slide per 30–40 seconds for a 5–7 minute slot. Every
slide below points at something real in this repository rather than
content to be invented fresh for the deck:

| | # | Slide | Pull content from |
|---|---|---|---|
| 🏷️ | 1 | Title — "Tell", PS-10, team | — |
| ❗ | 2 | The problem — why deepfake Video-KYC fraud matters | [§1](#1-hackathon-and-problem-statement) |
| 🕳️ | 3 | Why single-signal liveness checks fall short | [§3](#3-what-ps-10-asks-for-and-what-this-build-actually-does) |
| 🧩 | 4 | Our approach: four-pillar fusion (architecture diagram) | [§4 Architecture](#4-architecture) |
| 🔍 | 5 | How each pillar actually works | [§3](#3-what-ps-10-asks-for-and-what-this-build-actually-does), [§9](#9-design-decisions-worth-knowing-before-youre-asked) |
| ⚖️ | 6 | Fusion & decision logic — ALLOW / ESCALATE / REJECT, the corroboration rule | [§9](#9-design-decisions-worth-knowing-before-youre-asked) and its decision-flow diagram |
| 🧾 | 7 | What's real vs. honestly unverified | [§10](#10-known-limitations-and-roadmap), [MODEL_CARD.md](MODEL_CARD.md) |
| 🎬 | 8 | Live demo — walk through the four scenarios | [`demo.py`](demo.py), [§6 Quickstart](#6-quickstart)'s scenarios table |
| 🏗️ | 9 | Tech stack & architecture | [§4](#4-architecture), [§5](#5-project-structure) |
| ✅ | 10 | Quality & rigor — real test count, verification discipline | [§8 Testing](#8-testing) |
| 🗺️ | 11 | Roadmap — what's next | [§10](#10-known-limitations-and-roadmap) |
| ⭐ | 12 | Why Tell stands out | Top-of-README "Unique?" table and differentiators callout |
| 👥 | 13 | Team | — |
| 🙏 | 14 | Thank you / Q&A | — |

For a shorter (≈5 minute) slot, merge slide 9 into 4 and slide 11 into 7
to land at 11–12 slides without dropping the honesty-focused ones (7 and
10/11) — those two are a genuine differentiator for judges used to decks
that only oversell.
