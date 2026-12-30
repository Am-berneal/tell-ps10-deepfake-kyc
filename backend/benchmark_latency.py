"""
Measures what "real-time" actually costs in this build. The project's own
name (PS-10: "Real-Time Deepfake Interdiction") makes a latency claim that
had never been measured until this script -- everything else in this repo
is proven by running it, so this should be too.

Two numbers are reported, deliberately kept separate:

1. "pure pipeline" -- compute_jitter -> classify -> check_device_label ->
   fuse, called directly as Python functions. This is the actual detection
   cost, with no HTTP/serialization overhead.
2. "full HTTP round trip" -- the same work via FastAPI's TestClient
   (in-process, no real network socket, so this still underestimates real
   network latency over an actual connection, which is not measured here
   and is a stated limitation, not a hidden one).

Run: python3 benchmark_latency.py
"""

from __future__ import annotations

import os
import random
import statistics
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from capture_integrity import calibrate_session_threshold, classify, compute_jitter, to_pillar_verdict  # noqa: E402
from decision import fuse  # noqa: E402
from device_check import check_device_label  # noqa: E402
from device_check import to_pillar_verdict as device_to_pillar_verdict  # noqa: E402

N = 500


def make_arrivals(seed: int, n: int = 60) -> list[float]:
    rnd = random.Random(seed)
    t = 0.0
    arrivals = []
    for _ in range(n):
        t += 1 / 30 + rnd.uniform(-0.004, 0.004)
        arrivals.append(t)
    return arrivals


def percentile(values: list[float], p: float) -> float:
    values = sorted(values)
    k = int(len(values) * p)
    return values[min(k, len(values) - 1)]


def report(label: str, samples_ms: list[float]) -> None:
    print(f"{label}: p50={percentile(samples_ms, 0.50):.3f}ms  "
          f"p95={percentile(samples_ms, 0.95):.3f}ms  "
          f"p99={percentile(samples_ms, 0.99):.3f}ms  "
          f"mean={statistics.mean(samples_ms):.3f}ms  n={len(samples_ms)}")


def bench_pure_pipeline() -> list[float]:
    samples = []
    for i in range(N):
        arrivals = make_arrivals(i)
        mid = len(arrivals) // 2
        baseline, evaln = arrivals[:mid], arrivals[mid:]

        start = time.perf_counter()
        bu, _bn = compute_jitter(baseline)
        threshold = calibrate_session_threshold((bu / 90000) * 1000)
        eu, en = compute_jitter(evaln)
        jitter_verdict = classify(eu, threshold_ms=threshold, sample_size=en)
        jitter_pillar = to_pillar_verdict(jitter_verdict)
        device_pillar = device_to_pillar_verdict(check_device_label("HD Pro Webcam C920"))
        combined = device_pillar if device_pillar.suspicious else jitter_pillar
        fuse({"capture_integrity": combined})
        samples.append((time.perf_counter() - start) * 1000)
    return samples


def bench_full_http() -> list[float]:
    from fastapi.testclient import TestClient
    from app import app

    client = TestClient(app)
    samples = []
    for i in range(N):
        arrivals = make_arrivals(i)
        start_resp = client.post("/api/session/start")
        session_id = start_resp.json()["session_id"]

        start = time.perf_counter()
        client.post(
            "/api/session/signal",
            json={"session_id": session_id, "device_label": "HD Pro Webcam C920", "arrival_times_s": arrivals},
        )
        samples.append((time.perf_counter() - start) * 1000)
    return samples


if __name__ == "__main__":
    print(f"Benchmarking over N={N} runs, 60 synthetic arrival timestamps each.\n")
    report("Pure detection pipeline (no HTTP)", bench_pure_pipeline())
    report("Full HTTP round trip (in-process TestClient, no real network)", bench_full_http())
    print(
        "\nNot measured here: real network latency over an actual socket, "
        "and the camera-side ~60-frame collection window itself (≈2 seconds "
        "of real video at 30fps) -- that collection time, not the decision "
        "compute time, dominates perceived latency in the live UI."
    )
