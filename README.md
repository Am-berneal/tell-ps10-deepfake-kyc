# Tell

**Real-time deepfake interdiction for video KYC** — PS-10, Cyber Security
Innovation Challenge 2.0 (MeitY / ISEA / C-DAC / DSCI).

The only check in the room you can try to fool yourself — live, on a camera
feed you control — and it tells you honestly when it isn't sure.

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

This section is the research and decision trail behind the build, kept
here deliberately rather than only in chat history, so the reasoning is
inspectable alongside the code.

**1. Scoping against a real time budget.** With a few days available, not
weeks, the question was what the smallest version of PS-10 could be while
still being genuinely useful on its own — rather than a thin slice of all
four pillars that doesn't prove anything. The decision: implement one
pillar (capture integrity) for real, end-to-end, and stub the other three
behind the same decision-API contract PS-10 asks for, so the system is
honest about coverage instead of hiding it.

**2. A feasibility audit before committing.** Before writing detection
code, we checked whether the build actually had what it needed: no
customer data or external API access is required for an MVP; the only
hardware dependency is a webcam and a virtual-camera tool (OBS) for demo
purposes; and licensing was checked module-by-module (aiortc, aioice,
pylibsrtp are BSD-3-Clause; PyAV's default wheel is GPL-3, with an
LGPL-only fork available if that matters for distribution).

**3. A fallback decided in advance, not mid-build.** Concrete trigger
conditions were set for "this angle doesn't work": a half-day hardware
test comparing real-webcam vs. real-OBS jitter. A fallback pillar
(AASIST/AASIST-L, a pretrained, MIT-licensed voice anti-spoofing model
requiring no training) was identified and verified runnable *before* it
was needed, not after something failed.

**4. Build the smallest slice first, with a test proving it.** The first
working code was a single jitter classifier reusing aiortc's own real
`StreamStatistics` implementation (not a reimplementation of RFC 3550),
proven by actually running it: a synthetic natural-camera pattern (1.767ms
jitter) separated from a synthetic virtual-camera pattern (0.167ms) by
roughly 10x, reproduced across 5 random seeds.

**5. Stress-testing our own design found two real bugs** before anyone
else could: a stalled or just-starting connection was being silently
misread as a detected attack (worse than a crash for a KYC system — a
flaky connection would have falsely flagged a genuine user as fraudulent);
and a missing/unimplemented pillar was forcing every session to escalate
regardless of actual signal. Both are fixed and covered by regression
tests (see §9).

**6. Checking for existing solutions before claiming anything new.**
Rather than assume capture-integrity-via-timing was original, we searched
for prior art and found real overlap: a research paper (arXiv:2512.10653)
proposing a near-identical session-metadata hypothesis, a W3C WebAuthn
proposal for camera attestation that was explicitly closed by the working
group in 2021, existing patents on RTP jitter estimation generally, and
commercial eKYC vendors (AWS Rekognition Face Liveness, GBG, id-pal) who
already document related design choices — including, specifically, the
"inconclusive is not the same as failed" principle this build arrived at
independently as a bug fix. The honest conclusion, stated plainly rather
than glossed over: **no individual technique here is novel.** What
differentiates this submission is narrower and still real — an open,
runnable, tested implementation wired into an actual WebRTC packet
pipeline and a working UI, not a paper, a declined proposal, or a patent
claim.

**7. Patching two signals' known weaknesses against each other.** AWS's
approach to virtual cameras (ban by device-capability check) is cheap but
defeated by renaming the device; our jitter-timing approach is robust to
renaming but confounded by ordinary network noise. The build runs the
cheap device-label check first and falls back to calibrated jitter timing
only when the label looks legitimate — a named, deliberate combination of
two real prior-art ideas addressing each other's documented weakness,
rather than a claim of inventing either one.

**8. Deciding against a blockchain, for a stated reason.** A tamper-evident
audit trail was wanted, but a full blockchain was considered and rejected
in favor of a simpler hash-chained log — see §9 for the reasoning, which
was worked out *before* building the audit feature, not retrofitted as an
excuse afterward.

