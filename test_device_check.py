import unittest

from device_check import check_device_label, to_pillar_verdict


class TestDeviceCheck(unittest.TestCase):
    def test_known_virtual_camera_label_flagged(self):
        verdict = check_device_label("OBS Virtual Camera")
        self.assertTrue(verdict.suspicious)
        self.assertEqual(verdict.matched_signature, "obs virtual camera")

    def test_case_and_substring_insensitive(self):
        verdict = check_device_label("My OBS-Camera (v2)")
        self.assertTrue(verdict.suspicious)

    def test_real_looking_label_not_flagged(self):
        verdict = check_device_label("HD Pro Webcam C920")
        self.assertFalse(verdict.suspicious)
        self.assertIsNone(verdict.matched_signature)

    def test_empty_label_not_flagged(self):
        # Pre-permission browsers withhold labels entirely -- must not be
        # misread as suspicious (same false-positive class as the
        # stalled-connection bug in capture_integrity.py).
        verdict = check_device_label("")
        self.assertFalse(verdict.suspicious)

    def test_renamed_virtual_camera_defeats_this_check(self):
        # Documents the known weakness on purpose: this check is a fast
        # path, not a security boundary. A relabeled virtual device must
        # NOT be flagged here -- it is jitter's job to catch it instead.
        verdict = check_device_label("HD Webcam")  # actually OBS, renamed
        self.assertFalse(verdict.suspicious)

    def test_pillar_verdict_bridge_on_match(self):
        pv = to_pillar_verdict(check_device_label("Snap Camera"))
        self.assertEqual(pv.name, "capture_integrity")
        self.assertTrue(pv.suspicious)
        self.assertEqual(pv.confidence, 1.0)

    def test_pillar_verdict_bridge_on_clean(self):
        pv = to_pillar_verdict(check_device_label("Logitech BRIO"))
        self.assertFalse(pv.suspicious)
        self.assertEqual(pv.confidence, 0.0)


if __name__ == "__main__":
    unittest.main()
