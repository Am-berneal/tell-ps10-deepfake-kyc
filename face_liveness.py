"""
PS-10 pillar: face liveness.

Honesty note up front, same tier as capture_integrity.py: this sandbox has
no camera, so there is no raw video to run a face detector against here.
What IS real: the algorithm below, and its validation against synthetic
telemetry shaped like what a real face-landmark detector (e.g. MediaPipe
Face Mesh or dlib's 68-point model) would output. The gap this leaves is
named plainly in README (and mirrors the exact gap capture_integrity.py
already had before any real webcam test): this has never been run against
a real face.

Technique: Eye Aspect Ratio (EAR) blink detection, from Soukupová & Čech,
"Real-Time Eye Blink Detection using Facial Landmarks" (2016). This is a
real, citable, widely-used rule-based liveness signal -- not invented here
-- chosen deliberately over a trained model for the same reason capture
integrity used a rule-based classifier: no training data, no training
time, and a fully inspectable decision boundary.

EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)
for the 6 landmarks around one eye (p1..p6, per the paper's numbering).
A static photo, a paused video frame, or a replayed clip with no blink
event will show an EAR series that stays flat; a live human blinks every
2-10 seconds on average, each blink reads as a sharp, brief EAR dip.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

EAR_BLINK_THRESHOLD = 0.21  # per the original paper's reported working range
MIN_BLINK_FRAMES = 1
MAX_BLINK_FRAMES = 6  # a dip lasting longer than this looks like eye closure/occlusion, not a blink


@dataclass(frozen=True)
class LivenessVerdict:
    blink_count: int
    frame_count: int
    suspicious: bool  # True = no blink observed over the window (liveness NOT confirmed)
    inconclusive: bool  # too few frames to say either way
    detail: str


def _count_blinks(ear_series: list[float], threshold: float) -> int:
    """Counts EAR dips below `threshold` that last between
    MIN_BLINK_FRAMES and MAX_BLINK_FRAMES frames -- the same bounded-run
    detection the original paper uses to distinguish a blink from noise
    (too short) or sustained eye closure/occlusion (too long)."""
    blinks = 0
    run_length = 0
    for value in ear_series:
        if value < threshold:
            run_length += 1
        else:
            if MIN_BLINK_FRAMES <= run_length <= MAX_BLINK_FRAMES:
                blinks += 1
            run_length = 0
    if MIN_BLINK_FRAMES <= run_length <= MAX_BLINK_FRAMES:
        blinks += 1
    return blinks


def classify_blinks(
    ear_series: list[float],
    *,
    threshold: float = EAR_BLINK_THRESHOLD,
    min_frames_for_verdict: int = 30,  # ~1 second at 30fps -- shorter than that, a real
                                        # human could plausibly not have blinked yet
) -> LivenessVerdict:
    frame_count = len(ear_series)
    if frame_count < min_frames_for_verdict:
        return LivenessVerdict(
            blink_count=0,
            frame_count=frame_count,
            suspicious=False,
            inconclusive=True,
            detail=f"inconclusive: only {frame_count} frames (need {min_frames_for_verdict})",
        )
    blinks = _count_blinks(ear_series, threshold)
    suspicious = blinks == 0
    return LivenessVerdict(
        blink_count=blinks,
        frame_count=frame_count,
        suspicious=suspicious,
        inconclusive=False,
        detail=(
            "no blink observed over the window"
            if suspicious
            else f"{blinks} blink(s) observed over {frame_count} frames"
        ),
    )


def to_pillar_verdict(verdict: LivenessVerdict) -> "PillarVerdict":  # noqa: F821
    """Bridge to decision.PillarVerdict, same pattern as the other pillars."""
    from decision import PillarVerdict

    if verdict.inconclusive:
        return PillarVerdict(name="face_liveness", suspicious=False, confidence=0.0, detail=verdict.detail)
    if verdict.suspicious:
        # Confidence scales with how long the window ran with zero blinks --
        # a 1-second window with no blink is unremarkable (humans don't
        # blink on a fixed clock); a 10-second window with zero blinks is a
        # much stronger signal of a static or replayed feed.
        seconds = verdict.frame_count / 30
        confidence = max(0.0, min(1.0, (seconds - 1) / 9))
        return PillarVerdict(name="face_liveness", suspicious=True, confidence=confidence, detail=verdict.detail)
    return PillarVerdict(name="face_liveness", suspicious=False, confidence=0.0, detail=verdict.detail)


# --- synthetic EAR generators for tests/demo, mirroring capture_integrity's
# --- synthetic-arrival-time generators in spirit: real math, fake data. ---

def synthetic_live_ear_series(n_frames: int = 90, blink_every_frames: int = 45, fps: int = 30) -> list[float]:
    """A plausible live-human EAR series: baseline ~0.3 with natural noise,
    dipping below threshold briefly at regular blink intervals."""
    series = []
    for i in range(n_frames):
        phase = i % blink_every_frames
        if phase < 3:  # a 3-frame blink dip
            series.append(0.08 + 0.02 * math.sin(phase))
        else:
            series.append(0.30 + 0.015 * math.sin(i * 0.3))
    return series


def synthetic_static_ear_series(n_frames: int = 90) -> list[float]:
    """A static photo or frozen/replayed frame: EAR stays essentially flat,
    never dipping -- no blink event ever occurs."""
    return [0.29 + 0.004 * math.sin(i * 0.1) for i in range(n_frames)]
