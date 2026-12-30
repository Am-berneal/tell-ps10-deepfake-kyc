import unittest

from face_liveness import (
    classify_blinks,
    synthetic_live_ear_series,
    synthetic_static_ear_series,
    to_pillar_verdict,
)


class TestFaceLiveness(unittest.TestCase):
    def test_live_series_detects_blinks(self):
        series = synthetic_live_ear_series(n_frames=90)
        verdict = classify_blinks(series)
        self.assertFalse(verdict.inconclusive)
        self.assertFalse(verdict.suspicious)
        self.assertGreater(verdict.blink_count, 0)

    def test_static_series_is_flagged_suspicious(self):
        series = synthetic_static_ear_series(n_frames=90)
        verdict = classify_blinks(series)
        self.assertFalse(verdict.inconclusive)
        self.assertTrue(verdict.suspicious)
        self.assertEqual(verdict.blink_count, 0)

    def test_too_few_frames_is_inconclusive_not_suspicious(self):
        # Same false-positive class already fixed in capture_integrity.py:
        # a short window with no blink yet must not be read as an attack --
        # humans don't blink on a fixed schedule.
        verdict = classify_blinks([0.30] * 10)
        self.assertTrue(verdict.inconclusive)
        self.assertFalse(verdict.suspicious)

    def test_noise_alone_does_not_trigger_a_false_blink(self):
        series = [0.30 + 0.01 * ((-1) ** i) for i in range(60)]
        verdict = classify_blinks(series)
        self.assertEqual(verdict.blink_count, 0)
        self.assertTrue(verdict.suspicious)

    def test_sustained_closure_is_not_counted_as_a_blink(self):
        # Eyes closed/occluded for a long run (e.g. a hand over the camera,
        # or a printed photo with eyes drawn shut) should not be
        # mistaken for a rapid genuine blink.
        series = [0.30] * 20 + [0.05] * 20 + [0.30] * 20
        verdict = classify_blinks(series)
        self.assertEqual(verdict.blink_count, 0)

    def test_pillar_verdict_bridge_inconclusive(self):
        verdict = classify_blinks([0.30] * 5)
        pv = to_pillar_verdict(verdict)
        self.assertEqual(pv.name, "face_liveness")
        self.assertFalse(pv.suspicious)
        self.assertEqual(pv.confidence, 0.0)

    def test_pillar_verdict_bridge_suspicious_scales_with_window_length(self):
        short_window = classify_blinks(synthetic_static_ear_series(n_frames=30))
        long_window = classify_blinks(synthetic_static_ear_series(n_frames=300))
        short_pv = to_pillar_verdict(short_window)
        long_pv = to_pillar_verdict(long_window)
        self.assertLess(short_pv.confidence, long_pv.confidence)


if __name__ == "__main__":
    unittest.main(verbosity=2)
