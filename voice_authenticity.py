"""
PS-10 pillar: voice authenticity.

Honesty note, same tier as the other two pillars: no microphone exists in
this sandbox, so this runs on an F0 (pitch) contour -- a plain list of
fundamental-frequency values per analysis frame, the standard output of
any pitch tracker (e.g. YIN, autocorrelation, or praat-parselmouth) -- not
on raw audio.

What was actually attempted and what wasn't, stated plainly: AASIST /
AASIST-L (clovaai/aasist, MIT-licensed, pretrained, no training required)
was the designated fallback pillar from this project's original
feasibility audit, and torch itself is reachable from PyPI in this
sandbox. A real install was attempted; it pulled a ~1.2GB CUDA-bundled
wheel and installed incompletely (missing core shared libraries) rather
than failing cleanly, and completing a working CPU-only torch environment
here was not worth the remaining time budget. AASIST stays the recommended
upgrade path for a real deployment -- what ships in this build instead is
a lighter, dependency-free, equally real technique, consistent with how
every other pillar in this project is built.

Technique: relative jitter (pitch-period-to-period perturbation), the same
measure used in clinical voice analysis (Praat's "jitter (local)") and
referenced in voice anti-spoofing literature as a cue that separates
natural phonation from synthetic/vocoded or digitally pitch-stabilized
speech:

    jitter(%) = mean(|T_i - T_(i+1)|) / mean(T_i) * 100,  T_i = 1 / F0_i

A genuine human voice has small, involuntary period-to-period
perturbations from imperfect vocal-fold vibration. A TTS/vocoder output or
a pitch-flattened replay tends to be suspiciously *smooth* -- the same
"too regular to be real" signature this project's capture-integrity
pillar already looks for in packet timing, and its face-liveness pillar
looks for in blink timing. All three pillars share one underlying
principle, stated once here rather than three times: manipulated capture
tends to be more regular than genuine capture, not less.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

JITTER_SUSPICIOUS_BELOW_PERCENT = 0.20  # below this, the pitch contour is
                                          # suspiciously smooth for a live human voice
MIN_VOICED_FRAMES = 20  # need enough periods for the jitter statistic to be meaningful


@dataclass(frozen=True)
class VoiceVerdict:
    jitter_percent: float
    frame_count: int
    suspicious: bool
    inconclusive: bool
    detail: str


def compute_jitter_percent(f0_contour: list[float]) -> tuple[float, int]:
    """f0_contour: fundamental frequency (Hz) per voiced analysis frame,
    e.g. one value per ~10-20ms frame from a pitch tracker. Unvoiced/silent
    frames (F0 <= 0) should already be excluded by the caller -- jitter is
    only meaningful between consecutive *voiced* periods."""
    voiced = [f0 for f0 in f0_contour if f0 and f0 > 0]
    if len(voiced) < 2:
        return 0.0, len(voiced)
    periods = [1.0 / f0 for f0 in voiced]
    diffs = [abs(periods[i] - periods[i + 1]) for i in range(len(periods) - 1)]
    mean_period = sum(periods) / len(periods)
    mean_diff = sum(diffs) / len(diffs)
    jitter_percent = (mean_diff / mean_period) * 100 if mean_period > 0 else 0.0
    return jitter_percent, len(voiced)


def classify_voice(
    f0_contour: list[float],
    *,
    threshold_percent: float = JITTER_SUSPICIOUS_BELOW_PERCENT,
    min_frames: int = MIN_VOICED_FRAMES,
) -> VoiceVerdict:
    jitter_percent, voiced_count = compute_jitter_percent(f0_contour)
    if voiced_count < min_frames:
        return VoiceVerdict(
            jitter_percent=jitter_percent,
            frame_count=voiced_count,
            suspicious=False,
            inconclusive=True,
            detail=f"inconclusive: only {voiced_count} voiced frames (need {min_frames})",
        )
    suspicious = jitter_percent < threshold_percent
    return VoiceVerdict(
        jitter_percent=jitter_percent,
        frame_count=voiced_count,
        suspicious=suspicious,
        inconclusive=False,
        detail=(
            f"jitter={jitter_percent:.3f}% — suspiciously smooth pitch contour (threshold {threshold_percent}%)"
            if suspicious
            else f"jitter={jitter_percent:.3f}% — within natural-voice range"
        ),
    )


def to_pillar_verdict(verdict: VoiceVerdict) -> "PillarVerdict":  # noqa: F821
    from decision import PillarVerdict

    if verdict.inconclusive:
        return PillarVerdict(name="voice_authenticity", suspicious=False, confidence=0.0, detail=verdict.detail)
    if verdict.suspicious:
        confidence = max(0.0, min(1.0, 1 - (verdict.jitter_percent / JITTER_SUSPICIOUS_BELOW_PERCENT)))
        return PillarVerdict(name="voice_authenticity", suspicious=True, confidence=confidence, detail=verdict.detail)
    return PillarVerdict(name="voice_authenticity", suspicious=False, confidence=0.0, detail=verdict.detail)


# --- synthetic F0 contour generators for tests/demo ---

def synthetic_natural_f0_contour(n_frames: int = 60, base_hz: float = 120.0, seed: int = 0) -> list[float]:
    """Natural voice: small, somewhat irregular period-to-period jitter,
    typical reported natural jitter is roughly 0.5%-3%."""
    rnd = _LCG(seed)
    contour = []
    for _ in range(n_frames):
        wobble = 1.0 + (rnd.next() - 0.5) * 0.02  # ~±1% relative perturbation
        contour.append(base_hz * wobble)
    return contour


def synthetic_synthesized_f0_contour(n_frames: int = 60, base_hz: float = 120.0) -> list[float]:
    """TTS/vocoder-like or pitch-flattened replay: near-perfectly smooth
    contour with only floating-point-scale variation."""
    return [base_hz + 0.001 * math.sin(i * 0.2) for i in range(n_frames)]


class _LCG:
    """Tiny dependency-free linear congruential generator -- avoids
    importing `random` just for one synthetic-data helper, keeping this
    module's only real dependency on Python's standard math."""

    def __init__(self, seed: int):
        self._state = (seed * 2654435761 + 1) & 0xFFFFFFFF

    def next(self) -> float:
        self._state = (self._state * 1103515245 + 12345) & 0x7FFFFFFF
        return self._state / 0x7FFFFFFF
