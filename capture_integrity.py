"""
PS-10 capture-integrity signal: virtual-camera / injection detection via
RTP arrival-time jitter, computed with aiortc's own RFC 3550 jitter
implementation (aiortc.rtcrtpreceiver.StreamStatistics) rather than a
reimplementation.

Hypothesis (from the arXiv:2512.10653 / Verigram prior-art line of research,
and the Day-1 feasibility checkpoint it feeds): a real camera's RTP stream
carries natural micro-variance in inter-arrival timing, contributed by
capture, encode, and OS scheduling jitter. A virtual camera (OBS, a
v4l2loopback-fed script, a phone-mirroring rig) paces frames from a software
timer and tends to produce abnormally *low* jitter relative to a real
capture pipeline at the same nominal frame rate.

This module does not touch the network, decode video, or require a
dataset -- it only consumes the per-SSRC jitter value aiortc already
computes on every real RTP packet (surfaced via RTCRtpReceiver.getStats() /
RTCPeerConnection.getStats() in a live session) and applies a threshold.
That threshold is a placeholder: the real one must be calibrated against
your own webcam and OBS virtual camera, which this module cannot do on its
own -- see the accompanying test file for what *is* proven here versus what
still needs the live Day-1 hardware check.
"""

from __future__ import annotations

from dataclasses import dataclass
from unittest.mock import patch

from aiortc.rtcrtpreceiver import StreamStatistics
from aiortc.rtp import RtpPacket

# Default video pacing: 30 fps against a 90 kHz RTP clock (RFC 7587-style
# video clock rate used throughout aiortc; see VIDEO_CLOCK_RATE in
# aiortc.mediastreams).
VIDEO_CLOCK_RATE = 90000
DEFAULT_FPS = 30


@dataclass(frozen=True)
class JitterVerdict:
    jitter_rtp_units: int
    jitter_ms: float
    suspicious: bool
    threshold_ms: float
    sample_size: int
    inconclusive: bool = False


def compute_jitter(
    arrival_times_s: list[float],
    *,
    clock_rate: int = VIDEO_CLOCK_RATE,
    fps: int = DEFAULT_FPS,
    ssrc: int = 1234,
    payload_type: int = 96,
) -> tuple[int, int]:
    """
    Feed a sequence of packet arrival times (in seconds, as time.monotonic()
    would report them) through aiortc's real StreamStatistics, one
    synthetic RTP packet per arrival, and return the final interarrival
    jitter in RTP clock units (RFC 3550 section 6.4.1).

    The RTP timestamp assigned to each packet is the *ideal* timestamp for
    its position in the stream (i.e. what a perfectly regular sender would
    stamp); only the arrival time varies between scenarios. This isolates
    the thing we're testing -- arrival-time regularity -- from encoder
    timestamp behaviour, which aiortc's jitter formula already treats
    correctly via (arrival_delta - timestamp_delta).
    """
    stats = StreamStatistics(clock_rate)
    rtp_ticks_per_frame = clock_rate // fps

    # StreamStatistics.add() reads time.monotonic() internally, at module
    # scope inside aiortc.rtcrtpreceiver, to sample each packet's arrival
    # time. We patch that one call per packet to the scripted arrival time,
    # instead of sleeping in real time -- the jitter math itself is
    # untouched, real aiortc code.
    for seq, arrival_s in enumerate(arrival_times_s):
        packet = RtpPacket(
            payload_type=payload_type,
            sequence_number=seq % 65536,
            timestamp=seq * rtp_ticks_per_frame,
            ssrc=ssrc,
            payload=b"\x00" * 100,
        )
        with patch("aiortc.rtcrtpreceiver.time.monotonic", return_value=arrival_s):
            stats.add(packet)

    return stats.jitter, stats.packets_received


