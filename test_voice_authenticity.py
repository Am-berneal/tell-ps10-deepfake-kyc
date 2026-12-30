import unittest

from voice_authenticity import (
    classify_voice,
    compute_jitter_percent,
    synthetic_natural_f0_contour,
    synthetic_synthesized_f0_contour,
    to_pillar_verdict,
)


class TestVoiceAuthenticity(unittest.TestCase):
    def test_natural_contour_has_meaningfully_higher_jitter_than_synthesized(self):
        natural, _ = compute_jitter_percent(synthetic_natural_f0_contour(seed=1))
        synthesized, _ = compute_jitter_percent(synthetic_synthesized_f0_contour())
        self.assertGreater(natural, synthesized)

    def test_natural_contour_is_not_suspicious(self):
        verdict = classify_voice(synthetic_natural_f0_contour(seed=2))
        self.assertFalse(verdict.inconclusive)
        self.assertFalse(verdict.suspicious)

    def test_synthesized_contour_is_flagged_suspicious(self):
        verdict = classify_voice(synthetic_synthesized_f0_contour())
        self.assertFalse(verdict.inconclusive)
        self.assertTrue(verdict.suspicious)

    def test_too_few_voiced_frames_is_inconclusive(self):
        verdict = classify_voice([120.0, 121.0, 0, 0, 0])
        self.assertTrue(verdict.inconclusive)
        self.assertFalse(verdict.suspicious)

    def test_silence_only_does_not_crash_or_misclassify(self):
        # Same false-positive class as capture_integrity's stalled-
        # connection bug: all-silent/unvoiced input must read as
        # inconclusive, never as a confident "suspicious" verdict.
        verdict = classify_voice([0.0] * 40)
        self.assertTrue(verdict.inconclusive)
        self.assertFalse(verdict.suspicious)

    def test_reproducible_across_seeds(self):
        # Different seeds should still consistently read as natural -- not
        # cherry-picking one lucky seed, same discipline as
        # capture_integrity's 5-seed test.
        for seed in range(5):
            verdict = classify_voice(synthetic_natural_f0_contour(seed=seed))
            self.assertFalse(verdict.suspicious, f"seed {seed} misclassified")

    def test_pillar_verdict_bridge(self):
        pv_clean = to_pillar_verdict(classify_voice(synthetic_natural_f0_contour(seed=3)))
        self.assertEqual(pv_clean.name, "voice_authenticity")
        self.assertFalse(pv_clean.suspicious)

        pv_suspicious = to_pillar_verdict(classify_voice(synthetic_synthesized_f0_contour()))
        self.assertTrue(pv_suspicious.suspicious)
        self.assertGreater(pv_suspicious.confidence, 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
