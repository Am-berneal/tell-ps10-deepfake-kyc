import unittest

from challenge_response import (
    Challenge,
    classify_compliance,
    synthetic_compliant_pose_series,
    synthetic_noncompliant_pose_series,
    to_pillar_verdict,
)


class TestChallengeResponse(unittest.TestCase):
    def test_compliant_motion_in_every_direction_passes(self):
        for challenge in Challenge:
            series = synthetic_compliant_pose_series(challenge)
            verdict = classify_compliance(challenge, series)
            self.assertFalse(verdict.inconclusive, challenge)
            self.assertFalse(verdict.suspicious, challenge)

    def test_static_feed_fails_every_challenge(self):
        series = synthetic_noncompliant_pose_series()
        for challenge in Challenge:
            verdict = classify_compliance(challenge, series)
            self.assertTrue(verdict.suspicious, challenge)

    def test_moving_the_wrong_direction_does_not_count(self):
        # Compliant motion for LOOK_LEFT submitted against a LOOK_RIGHT
        # challenge must not be read as compliance -- otherwise any motion
        # at all would defeat the challenge, which is the whole point of
        # it being unpredictable.
        wrong_way = synthetic_compliant_pose_series(Challenge.LOOK_LEFT)
        verdict = classify_compliance(Challenge.LOOK_RIGHT, wrong_way)
        self.assertTrue(verdict.suspicious)

    def test_too_few_frames_is_inconclusive(self):
        verdict = classify_compliance(Challenge.LOOK_LEFT, [])
        self.assertTrue(verdict.inconclusive)
        self.assertFalse(verdict.suspicious)

    def test_issue_challenge_returns_a_valid_member(self):
        challenge = __import__("challenge_response").issue_challenge()
        self.assertIn(challenge, list(Challenge))

    def test_pillar_verdict_bridge(self):
        compliant = to_pillar_verdict(
            classify_compliance(Challenge.LOOK_UP, synthetic_compliant_pose_series(Challenge.LOOK_UP))
        )
        self.assertEqual(compliant.name, "challenge_response")
        self.assertFalse(compliant.suspicious)

        noncompliant = to_pillar_verdict(
            classify_compliance(Challenge.LOOK_UP, synthetic_noncompliant_pose_series())
        )
        self.assertTrue(noncompliant.suspicious)
        self.assertGreater(noncompliant.confidence, 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
