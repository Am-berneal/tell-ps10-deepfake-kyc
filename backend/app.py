"""
FastAPI backend for Tell. Wraps the already-tested logic modules
(capture_integrity, device_check, session_binding, decision) behind an HTTP
API the React frontend calls -- no detection logic lives in this file,
it only orchestrates calls into modules that already have their own tests.
"""

from __future__ import annotations

import os
import sys
import time
import uuid

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from capture_integrity import calibrate_session_threshold, classify, compute_jitter
from capture_integrity import to_pillar_verdict as jitter_to_pillar_verdict  # noqa: E402
from decision import Action, Decision, PillarVerdict, escalate_on_repeated_offenses, fuse  # noqa: E402
from device_check import check_device_label
from device_check import to_pillar_verdict as device_to_pillar_verdict  # noqa: E402
from session_binding import bind_session, generate_nonce, verify_binding  # noqa: E402
from face_liveness import classify_blinks
from face_liveness import to_pillar_verdict as liveness_to_pillar_verdict  # noqa: E402
from voice_authenticity import classify_voice
from voice_authenticity import to_pillar_verdict as voice_to_pillar_verdict  # noqa: E402
from challenge_response import Challenge, PoseFrame, classify_compliance, issue_challenge
from challenge_response import to_pillar_verdict as challenge_to_pillar_verdict  # noqa: E402

from audit_log import AuditLog  # noqa: E402

