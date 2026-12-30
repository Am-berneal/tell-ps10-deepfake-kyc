"""
Demo script: runs the real pipeline (compute_jitter -> classify ->
to_pillar_verdict -> fuse) against four seeded scenarios spanning the full
outcome range, so a judge sees ALLOW, ESCALATE, REJECT, and the
inconclusive/edge case inside one short run.

Every number here comes from actually executing the real code, same as
every other test in this project -- nothing is a hardcoded printed string
pretending to be a result.

Designed to run in well under 2 minutes of wall-clock *talking* time: the
computation itself is near-instant (pure logic, no network, no camera).
Pass --auto to run straight through with no pauses (e.g. for a recorded
backup clip); default mode pauses between scenarios so the presenter
controls pacing live.
"""

from __future__ import annotations

import random
import sys

from capture_integrity import DEFAULT_FPS, classify, compute_jitter
from capture_integrity import to_pillar_verdict as capture_to_pillar_verdict
from decision import fuse
from voice_authenticity import classify_voice, synthetic_synthesized_f0_contour
from voice_authenticity import to_pillar_verdict as voice_to_pillar_verdict

AUTO = "--auto" in sys.argv


def pause(label: str) -> None:
    if AUTO:
        return
    input(f"\n[{label}] -- press Enter to run this scenario... ")


def arrivals(seed: int, noise_s: float, num_frames: int = DEFAULT_FPS * 5) -> list[float]:
    rng = random.Random(seed)
    frame_interval = 1 / DEFAULT_FPS
    return [i * frame_interval + rng.uniform(-noise_s, noise_s) for i in range(num_frames)]


def run_scenario(
    title: str,
    label: str,
    arrival_times: list[float],
    *,
    corroborate_with_spoofed_voice: bool = False,
) -> None:
    pause(label)
    print(f"\n=== {title} ===")
    jitter_units, n = compute_jitter(arrival_times)
    verdict = classify(jitter_units, sample_size=n)
    pillar = capture_to_pillar_verdict(verdict)
    verdicts = {"capture_integrity": pillar}

    print(f"  packets sampled   : {n}")
    print(f"  measured jitter   : {verdict.jitter_ms:.3f} ms  (threshold {verdict.threshold_ms} ms)")
    print(f"  inconclusive      : {verdict.inconclusive}")
    print(f"  pillar verdict    : suspicious={pillar.suspicious}, confidence={pillar.confidence:.2f}")

    if corroborate_with_spoofed_voice:
        # decision.fuse() now requires corroboration from a second
        # independent pillar before an automatic REJECT (the
        # single-pillar-reliance guard) -- so the worst-case scenario adds
        # one here, same as a real multi-pillar session would, rather than
        # relying on capture_integrity's confidence alone.
        voice_verdict = classify_voice(synthetic_synthesized_f0_contour())
        voice_pillar = voice_to_pillar_verdict(voice_verdict)
        verdicts["voice_authenticity"] = voice_pillar
        print(f"  + voice pillar    : suspicious={voice_pillar.suspicious}, confidence={voice_pillar.confidence:.2f} (corroborating signal)")

    decision = fuse(verdicts)
    print(f"  >>> DECISION: {decision.action.value.upper()}")
    print(f"  reason codes      : {decision.reason_codes}")


def main() -> None:
    # BEST CASE: ordinary real-camera timing noise (matches the "natural
    # camera" model verified earlier) -> clean session -> ALLOW.
    run_scenario(
        "BEST CASE -- genuine camera, normal network",
        "best case",
        arrivals(seed=1, noise_s=0.003),
    )

    # WORST CASE: suspiciously clean, software-timer-like pacing (matches
    # the "virtual camera" model, ~0.167ms jitter, >=0.8 confidence) PLUS a
    # second, independently-suspicious pillar (spoofed voice) -> REJECT.
    # One high-confidence pillar alone no longer auto-rejects (see
    # decision.fuse()'s single-pillar-reliance guard) -- this scenario
    # shows the corroborated path that actually reaches REJECT now.
    run_scenario(
        "WORST CASE -- high-confidence virtual-camera injection, corroborated by a spoofed voice signal",
        "worst case",
        arrivals(seed=1, noise_s=0.0003),
        corroborate_with_spoofed_voice=True,
    )

    # BORDERLINE CASE: jitter clearly below threshold but not as clean as
    # the worst case -- low-confidence suspicion -> ESCALATE, not REJECT.
    run_scenario(
        "BORDERLINE CASE -- mildly suspicious, not conclusive",
        "borderline case",
        arrivals(seed=1, noise_s=0.001),
    )

    # EDGE CASE: connection stalled / dropped before enough packets arrived.
    # This is the bug found and fixed earlier in the build: must come out
    # inconclusive, routed to ALLOW with a reason code, never a false REJECT.
    run_scenario(
        "EDGE CASE -- stalled connection, insufficient data",
        "edge case",
        [],
    )

    print("\n=== done: 4 scenarios, same code path, zero hardcoded outcomes ===")


if __name__ == "__main__":
    main()
