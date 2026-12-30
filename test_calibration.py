import unittest

from capture_integrity import calibrate_session_threshold, classify


class TestCalibration(unittest.TestCase):
    def test_noisier_baseline_yields_higher_threshold(self):
        quiet = calibrate_session_threshold(baseline_jitter_ms=0.5)
        noisy = calibrate_session_threshold(baseline_jitter_ms=3.0)
        self.assertLess(quiet, noisy)

    def test_floor_prevents_near_zero_threshold(self):
        threshold = calibrate_session_threshold(baseline_jitter_ms=0.01)
        self.assertGreaterEqual(threshold, 0.2)

    def test_calibrated_threshold_still_flags_synthetic_virtual_camera(self):
        # From the already-measured synthetic scenarios: natural ~1.767ms,
        # virtual ~0.167ms. A session whose own clean baseline reads ~1.8ms
        # should still catch a virtual-camera-level jitter value using a
        # threshold calibrated from itself, not the flat global default.
        threshold = calibrate_session_threshold(baseline_jitter_ms=1.767)
        verdict = classify(
            jitter_rtp_units=int((0.167 / 1000) * 90000),
            threshold_ms=threshold,
            sample_size=50,
        )
        self.assertTrue(verdict.suspicious)

    def test_calibrated_threshold_does_not_flag_its_own_baseline_level(self):
        threshold = calibrate_session_threshold(baseline_jitter_ms=1.767)
        verdict = classify(
            jitter_rtp_units=int((1.767 / 1000) * 90000),
            threshold_ms=threshold,
            sample_size=50,
        )
        self.assertFalse(verdict.suspicious)


if __name__ == "__main__":
    unittest.main()