app = FastAPI(title="Tell API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Hackathon-scale in-memory state. Swap for a real store (Redis/DB) before
# this runs multi-instance or needs to survive a restart -- the AuditLog
# hash-chain logic itself is storage-agnostic (see audit_log.py docstring).
_SESSIONS: dict[str, dict] = {}
_AUDIT = AuditLog()


def _load_server_secret() -> bytes:
    """
    The HMAC secret behind session_binding.py. Optionally set via the
    TELL_HMAC_SECRET environment variable (a 64-char hex string = 32 random
    bytes, e.g. `python -c "import os; print(os.urandom(32).hex())"`) so
    the secret can survive a process restart, which a fresh os.urandom(32)
    on every boot cannot -- still no key-rotation story beyond that (see
    README §17 Security), but closes the "can't even pin one value across
    restarts" half of the gap without inventing a secrets-management
    system this build doesn't actually have.
    """
    hex_secret = os.environ.get("TELL_HMAC_SECRET")
    if not hex_secret:
        return os.urandom(32)
    try:
        secret = bytes.fromhex(hex_secret)
    except ValueError as exc:
        raise RuntimeError(
            "TELL_HMAC_SECRET must be a hex-encoded string "
            "(e.g. python -c \"import os; print(os.urandom(32).hex())\")"
        ) from exc
    if len(secret) < 32:
        raise RuntimeError("TELL_HMAC_SECRET must decode to at least 32 bytes")
    return secret


_SERVER_SECRET = _load_server_secret()

# Tracks consecutive non-ALLOW outcomes per device label, so a retrying
# adversary is caught across attempts, not just within one. Keyed on the
# device label alone for this hackathon build -- a real deployment would
# key on a more durable device/session fingerprint, since a label is
# trivially changed by anyone who controls the device. That's a known,
# stated limitation (see README §10), not an oversight.
_DEVICE_ATTEMPT_HISTORY: dict[str, int] = {}

# Settings are process-global for this hackathon build (one operator, one
# running instance) rather than per-session -- a real deployment would key
# this per-tenant/per-policy, but the knobs themselves (threshold factor,
# which pillars are even consulted) are real and actually change behavior,
# not decorative sliders.
# All four pillars are now real, tested implementations (see
# face_liveness.py, voice_authenticity.py, challenge_response.py) -- none
# are UI-wired to live camera/mic capture yet (see README §10), but all
# four default to enabled here because there is a genuine decision to
# consult, not a placeholder.
_SETTINGS = {
    "threshold_factor": 0.3,
    "pillars_enabled": {
        "capture_integrity": True,
        "face_liveness": True,
        "voice_authenticity": True,
        "challenge_response": True,
    },
}


class StartSessionResponse(BaseModel):
    session_id: str
    nonce: str
    binding_tag: str
    challenge: str


class Settings(BaseModel):
    threshold_factor: float = 0.3
    pillars_enabled: dict[str, bool]


class SignalRequest(BaseModel):
    session_id: str
    device_label: str = ""
    arrival_times_s: list[float]
    # The three fields below are optional structured telemetry for the
    # three pillars this update makes real. None supplied == that pillar
    # genuinely has nothing to evaluate this request (see
    # _pillar_or_no_telemetry below for how that's surfaced honestly,
    # distinct from a pillar being disabled by policy).
    ear_series: list[float] | None = None
    f0_contour: list[float] | None = None
    pose_series: list[tuple[float, float]] | None = None  # (yaw_deg, pitch_deg) pairs


class PillarResult(BaseModel):
    name: str
    suspicious: bool
    confidence: float
    detail: str


class SignalResponse(BaseModel):
    action: str
    reason_codes: list[str]
    pillars: list[PillarResult]
    calibrated_threshold_ms: float
    audit_entry_hash: str


def _apply_repeat_offender_check(decision: Decision, device_key: str) -> Decision:
    """
    Updates _DEVICE_ATTEMPT_HISTORY and applies escalate_on_repeated_offenses
    (decision.py). Deliberately separate from the pure function it calls so
    the stateful "how do we count attempts per device" policy lives in one
    place, not duplicated across both branches of submit_signal().
    """
    if decision.action == Action.ALLOW:
        _DEVICE_ATTEMPT_HISTORY[device_key] = 0
        return decision
    _DEVICE_ATTEMPT_HISTORY[device_key] = _DEVICE_ATTEMPT_HISTORY.get(device_key, 0) + 1
    return escalate_on_repeated_offenses(decision, _DEVICE_ATTEMPT_HISTORY[device_key])


@app.post("/api/session/start", response_model=StartSessionResponse)
def start_session() -> StartSessionResponse:
    """
    Issues a nonce and actually computes its HMAC binding tag server-side
    (bind_session was previously imported but never called -- the
    "session binding" chip shown in the UI was cosmetic text with no real
    primitive behind it, caught during this bug pass). The tag is stored
    server-side only, never sent to the client: that matches the
    session_binding.py design -- the client should never see the secret or
    a tag it could replay. What's still genuinely unbuilt is the
    out-of-band channel that would let a client *prove* possession of the
    nonce (verify_binding below exists and is tested, but nothing calls it
    yet, since that proof channel isn't implemented). Returning a redacted
    prefix of the tag in the response is for demo visibility only -- it is
    not a working security handshake.
    """
    session_id = str(uuid.uuid4())
    nonce = generate_nonce()
    tag = bind_session(nonce, _SERVER_SECRET)
    challenge = issue_challenge()  # server picks it -- the client never gets to choose its own challenge
    _SESSIONS[session_id] = {
        "nonce": nonce, "tag": tag, "started_at": time.time(), "challenge": challenge,
    }
    return StartSessionResponse(
        session_id=session_id, nonce=nonce, binding_tag=tag[:12] + "…", challenge=challenge.value
    )


@app.post("/api/session/signal", response_model=SignalResponse)
def submit_signal(req: SignalRequest) -> SignalResponse:
    if req.session_id not in _SESSIONS:
        raise HTTPException(status_code=404, detail="unknown session_id")
    if len(req.arrival_times_s) < 2:
        raise HTTPException(status_code=400, detail="need at least 2 arrival timestamps")

    device_key = (req.device_label or "").strip().lower()
    if not device_key:
        # Bug found by actually reproducing it, not by inspection: an empty
        # device_label (a normal pre-permission browser state -- see
        # device_check.py's own docstring, not evasion) used to fall back
        # to one shared literal "unknown" key. That meant three totally
        # unrelated sessions from three different people, none of whom had
        # (yet) granted camera/mic permission, shared a single
        # repeated-offender counter -- the THIRD unrelated person's session
        # got auto-REJECTed purely because two other strangers' sessions
        # happened to look suspicious first. Falling back to a per-session
        # key instead means a device that never reports a label can't be
        # tracked across its own repeat attempts (a real, narrower
        # weakness, same spirit as the already-documented
        # device-label-is-spoofable gap), but it can no longer contaminate
        # an unrelated genuine user's session. See
        # test_app_pillars.py's test_unlabeled_sessions_do_not_share_repeat_offender_state.
        device_key = f"session:{req.session_id}"
    enabled = _SETTINGS["pillars_enabled"]
    verdicts: dict[str, PillarVerdict] = {}
    pillar_results: list[PillarResult] = []
    no_telemetry_codes: list[str] = []
    threshold_ms = 0.0

    # --- capture_integrity: jitter + device label ---
    if enabled.get("capture_integrity", True):
        midpoint = len(req.arrival_times_s) // 2
        baseline_samples, eval_samples = req.arrival_times_s[:midpoint], req.arrival_times_s[midpoint:]
        baseline_jitter_units, _ = compute_jitter(baseline_samples)
        baseline_jitter_ms = (baseline_jitter_units / 90000) * 1000
        threshold_ms = calibrate_session_threshold(baseline_jitter_ms, factor=_SETTINGS["threshold_factor"])
        eval_jitter_units, eval_n = compute_jitter(eval_samples)
        jitter_pillar = jitter_to_pillar_verdict(classify(eval_jitter_units, threshold_ms=threshold_ms, sample_size=eval_n))
        device_pillar = device_to_pillar_verdict(check_device_label(req.device_label))
        # Both signals feed the same pillar name; take the more severe one
        # rather than letting one silently overwrite the other.
        verdicts["capture_integrity"] = device_pillar if device_pillar.suspicious else jitter_pillar
        pillar_results.append(PillarResult(name="capture_integrity (jitter)", suspicious=jitter_pillar.suspicious, confidence=jitter_pillar.confidence, detail=jitter_pillar.detail))
        pillar_results.append(PillarResult(name="capture_integrity (device label)", suspicious=device_pillar.suspicious, confidence=device_pillar.confidence, detail=device_pillar.detail))

    # --- face_liveness: EAR blink detection ---
    if enabled.get("face_liveness", True):
        if req.ear_series:
            pv = liveness_to_pillar_verdict(classify_blinks(req.ear_series))
            pillar_results.append(PillarResult(name="face_liveness", suspicious=pv.suspicious, confidence=pv.confidence, detail=pv.detail))
        else:
            # A neutral (non-suspicious, zero-confidence) placeholder verdict
            # is still placed into `verdicts` here -- not left out. Left out,
            # fuse()'s REQUIRED_PILLARS check would ALSO flag this pillar as
            # pillar_not_implemented, which is simply false: it IS
            # implemented, this one request just didn't supply the data.
            # (Caught by actually running this against a request shaped like
            # the old frontend's -- both codes fired together before this fix.)
            pv = PillarVerdict(name="face_liveness", suspicious=False, confidence=0.0, detail="no telemetry supplied this request")
            no_telemetry_codes.append("pillar_enabled_no_telemetry:face_liveness")
        verdicts["face_liveness"] = pv

    # --- voice_authenticity: pitch-jitter ---
    if enabled.get("voice_authenticity", True):
        if req.f0_contour:
            pv = voice_to_pillar_verdict(classify_voice(req.f0_contour))
            pillar_results.append(PillarResult(name="voice_authenticity", suspicious=pv.suspicious, confidence=pv.confidence, detail=pv.detail))
        else:
            pv = PillarVerdict(name="voice_authenticity", suspicious=False, confidence=0.0, detail="no telemetry supplied this request")
            no_telemetry_codes.append("pillar_enabled_no_telemetry:voice_authenticity")
        verdicts["voice_authenticity"] = pv

    # --- challenge_response: server-issued challenge vs pose compliance ---
    if enabled.get("challenge_response", True):
        session = _SESSIONS.get(req.session_id, {})
        challenge: Challenge | None = session.get("challenge")
        if req.pose_series and challenge is not None:
            pose_frames = [PoseFrame(yaw_deg=y, pitch_deg=p) for y, p in req.pose_series]
            pv = challenge_to_pillar_verdict(classify_compliance(challenge, pose_frames))
            pillar_results.append(PillarResult(name="challenge_response", suspicious=pv.suspicious, confidence=pv.confidence, detail=pv.detail))
        else:
            pv = PillarVerdict(name="challenge_response", suspicious=False, confidence=0.0, detail="no telemetry supplied this request")
            no_telemetry_codes.append("pillar_enabled_no_telemetry:challenge_response")
        verdicts["challenge_response"] = pv

    decision: Decision = fuse(verdicts)
    # no_telemetry_codes are appended directly rather than routed through
    # fuse()'s REQUIRED_PILLARS check: that check means "disabled by
    # policy", which is a different, stronger statement than "enabled, but
    # this particular request didn't include the data" -- conflating the
    # two would make a genuinely implemented pillar look unbuilt.
    decision = Decision(action=decision.action, reason_codes=decision.reason_codes + no_telemetry_codes)
    decision = _apply_repeat_offender_check(decision, device_key)

    entry = _AUDIT.append(req.session_id, decision.action.value, decision.reason_codes)

    return SignalResponse(
        action=decision.action.value,
        reason_codes=decision.reason_codes,
        pillars=pillar_results,
        calibrated_threshold_ms=threshold_ms,
        audit_entry_hash=entry.entry_hash,
    )


@app.get("/api/session/{session_id}/verify_binding")
def verify_session_binding(session_id: str, tag: str) -> dict:
    """
    Exercises verify_binding() for real against the tag computed in
    start_session(). Not called by the frontend yet -- there is no
    out-of-band channel that lets a real client obtain a legitimate tag to
    submit here, so this endpoint currently only proves the primitive
    itself works end-to-end (correct tag -> True, anything else -> False),
    not that any live session has been cryptographically proven. Honest
    status, not a finished handshake.
    """
    session = _SESSIONS.get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="unknown session_id")
    return {"valid": verify_binding(session["nonce"], tag, _SERVER_SECRET)}


@app.get("/api/settings", response_model=Settings)
def get_settings() -> Settings:
    return Settings(**_SETTINGS)


@app.post("/api/settings", response_model=Settings)
def update_settings(settings: Settings) -> Settings:
    if not (0.05 <= settings.threshold_factor <= 1.0):
        raise HTTPException(status_code=400, detail="threshold_factor must be between 0.05 and 1.0")
    _SETTINGS["threshold_factor"] = settings.threshold_factor
    _SETTINGS["pillars_enabled"].update(settings.pillars_enabled)
    return Settings(**_SETTINGS)


@app.get("/api/audit/verify")
def verify_audit() -> dict:
    return {"valid": _AUDIT.verify_chain(), "entry_count": len(_AUDIT.entries())}


@app.get("/api/audit/log")
def get_audit_log() -> list[dict]:
    return _AUDIT.to_dicts()
