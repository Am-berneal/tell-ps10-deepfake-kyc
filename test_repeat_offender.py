"""
Tests for escalate_on_repeated_offenses -- the adaptive-adversary defense.

The attack this patches: a single-attempt jitter check has no memory, so
an attacker can keep retrying with slightly different synthetic timing
until one attempt happens to land under the threshold by chance. This
gives the fusion layer memory across attempts.
"""

import unittest

from decision import Action, Decision, escalate_on_repeated_offenses


class TestRepeatOffenderEscalation(unittest.TestCase):
    def test_allow_is_never_escalated_regardless_of_history(self):
        decision = Decision(action=Action.ALLOW, reason_codes=[])
        result = escalate_on_repeated_offenses(decision, consecutive_non_allow_count=10)
        self.assertEqual(result.action, Action.ALLOW)

    def test_already_reject_stays_reject_no_duplicate_reason_code(self):
        decision = Decision(action=Action.REJECT, reason_codes=["capture_integrity_suspicious"])
        result = escalate_on_repeated_offenses(decision, consecutive_non_allow_count=10)
        self.assertEqual(result.action, Action.REJECT)
        self.assertEqual(result.reason_codes, ["capture_integrity_suspicious"])

    def test_escalate_below_threshold_is_untouched(self):
        decision = Decision(action=Action.ESCALATE, reason_codes=["capture_integrity_suspicious"])
        result = escalate_on_repeated_offenses(decision, consecutive_non_allow_count=2, threshold=3)
        self.assertEqual(result.action, Action.ESCALATE)

    def test_escalate_at_threshold_is_upgraded_to_reject(self):
        decision = Decision(action=Action.ESCALATE, reason_codes=["capture_integrity_suspicious"])
        result = escalate_on_repeated_offenses(decision, consecutive_non_allow_count=3, threshold=3)
        self.assertEqual(result.action, Action.REJECT)
        self.assertIn("repeated_suspicious_attempts:3", result.reason_codes)
        # Original reason codes are preserved, not replaced.
        self.assertIn("capture_integrity_suspicious", result.reason_codes)

    def test_a_single_flaky_network_attempt_does_not_trigger_this(self):
        # Guards against the opposite failure mode: one bad attempt from a
        # genuine user on a noisy network must not be treated as an attack.
        decision = Decision(action=Action.ESCALATE, reason_codes=["capture_integrity_suspicious"])
        result = escalate_on_repeated_offenses(decision, consecutive_non_allow_count=1)
        self.assertEqual(result.action, Action.ESCALATE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
