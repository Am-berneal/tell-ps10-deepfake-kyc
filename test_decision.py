"""
Tests for the fusion/decision layer, written specifically to lock in the
two bugs found during the stress-test review:

1. Missing pillars must be reported but must NOT by themselves force
   ESCALATE on an otherwise-clean session (the "every demo run escalates"
   bug).
2. capture_integrity.to_pillar_verdict() must actually produce a valid
   PillarVerdict that fuse() accepts (the cross-module schema mismatch).
"""

import unittest

from decision import Action, PillarVerdict, fuse
from capture_integrity import classify, compute_jitter, to_pillar_verdict


def clean(name: str) -> PillarVerdict:
    return PillarVerdict(name=name, suspicious=False, confidence=0.0)


def suspicious(name: str, confidence: float, detail: str = "") -> PillarVerdict:
    return PillarVerdict(name=name, suspicious=True, confidence=confidence, detail=detail)


class FusionCoreLogicTest(unittest.TestCase):
    def test_all_clean_pillars_allow(self) -> None:
        verdicts = {
            "capture_integrity": clean("capture_integrity"),
            "face_liveness": clean("face_liveness"),
            "voice_authenticity": clean("voice_authenticity"),
            "challenge_response": clean("challenge_response"),
        }
        decision = fuse(verdicts)
        self.assertEqual(decision.action, Action.ALLOW)
        self.assertEqual(decision.reason_codes, [])

    def test_only_capture_integrity_implemented_and_clean_still_allows(self) -> None:
        # This is the bug: with 3 of 4 pillars genuinely absent (the MVP
        # stub plan), a clean capture_integrity reading must still ALLOW,
        # not ESCALATE every single time.
        verdicts = {"capture_integrity": clean("capture_integrity")}
        decision = fuse(verdicts)
        self.assertEqual(decision.action, Action.ALLOW)
        # Missing pillars are still surfaced for audit, just not blocking.
        self.assertIn("pillar_not_implemented:face_liveness", decision.reason_codes)
        self.assertIn("pillar_not_implemented:voice_authenticity", decision.reason_codes)
        self.assertIn("pillar_not_implemented:challenge_response", decision.reason_codes)

    def test_low_confidence_suspicious_pillar_escalates_not_rejects(self) -> None:
        verdicts = {"capture_integrity": suspicious("capture_integrity", confidence=0.3)}
        decision = fuse(verdicts)
        self.assertEqual(decision.action, Action.ESCALATE)

    def test_single_high_confidence_suspicious_pillar_escalates_not_rejects(self) -> None:
        # Single-pillar reliance guard: however confident one pillar is, it
        # cannot by itself trigger an automatic REJECT -- it needs
        # corroboration from a second suspicious pillar (see below) or
        # repeated offenses (escalate_on_repeated_offenses). A real
        # deployment should not reject a real user on one signal alone.
        verdicts = {"capture_integrity": suspicious("capture_integrity", confidence=0.95)}
        decision = fuse(verdicts)
        self.assertEqual(decision.action, Action.ESCALATE)

    def test_two_corroborating_suspicious_pillars_reject(self) -> None:
        # The other half of the same guard: once a second independent
        # pillar agrees, REJECT is warranted -- corroboration, not a single
        # confident opinion, is what justifies an automatic reject.
        verdicts = {
            "capture_integrity": suspicious("capture_integrity", confidence=0.95),
            "voice_authenticity": suspicious("voice_authenticity", confidence=0.4),
        }
        decision = fuse(verdicts)
        self.assertEqual(decision.action, Action.REJECT)

    def test_two_low_confidence_suspicious_pillars_without_any_high_confidence_escalate(self) -> None:
        # Corroboration alone isn't enough either -- at least one of the
        # agreeing pillars must actually be confident; two weak hunches
        # agreeing with each other still escalates rather than rejects.
        verdicts = {
            "capture_integrity": suspicious("capture_integrity", confidence=0.3),
            "voice_authenticity": suspicious("voice_authenticity", confidence=0.4),
        }
        decision = fuse(verdicts)
        self.assertEqual(decision.action, Action.ESCALATE)

    def test_empty_verdicts_reports_all_pillars_missing_but_still_allows(self) -> None:
        # Edge case a reviewer would ask about: no pillars ran at all.
        decision = fuse({})
        self.assertEqual(decision.action, Action.ALLOW)
        self.assertEqual(len(decision.reason_codes), 4)


class CrossModuleIntegrationTest(unittest.TestCase):
    """
    Proves the actual bug found in review: capture_integrity's output can
    be fed directly into decision.fuse() without a schema mismatch.
    """

    def test_jitter_verdict_converts_and_fuses_when_suspicious(self) -> None:
        jitter_verdict = classify(jitter_rtp_units=15, threshold_ms=1.5, sample_size=150)  # ~0.167ms
        pillar_verdict = to_pillar_verdict(jitter_verdict)
        self.assertEqual(pillar_verdict.name, "capture_integrity")
        self.assertTrue(pillar_verdict.suspicious)
        self.assertGreater(pillar_verdict.confidence, 0.0)

        decision = fuse({"capture_integrity": pillar_verdict})
        self.assertIn(decision.action, (Action.ESCALATE, Action.REJECT))

    def test_jitter_verdict_converts_and_fuses_when_clean(self) -> None:
        jitter_verdict = classify(jitter_rtp_units=159, threshold_ms=1.5, sample_size=150)  # ~1.767ms
        pillar_verdict = to_pillar_verdict(jitter_verdict)
        self.assertFalse(pillar_verdict.suspicious)
        self.assertEqual(pillar_verdict.confidence, 0.0)

        decision = fuse({"capture_integrity": pillar_verdict})
        self.assertEqual(decision.action, Action.ALLOW)

    def test_stalled_connection_does_not_falsely_reject_a_real_user(self) -> None:
        # End-to-end proof of the fix: a connection that delivered 0 real
        # packets (dropped mid-handshake, or arrived too late to sample)
        # must not reach REJECT or ESCALATE on that basis alone.
        jitter_units, n = compute_jitter([])
        jitter_verdict = classify(jitter_units, sample_size=n)
        pillar_verdict = to_pillar_verdict(jitter_verdict)
        self.assertFalse(pillar_verdict.suspicious)

        decision = fuse({"capture_integrity": pillar_verdict})
        self.assertEqual(decision.action, Action.ALLOW)


if __name__ == "__main__":
    unittest.main(verbosity=2)
