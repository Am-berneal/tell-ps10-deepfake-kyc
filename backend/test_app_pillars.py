"""
End-to-end tests proving all four pillars are genuinely wired into the
FastAPI layer -- not just that each pillar's own module tests pass in
isolation.
"""

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient

from app import app
from challenge_response import Challenge, synthetic_compliant_pose_series, synthetic_noncompliant_pose_series
from face_liveness import synthetic_live_ear_series, synthetic_static_ear_series
from voice_authenticity import synthetic_natural_f0_contour, synthetic_synthesized_f0_contour


def natural_arrivals(seed: int = 1) -> list[float]:
    rnd = random.Random(seed)
    t = 0.0
    arrivals = []
    for _ in range(40):
        t += 1 / 30 + rnd.uniform(-0.004, 0.004)
        arrivals.append(t)
    return arrivals


class TestAppPillars(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def start(self):
        r = self.client.post("/api/session/start")
        data = r.json()
        return data["session_id"], Challenge(data["challenge"])

    def test_all_four_pillars_clean_allows(self):
        sid, challenge = self.start()
        resp = self.client.post("/api/session/signal", json={
            "session_id": sid,
            "device_label": "HD Pro Webcam C920",
            "arrival_times_s": natural_arrivals(),
            "ear_series": synthetic_live_ear_series(),
            "f0_contour": synthetic_natural_f0_contour(seed=1),
            "pose_series": [(p.yaw_deg, p.pitch_deg) for p in synthetic_compliant_pose_series(challenge)],
        })
        data = resp.json()
        self.assertEqual(data["action"], "allow")
        self.assertEqual(len(data["pillars"]), 5)  # jitter + device label + 3 pillars
        self.assertEqual(data["reason_codes"], [])

    def test_suspicious_face_liveness_alone_is_not_silently_ignored(self):
        sid, challenge = self.start()
        resp = self.client.post("/api/session/signal", json={
            "session_id": sid,
            "device_label": "HD Pro Webcam C920",
            "arrival_times_s": natural_arrivals(seed=2),
            "ear_series": synthetic_static_ear_series(),  # no blink -- suspicious
            "f0_contour": synthetic_natural_f0_contour(seed=2),
            "pose_series": [(p.yaw_deg, p.pitch_deg) for p in synthetic_compliant_pose_series(challenge)],
        })
        data = resp.json()
        self.assertIn(data["action"], ("escalate", "reject"))
        self.assertTrue(any("face_liveness_suspicious" in rc for rc in data["reason_codes"]))

    def test_noncompliant_challenge_response_is_caught(self):
        sid, _ = self.start()
        resp = self.client.post("/api/session/signal", json={
            "session_id": sid,
            "device_label": "HD Pro Webcam C920",
            "arrival_times_s": natural_arrivals(seed=3),
            "pose_series": [(p.yaw_deg, p.pitch_deg) for p in synthetic_noncompliant_pose_series()],
        })
        data = resp.json()
        self.assertTrue(any("challenge_response_suspicious" in rc for rc in data["reason_codes"]))

    def test_spoofed_voice_alone_escalates_not_auto_rejects(self):
        # Single-pillar reliance guard (decision.fuse()): a single
        # suspicious pillar, however high-confidence, now escalates to a
        # human reviewer instead of auto-rejecting -- see the corroborated
        # case right below for what DOES trigger an automatic reject.
        sid, _ = self.start()
        resp = self.client.post("/api/session/signal", json={
            "session_id": sid,
            "device_label": "HD Pro Webcam C920",
            "arrival_times_s": natural_arrivals(seed=4),
            "f0_contour": synthetic_synthesized_f0_contour(),
        })
        data = resp.json()
        self.assertEqual(data["action"], "escalate")

    def test_spoofed_voice_corroborated_by_face_liveness_auto_rejects(self):
        # The corroborated case: once a second independent pillar
        # (face_liveness, via a static/no-blink EAR series) also flags the
        # same session, the two together clear the corroboration bar and
        # the decision reaches REJECT automatically -- exactly the
        # "multiple independent pillars" bar MODEL_CARD.md's Out-of-scope
        # uses section calls for.
        sid, challenge = self.start()
        resp = self.client.post("/api/session/signal", json={
            "session_id": sid,
            "device_label": "HD Pro Webcam C920",
            "arrival_times_s": natural_arrivals(seed=4),
            "ear_series": synthetic_static_ear_series(),
            "f0_contour": synthetic_synthesized_f0_contour(),
            "pose_series": [(p.yaw_deg, p.pitch_deg) for p in synthetic_compliant_pose_series(challenge)],
        })
        data = resp.json()
        self.assertEqual(data["action"], "reject")

    def test_no_telemetry_is_distinct_from_disabled_by_policy(self):
        # The bug this guards against: before the fix, a request missing
        # the new telemetry fields produced BOTH "pillar_not_implemented"
        # and "pillar_enabled_no_telemetry" for the same pillar name --
        # contradictory, since the pillar genuinely is implemented.
        sid, _ = self.start()
        resp = self.client.post("/api/session/signal", json={
            "session_id": sid,
            "device_label": "HD Pro Webcam C920",
            "arrival_times_s": natural_arrivals(seed=5),
        })
        codes = resp.json()["reason_codes"]
        for name in ("face_liveness", "voice_authenticity", "challenge_response"):
            self.assertIn(f"pillar_enabled_no_telemetry:{name}", codes)
            self.assertNotIn(f"pillar_not_implemented:{name}", codes)

    def test_disabling_a_pillar_via_settings_produces_not_implemented_not_no_telemetry(self):
        self.client.post("/api/settings", json={
            "threshold_factor": 0.3,
            "pillars_enabled": {
                "capture_integrity": True, "face_liveness": False,
                "voice_authenticity": True, "challenge_response": True,
            },
        })
        try:
            sid, _ = self.start()
            resp = self.client.post("/api/session/signal", json={
                "session_id": sid,
                "device_label": "HD Pro Webcam C920",
                "arrival_times_s": natural_arrivals(seed=6),
                "ear_series": synthetic_live_ear_series(),  # supplied anyway -- should be ignored while disabled
            })
            codes = resp.json()["reason_codes"]
            self.assertIn("pillar_not_implemented:face_liveness", codes)
            self.assertNotIn("pillar_enabled_no_telemetry:face_liveness", codes)
        finally:
            # Restore defaults so this test doesn't leak state into others.
            self.client.post("/api/settings", json={
                "threshold_factor": 0.3,
                "pillars_enabled": {
                    "capture_integrity": True, "face_liveness": True,
                    "voice_authenticity": True, "challenge_response": True,
                },
            })


if __name__ == "__main__":
    unittest.main(verbosity=2)
