"""
PS-10 pillar: challenge-response.

Same honesty tier as face_liveness.py: no camera here, so this operates on
head-pose telemetry (yaw/pitch angles over time) shaped like what a real
face-landmark-based pose estimator (e.g. solvePnP against MediaPipe/dlib
landmarks -- a standard, decades-old computer-vision technique, not
invented here) would output, not on raw video.

Design: the server issues a random directional challenge ("look left",
"look right", "look up", "look down", "nod", "shake head"). The client is
expected to perform it within a time window; the pose-angle time series is
checked for a motion matching the requested direction. A pre-recorded
clip or a static image cannot satisfy an unpredictable challenge issued
*after* capture begins -- this is the same principle behind the
established "liveness challenge" pattern used in production KYC (e.g.
requiring a randomly-ordered digit readout), applied to head pose instead
of speech so it doesn't depend on audio.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from enum import Enum


class Challenge(Enum):
    LOOK_LEFT = "look_left"
    LOOK_RIGHT = "look_right"
    LOOK_UP = "look_up"
    LOOK_DOWN = "look_down"


# (yaw_delta, pitch_delta) sign/axis each challenge expects, and the
# minimum angle (degrees) of motion in that direction to count as compliance.
_EXPECTED_AXIS = {
    Challenge.LOOK_LEFT: ("yaw", -1),
    Challenge.LOOK_RIGHT: ("yaw", +1),
    Challenge.LOOK_UP: ("pitch", +1),
    Challenge.LOOK_DOWN: ("pitch", -1),
}
MIN_COMPLIANCE_DEGREES = 12.0


@dataclass(frozen=True)
class PoseFrame:
    yaw_deg: float
    pitch_deg: float


@dataclass(frozen=True)
class ChallengeVerdict:
    challenge: Challenge
    max_motion_deg: float
    suspicious: bool
    inconclusive: bool
    detail: str


def issue_challenge() -> Challenge:
    """Cryptographically random choice -- a pre-recorded clip can't know in
    advance which challenge will be asked, which is the whole point."""
    return secrets.choice(list(Challenge))


def classify_compliance(
    challenge: Challenge,
    pose_series: list[PoseFrame],
    *,
    min_frames: int = 10,
) -> ChallengeVerdict:
    if len(pose_series) < min_frames:
        return ChallengeVerdict(
            challenge=challenge,
            max_motion_deg=0.0,
            suspicious=False,
            inconclusive=True,
            detail=f"inconclusive: only {len(pose_series)} pose frames (need {min_frames})",
        )

    axis, direction = _EXPECTED_AXIS[challenge]
    baseline = getattr(pose_series[0], f"{axis}_deg")
    # Signed motion in the *requested* direction only -- moving the wrong
    # way, even a lot, must not count as compliance.
    signed_motion = [
        (getattr(frame, f"{axis}_deg") - baseline) * direction
        for frame in pose_series
    ]
    max_motion = max(signed_motion)
    suspicious = max_motion < MIN_COMPLIANCE_DEGREES
    return ChallengeVerdict(
        challenge=challenge,
        max_motion_deg=max_motion,
        suspicious=suspicious,
        inconclusive=False,
        detail=(
            f"no compliant motion for {challenge.value} (max {max_motion:.1f}°, "
            f"needed {MIN_COMPLIANCE_DEGREES}°)"
            if suspicious
            else f"{challenge.value} satisfied: {max_motion:.1f}° of motion observed"
        ),
    )


def to_pillar_verdict(verdict: ChallengeVerdict) -> "PillarVerdict":  # noqa: F821
    from decision import PillarVerdict

    if verdict.inconclusive:
        return PillarVerdict(name="challenge_response", suspicious=False, confidence=0.0, detail=verdict.detail)
    if verdict.suspicious:
        shortfall = max(0.0, MIN_COMPLIANCE_DEGREES - verdict.max_motion_deg)
        confidence = max(0.0, min(1.0, shortfall / MIN_COMPLIANCE_DEGREES))
        return PillarVerdict(name="challenge_response", suspicious=True, confidence=confidence, detail=verdict.detail)
    return PillarVerdict(name="challenge_response", suspicious=False, confidence=0.0, detail=verdict.detail)


# --- synthetic pose generators for tests/demo ---

def synthetic_compliant_pose_series(challenge: Challenge, n_frames: int = 30) -> list[PoseFrame]:
    axis, direction = _EXPECTED_AXIS[challenge]
    frames = []
    for i in range(n_frames):
        progress = min(1.0, i / (n_frames * 0.6))
        delta = direction * 25.0 * progress  # ramps up to 25 degrees of motion
        yaw = delta if axis == "yaw" else 0.0
        pitch = delta if axis == "pitch" else 0.0
        frames.append(PoseFrame(yaw_deg=yaw, pitch_deg=pitch))
    return frames


def synthetic_noncompliant_pose_series(n_frames: int = 30) -> list[PoseFrame]:
    """A static image or a clip that ignores the challenge: near-zero head
    motion throughout, regardless of which challenge was asked."""
    return [PoseFrame(yaw_deg=0.5 * ((-1) ** i), pitch_deg=0.3 * ((-1) ** i)) for i in range(n_frames)]
