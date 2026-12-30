"""
Proof for the smallest working slice: aiortc's real RFC 3550 jitter
computation (StreamStatistics, unmodified) distinguishes a "natural camera"
arrival-time pattern from a "suspiciously clean" one, over a realistic
30fps/5-second packet run.

What this test DOES prove: the statistical hypothesis holds against
aiortc's actual jitter formula, not a reimplementation of it -- so the
signal is real if your packet-timing model is realistic.

What this test does NOT prove: that an actual OBS virtual camera on your
actual demo machine produces timing this clean. That is the Day-1 hardware
checkpoint (real webcam vs. real OBS virtual cam, both through a real
aiortc session, reading getStats()) -- still required, separately, before
you build anything further on top of this. This test is necessarily a
synthetic proxy for that: it tells you the detector *can* work in
principle, not that your specific setup *will* trigger it.
"""

import random
import unittest

from capture_integrity import DEFAULT_FPS, classify, compute_jitter

FRAME_INTERVAL_S = 1 / DEFAULT_FPS
NUM_FRAMES = DEFAULT_FPS * 5  # 5 seconds of video


def natural_camera_arrivals(seed: int) -> list[float]:
    """
    Ideal 30fps timing plus +/-3ms uniform jitter, modelling the combined
    noise of capture, encode, and OS scheduling on a real camera pipeline.
    +/-3ms is a conservative placeholder, not a measured number -- the
    real distribution must come from your own webcam capture.
    """
    rng = random.Random(seed)
    arrivals = []
    for i in range(NUM_FRAMES):
        ideal = i * FRAME_INTERVAL_S
        noise = rng.uniform(-0.003, 0.003)
        arrivals.append(ideal + noise)
    return arrivals


def virtual_camera_arrivals(seed: int) -> list[float]:
    """
    Ideal 30fps timing plus only sub-millisecond quantization noise,
    modelling a software timer pacing frames (e.g. OBS virtual camera
    delivering from an internal clock rather than real sensor capture).
    This is the hypothesis under test, not a measured number.
    """
    rng = random.Random(seed)
    arrivals = []
    for i in range(NUM_FRAMES):
        ideal = i * FRAME_INTERVAL_S
        noise = rng.uniform(-0.0003, 0.0003)
        arrivals.append(ideal + noise)
    return arrivals


class CaptureIntegrityJitterTest(unittest.TestCase):
    def test_natural_camera_pattern_is_not_flagged(self) -> None:
        jitter_units, n = compute_jitter(natural_camera_arrivals(seed=1))
        verdict = classify(jitter_units, sample_size=n)
        print(f"\n[natural camera]  jitter = {verdict.jitter_ms:.3f} ms "
              f"(threshold {verdict.threshold_ms} ms) -> "
              f"suspicious={verdict.suspicious}")
        self.assertFalse(verdict.suspicious)
        self.assertFalse(verdict.inconclusive)

    def test_virtual_camera_pattern_is_flagged(self) -> None:
        jitter_units, n = compute_jitter(virtual_camera_arrivals(seed=1))
        verdict = classify(jitter_units, sample_size=n)
        print(f"[virtual camera]  jitter = {verdict.jitter_ms:.3f} ms "
              f"(threshold {verdict.threshold_ms} ms) -> "
              f"suspicious={verdict.suspicious}")
        self.assertTrue(verdict.suspicious)
        self.assertFalse(verdict.inconclusive)

    def test_signal_survives_across_seeds(self) -> None:
        # Guard against the first test having been a lucky seed: run several
        # independent random draws and require the classifier to separate
        # all of them, not just one.
        for seed in range(5):
            nat_units, nat_n = compute_jitter(natural_camera_arrivals(seed))
            vir_units, vir_n = compute_jitter(virtual_camera_arrivals(seed))
            natural = classify(nat_units, sample_size=nat_n).suspicious
            virtual = classify(vir_units, sample_size=vir_n).suspicious
            self.assertFalse(natural, f"natural camera flagged at seed={seed}")
            self.assertTrue(virtual, f"virtual camera NOT flagged at seed={seed}")

    def test_stalled_connection_is_inconclusive_not_suspicious(self) -> None:
        # The bug found by running this on degenerate input: 0 or 1 packets
        # produced jitter_ms=0.0, which read as "suspiciously clean" --
        # i.e. a dropped/stalled connection was misclassified as a virtual
        # camera rather than reported as insufficient data.
        for arrivals in ([], [0.0]):
            jitter_units, n = compute_jitter(arrivals)
            verdict = classify(jitter_units, sample_size=n)
            self.assertTrue(verdict.inconclusive, f"n={n} should be inconclusive")
            self.assertFalse(
                verdict.suspicious,
                f"n={n} must not be flagged suspicious -- that's the bug",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