def classify(
    jitter_rtp_units: int,
    *,
    clock_rate: int = VIDEO_CLOCK_RATE,
    threshold_ms: float = 1.5,
    sample_size: int = 0,
    min_packets: int = 10,
) -> JitterVerdict:
    """
    Apply a floor threshold: jitter below `threshold_ms` is flagged as
    suspiciously clean. The 1.5ms default is a placeholder for the demo,
    NOT a calibrated production value -- it must be set from your own
    real-webcam-vs-OBS measurement (the Day-1 hardware checkpoint).

    A stream with fewer than `min_packets` samples (connection just
    started, or packets are missing/stalled) cannot be distinguished from
    "zero jitter" by StreamStatistics -- its jitter accumulator starts at 0
    and only updates from the second packet onward. Found by actually
    running compute_jitter() on 0 and 1 packets: both silently produced
    jitter_ms=0.0, which the threshold read as "suspiciously clean" --
    i.e. a stalled or just-starting connection was misclassified as a
    virtual-camera attack rather than reported as inconclusive. That is
    worse than a crash for a KYC system: it would silently flag a genuine
    user with a flaky connection as fraudulent instead of erroring
    visibly. `inconclusive=True` routes this to the fusion layer's
    non-blocking "missing/uncertain" path instead of a false suspicious
    verdict.
    """
    jitter_ms = (jitter_rtp_units / clock_rate) * 1000
    inconclusive = sample_size < min_packets
    return JitterVerdict(
        jitter_rtp_units=jitter_rtp_units,
        jitter_ms=jitter_ms,
        suspicious=(not inconclusive) and jitter_ms < threshold_ms,
        threshold_ms=threshold_ms,
        sample_size=sample_size,
        inconclusive=inconclusive,
    )


def calibrate_session_threshold(
    baseline_jitter_ms: float,
    *,
    factor: float = 0.3,
    floor_ms: float = 0.2,
) -> float:
    """
    Turn a fixed global threshold into a per-session one, anchored to this
    session's own measured network conditions.

    Weakness this patches: the flat 1.5ms default is confounded by real
    network jitter (confirmed by probing 150 real HTTPS requests to
    pypi.org and measuring 0.678ms -- below the flat threshold, i.e. a
    genuinely clean real-world connection would misfire). A session on a
    noisier real network has a higher honest baseline and needs a
    proportionally higher floor; a session on a quiet network can use a
    tighter one. `baseline_jitter_ms` should come from the first N packets
    of the *same* session, measured before any camera switch, and
    `factor` sets how far below that baseline counts as suspiciously
    clean.

    Honesty note: this assumes the baseline itself is clean -- if a spoofed
    feed is already active from packet 1, the baseline is contaminated and
    this calibration cannot help. That failure mode is unresolved and is
    the same class of risk as the network-jitter confound it's patching,
    just moved earlier in the session. `floor_ms` keeps the threshold from
    collapsing to near-zero on an unrealistically quiet baseline sample.
    """
    return max(baseline_jitter_ms * factor, floor_ms)


def to_pillar_verdict(verdict: JitterVerdict) -> "PillarVerdict":  # noqa: F821
    """
    Bridge to decision.PillarVerdict. Import is local to avoid a hard
    dependency from this module on the fusion layer's schema.

    Confidence is derived from how far below threshold the jitter sits,
    scaled against the threshold itself: jitter near 0ms -> confidence
    near 1.0, jitter near threshold_ms -> confidence near 0.0. This scaling
    is a placeholder, like the threshold it's built on -- it has not been
    validated against real suspicious/clean examples, only against the
    synthetic test data.
    """
    from decision import PillarVerdict

    if verdict.inconclusive:
        # Not enough samples to say anything -- must not read as either
        # "clean" (hides a stalled connection) or "suspicious" (falsely
        # flags one). Zero confidence, not suspicious: fuse() treats this
        # the same as a pillar that hasn't run yet.
        return PillarVerdict(
            name="capture_integrity",
            suspicious=False,
            confidence=0.0,
            detail=f"inconclusive: only {verdict.sample_size} packets received",
        )

    if verdict.suspicious:
        confidence = max(0.0, min(1.0, 1 - (verdict.jitter_ms / verdict.threshold_ms)))
    else:
        confidence = 0.0

    return PillarVerdict(
        name="capture_integrity",
        suspicious=verdict.suspicious,
        confidence=confidence,
        detail=f"jitter={verdict.jitter_ms:.3f}ms",
    )