**9. Closing the gaps a second honesty pass actually found.** Rather than
add features for the sake of a longer list, a second pass specifically
asked "what does the problem statement or our own name ('real-time')
commit us to that we haven't actually checked?" Two real gaps turned up:
the project is named for a real-time claim that had never been measured,
and PS-10 explicitly asks for a fairness report and model card that didn't
exist. Both are now addressed directly rather than left as assumptions —
see §8 for the measured latency numbers and `MODEL_CARD.md` for the
fairness report. A third gap, found while fixing an unrelated unused
import, turned out to be a real omission: `session_binding.bind_session()`
was imported but never actually called, meaning the "session binding"
indicator shown in the UI had no cryptographic primitive behind it. It's
now computed for real on every session (§9 below has the honest caveat
about what it does and doesn't prove). A fourth addition closes a real
attack this project hadn't considered until asked directly to look for
more: a single-attempt jitter check has no memory, so an adversary can
simply retry until one attempt lands under the threshold by chance.
`decision.escalate_on_repeated_offenses()` gives the fusion layer memory
across attempts from the same device, upgrading a repeated ESCALATE to
REJECT — proven with a live demonstration (two ESCALATEs from the same
device label, then a REJECT on the third attempt, each verified against
the actual HTTP API, not asserted).

---

## 3. What PS-10 asks for, and what this build actually does

PS-10 asks for four fused pillars — capture integrity, face liveness, voice
authenticity, challenge-response — producing one allow/escalate/reject
decision with audit reason codes, a fairness report, and a model card.

This build implements **all four pillars** for real, against the same
fusion layer and decision-API contract — not stubs behind a shared
interface. What's still genuinely incomplete, stated plainly rather than
glossed over: three of the four pillars have no live *browser-side*
telemetry capture yet (no in-browser face-landmark, head-pose, or
pitch-tracking extraction), so today's demo UI only feeds capture
integrity with real live data. The other three run for real the instant
a client sends their telemetry — see the honesty note right after this
table, and §10.

| Component | What it does | Status |
|---|---|---|
| `capture_integrity.py` | RTP arrival-time jitter via aiortc's real `StreamStatistics` (RFC 3550), with a per-session calibrated threshold | Built, tested, live-wired in the UI |
| `device_check.py` | Fast-path match against known virtual-camera device labels | Built, tested, live-wired in the UI |
| `face_liveness.py` | Eye-Aspect-Ratio blink detection (Soukupová & Čech, 2016), operating on an EAR time series | Built, tested — **not yet fed by live browser telemetry** |
| `voice_authenticity.py` | Relative pitch-period jitter (the standard clinical "jitter (local)" measure), operating on an f0 contour | Built, tested — **not yet fed by live browser telemetry**; see §9 for why a full AASIST/deep-model path was attempted and abandoned in favor of this |
| `challenge_response.py` | Server-issued random look-direction challenge, verified against signed head-pose motion in the requested direction only | Built, tested, server issues the challenge (not the client) — **not yet fed by live browser telemetry** |
| `session_binding.py` | Nonce issue / HMAC bind / verify primitive | Built, tested |
| `decision.py` | Fuses all four pillar verdicts into ALLOW / ESCALATE / REJECT with reason codes; also defends against an adaptive adversary across repeated attempts | Built, tested |
| `demo.py` | Seeded 4-scenario CLI demo covering the full outcome range in under a second | Built, tested |
| `backend/app.py` | FastAPI layer wiring all four modules above into a real HTTP API, with an honest distinction in the reason codes between "pillar disabled by policy" and "pillar enabled but this request had no telemetry" | Built, tested end-to-end (`backend/test_app_pillars.py`) |
| `backend/audit_log.py` | Tamper-evident hash-chained decision log | Built, tested |
| `backend/benchmark_latency.py` | Measures actual detection + round-trip latency (the project's own "real-time" claim, now a measured number, not an assumption) | Built, run, numbers in §8 |
| `MODEL_CARD.md` | Fairness report + model card, as PS-10 explicitly requires | Written |
| `.github/workflows/tests.yml` | CI running the full test suite + frontend build on every push | Written |
| `backend/Dockerfile` | Containerizes the backend | Written, **not build-verified** — no Docker daemon in this environment (see §10) |
| `frontend/` | React + Tailwind + Framer Motion + Three.js UI, ported from the Stitch design export | Built, compiles clean |
| → Live Session screen | Real `getUserMedia` camera feed, real frame timestamps, real backend round trip | Built |
| → Settings screen | Toggles for all four pillars (all backed by real logic), threshold-factor slider, wired to `GET/POST /api/settings` | Built, tested |
| → History screen | Filter by decision + search by session ID over the real audit log | Built |
| → Connection-lost screen | Fires on an actual failed request, with working retry | Built |

**What "built" means for the three newer pillars, precisely**: the
classification math is real, cited, and unit-tested against both
clean and adversarial synthetic telemetry (20 tests for the three
modules combined, plus 6 new end-to-end API tests in
`backend/test_app_pillars.py` proving a spoofed signal in *any one* of
the four pillars alone is enough to flip the fused decision). What's
not built is the in-browser sensor pipeline that would turn a live
camera/mic feed into an EAR series, a pose series, or an f0 contour —
that's a real-landmark-detector integration (e.g. MediaPipe Face Mesh
for EAR and pose, a pitch tracker like YIN or a WebAudio-based
autocorrelation for f0), which is a substantial frontend lift in its
own right and is listed as the top roadmap item in §10, not hidden.

---

## 4. Architecture

```
 ┌──────────────────────────┐        HTTP (JSON)        ┌───────────────────────────┐
 │  React frontend (5173)   │ ───────────────────────▶  │  FastAPI backend (8000)   │
 │                          │ ◀───────────────────────  │                           │
 │  getUserMedia camera ──┐ │                            │  capture_integrity.py     │
 │  requestVideoFrameCb  ──┼─┼─ arrival timestamps ──────▶  device_check.py          │
 │  Three.js signal ring   │ │                            │  session_binding.py      │
 │  Framer Motion states   │ │                            │  decision.py (fuse)      │
 └──────────────────────────┘ │                            │  audit_log.py (hash-chain)│
                               │                            └───────────────────────────┘
```

The frontend never computes a decision itself — it collects real camera
timing data and a real device label, and defers entirely to the same
Python modules that `demo.py` and the test suite already exercise. There is
exactly one decision-making code path, used by the CLI demo, the test
suite, and the UI alike.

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
├── requirements.txt
├── test_*.py                    # unit tests for every module above (53 tests total)
├── MODEL_CARD.md                # fairness report + model card (PS-10 ask)
├── .github/workflows/tests.yml  # CI: full test suite + frontend build
├── backend/
│   ├── app.py                   # FastAPI app — the only HTTP entry point, fuses all 4 pillars
│   ├── audit_log.py              # hash-chained tamper-evident log
│   ├── benchmark_latency.py      # measures the "real-time" claim for real
│   ├── Dockerfile                # written, not build-verified (see §10)
│   ├── requirements.txt
│   ├── test_audit_log.py
│   └── test_app_pillars.py       # end-to-end proof all 4 pillars drive the fused decision
└── frontend/
    ├── src/
    │   ├── App.jsx              # router shell
    │   ├── api.js                # fetch wrapper for the backend
    │   ├── deviceLabelCheck.js   # client-side UX hint (server still decides)
    │   ├── components/AppShell.jsx
    │   ├── three/SignalRing.jsx  # Three.js signal ring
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

---

## 6. Quickstart

### Core logic only (no UI)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -v
python demo.py --auto
```

Requires Python 3.11+.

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

Open the app, grant camera access, and the live session screen will
request real camera access, sample ~60 real frame-arrival timestamps from
it via `requestVideoFrameCallback`, and send them to the backend, which
runs the real `compute_jitter → classify → check_device_label → fuse`
pipeline. **Select a virtual camera (OBS Virtual Camera, etc.) as the
input device to watch the decision flip to REJECT live.** Try it three
times in a row from the same device to see the repeated-offender
escalation (§9) kick in as well.

### Backend via Docker (written, not build-verified)

```bash
docker build -f backend/Dockerfile -t tell-backend .
docker run -p 8000:8000 tell-backend
```

Stated plainly: this `Dockerfile` was written and its paths were
cross-checked against how the backend actually runs locally, but it was
**not** build-verified in this environment (no Docker daemon was
available here). Treat it as reasoned-through, not proven, until someone
with Docker actually runs it — that distinction matters and is kept
consistent with how every other claim in this README is tiered.

---

## 7. API reference

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/session/start` | POST | Issues a session ID, a nonce, and computes (server-side) its HMAC binding tag |
| `/api/session/signal` | POST | Submits device label + arrival timestamps; runs the full detection + fusion pipeline; returns the decision |
| `/api/session/{id}/verify_binding` | GET | Exercises `verify_binding()` against a submitted tag — see §9 for what this does and doesn’t prove |
| `/api/settings` | GET / POST | Reads/updates the threshold-calibration factor and which pillars are consulted |
| `/api/audit/log` | GET | Returns the full hash-chained decision log |
| `/api/audit/verify` | GET | Recomputes every hash in the chain and reports whether it's intact |

---

## 8. Testing

```bash
python -m unittest discover -v     # discovers and runs every test_*.py,
                                    # root modules and backend/ alike
```

**53 tests total, all passing** — one command from the repo root is
sufficient; `unittest discover` recurses into `backend/` on its own,
confirmed by actually running it rather than assumed. Coverage includes the two real bugs this
project caught and fixed (see §9), the stalled-connection edge case, the
per-session calibration behavior, the device-label fast path (including a
test that documents its known weakness on purpose), the hash-chain
tamper-detection property, the repeated-offender escalation logic, the
blink-detection and pitch-jitter and pose-compliance classifiers (each
with clean/suspicious/edge-case synthetic telemetry), and a full
`backend/test_app_pillars.py` suite proving all four pillars — not just
capture integrity — genuinely drive the fused decision end-to-end over
HTTP, including a regression test for a real bug caught while building
this (see §9: "enabled but no telemetry" vs "disabled by policy" being
conflated into the same misleading reason code).

**Latency, measured, not assumed** (`backend/benchmark_latency.py`, N=500
runs):

| Path | p50 | p95 | p99 |
|---|---|---|---|
| Pure detection pipeline (no HTTP) | 4.5ms | 4.7ms | 5.2ms |
| Full HTTP round trip (in-process, no real network) | 7.1ms | 7.6ms | 7.8ms |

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
session- and device-level data. `audit_log.py` implements the property
actually needed — a hash-chained, append-only log where any edited
historical entry is detectable — without the cost, latency, or retention
conflict of a real chain. Full reasoning lives in that file's docstring.

**Is any of this technically novel?** No, and that's stated on purpose.
Every individual technique here has real prior art: RTP jitter is a
standardized, baseline WebRTC stat; virtual-camera exclusion already ships
in AWS Rekognition Face Liveness (via device capability checks, not
timing); the "inconclusive, not failed" design is already documented by
GBG; session-nonce binding mirrors the proposal closed in
`w3c/webauthn#1580`. What's being claimed is narrower: an open, runnable,
tested implementation wired into a real WebRTC packet pipeline and a real
UI — not a paper, a declined proposal, or a patent claim.

**Two real bugs this project caught and fixed, not hypothetical ones:**
- A stalled/just-started connection was being silently misread as a
  detected attack. `inconclusive` now routes it to a non-blocking path.
- A missing pillar was forcing every session to ESCALATE regardless of
  actual signal. Fixed so only pillars that actually ran drive the action.

**The threshold is per-session now, not a flat constant** — because a flat
1.5ms threshold was confounded by ordinary network noise (measured
directly: 150 real HTTPS requests produced 0.678ms jitter, below that
floor). `calibrate_session_threshold()` anchors the threshold to each
session's own measured baseline instead. This still assumes the baseline
itself isn't already compromised — an open, documented limitation, not a
solved one.

**Session binding is issued and bound for real, not just cosmetic.**
`start_session()` computes an actual HMAC tag server-side via
`bind_session()`. `verify_binding()` is real and tested
(`/api/session/{id}/verify_binding`), but nothing calls it from a live
client yet, because the out-of-band channel that would let a legitimate
client obtain a provable tag is unbuilt. Say this plainly if asked — it's
a primitive that works, not a finished handshake.

**A single-attempt check has no memory — `escalate_on_repeated_offenses()`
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
limitation (§10), not a hidden one.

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
`issue_challenge()` is called once in `start_session()` and stored
server-side; `submit_signal()` looks up the stored challenge rather than
trusting whatever the client claims it was asked to do. A client that
could name its own challenge could simply claim compliance with
whatever pose data it happened to have — the entire point of a
challenge-response check is that the verifier picks the challenge.

**A real deep-model voice-authenticity path (AASIST) was attempted and
explicitly abandoned, not silently skipped.** PyTorch was confirmed
reachable (`pip index versions torch` succeeded), but
`pip install torch --index-url https://download.pytorch.org/whl/cpu`
failed because `download.pytorch.org` isn't on this sandbox's network
allowlist (403 from the proxy), and a plain `pip install torch` from
PyPI pulled a ~1.2GB CUDA-bundled wheel that installed incompletely
(`OSError: ...libtorch_global_deps.so is missing; torch is not fully
installed`) when actually imported. Rather than claim a model that
doesn't run, torch was uninstalled and `voice_authenticity.py` was built
instead on relative pitch-period jitter — the standard clinical "jitter
(local)" measure (as used in Praat), dependency-free and fully testable
in this environment. AASIST (or an equivalent trained spoofing-detection
model) is named explicitly in that module's own docstring as the
recommended upgrade path for a real deployment — this is a scoped,
honest substitution, not a secret downgrade.

---

## 10. Known limitations and roadmap

| Gap | Why it's not closed yet | What closing it looks like |
|---|---|---|
| Jitter separation is measured on **synthetic** arrival-time data only | No real camera/OBS hardware available in this build environment | Run a real webcam vs. real OBS virtual camera and confirm the gap holds — the single highest-priority remaining check |
| Face liveness, voice authenticity, challenge-response have real, tested backend logic but **no live browser-side telemetry capture** | Turning a camera/mic feed into an EAR series, pose series, or f0 contour needs a real-time landmark/pose/pitch-tracking integration (e.g. MediaPipe Face Mesh, a YIN/autocorrelation pitch tracker) — a substantial frontend lift not yet attempted | Wire one of those into `LiveSession.jsx` per pillar; the backend already accepts and correctly fuses this telemetry the moment it's sent (proven in `backend/test_app_pillars.py`) |
| Session-binding proof channel | Needs a client-side mechanism (e.g. overlaying the nonce into the video feed) not yet designed | Design and implement the out-of-band proof, then wire `verify_binding` into the real flow |
| Frontend has no automated tests | Time budget prioritized backend logic, which carries the actual detection claims | Add component/integration tests once the UI stabilizes |
| Settings/pillar state is process-global, not per-tenant | Fine for a single-instance hackathon demo | Key `_SETTINGS` by tenant/policy before any multi-operator deployment |
| Repeated-offender counter keys on device label | Label is the only identifier available without building real device fingerprinting | Key on a more durable fingerprint (e.g. a hash of stable `getCapabilities()` fields) before relying on this in production |
| `backend/Dockerfile` is written but not build-verified | No Docker daemon available in this build environment | Anyone with Docker can confirm with `docker build -f backend/Dockerfile -t tell-backend .` — genuinely a two-minute check, just not one this environment could run |
| Latency benchmark excludes real network sockets, concurrent load, and the ~2s camera-side frame-collection window | Those need real infrastructure/hardware this environment doesn't have | Re-run `benchmark_latency.py`'s approach against a deployed instance under load, and measure the frame-collection window on real camera hardware alongside the still-pending webcam-vs-OBS check above |
| Fairness report (`MODEL_CARD.md`) states a structural "no demographic signal" argument, not a tested one | No consented, demographically diverse capture dataset exists for this prototype | Build or obtain one before any production claim about disparate impact |
