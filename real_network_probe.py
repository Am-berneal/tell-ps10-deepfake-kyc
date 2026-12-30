"""
Feed the jitter classifier a real external input: genuine round-trip
timing to a real server over the actual network in this container, not a
random.uniform() model I invented.

This substitutes for an RTP stream the same way the synthetic tests did,
but the arrival times are now something I don't control -- real TLS
handshake/response timing to pypi.org, repeated sequentially. The
question it answers empirically, instead of by assumption: does ordinary
real-world network timing variance look like the "natural camera" jitter
band, the "virtual camera" band, or neither?
"""

import http.client
import time

from capture_integrity import classify, compute_jitter

NUM_REQUESTS = 150
HOST = "pypi.org"


def collect_real_arrival_times() -> list[float]:
    conn = http.client.HTTPSConnection(HOST, timeout=10)
    arrivals = []
    t0 = time.monotonic()
    for i in range(NUM_REQUESTS):
        conn.request("HEAD", "/simple/aiortc/")
        resp = conn.getresponse()
        resp.read()
        arrivals.append(time.monotonic() - t0)
        if i % 30 == 0:
            print(f"  ... {i}/{NUM_REQUESTS} requests done")
    conn.close()
    return arrivals


def main() -> None:
    print(f"Making {NUM_REQUESTS} real sequential HTTPS requests to {HOST} "
          f"(this is the real external input -- genuine network timing, "
          f"not seeded data)...")
    arrivals = collect_real_arrival_times()

    intervals = [b - a for a, b in zip(arrivals, arrivals[1:])]
    mean_interval = sum(intervals) / len(intervals)
    print(f"\nReal observed: {len(arrivals)} requests, "
          f"mean interval = {mean_interval * 1000:.1f} ms, "
          f"min = {min(intervals) * 1000:.1f} ms, "
          f"max = {max(intervals) * 1000:.1f} ms")

    # Use the real measured mean interval as the "ideal" pacing, since
    # there's no pre-agreed frame rate for HTTP requests the way there is
    # for RTP video. This isolates the thing being tested: how much the
    # REAL arrival times deviate from their own real average, which is
    # exactly what RFC 3550 jitter measures for an RTP stream.
    fps_equivalent = 1 / mean_interval
    jitter_units, n = compute_jitter(arrivals, fps=round(fps_equivalent))
    verdict = classify(jitter_units, sample_size=n)

    print(f"\naiortc's real StreamStatistics jitter on this real network "
          f"data: {verdict.jitter_ms:.3f} ms "
          f"(classifier threshold: {verdict.threshold_ms} ms)")
    print(f"Classified as: {'SUSPICIOUS (suspiciously clean)' if verdict.suspicious else 'not suspicious'}")
    print(f"Inconclusive: {verdict.inconclusive}")


if __name__ == "__main__":
    main()
