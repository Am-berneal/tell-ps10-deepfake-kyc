"""
PS-10 capture-integrity signal #2: device-label fast path.

Weakness this patches (found during prior-art review): AWS Rekognition Face
Liveness already bans virtual cameras outright as a precondition ("must not
be virtual camera software"), but that kind of check is a device-label /
capability check -- cheap, and trivially defeated by renaming the virtual
device. Our jitter-timing check (capture_integrity.py) is the opposite:
robust to relabeling, but confounded by real network noise.

This module is the cheap first pass: a known-virtual-camera label is an
instant, free signal that doesn't need any timing data at all. It is
deliberately NOT a replacement for the jitter check -- a spoofer who renames
the device (e.g. "OBS Virtual Camera" -> "HD Webcam") sails straight through
this check and must be caught by jitter instead. Run this first because it's
near-zero cost; fall through to jitter when the label looks legitimate.
"""

from __future__ import annotations

from dataclasses import dataclass

# Labels observed in the wild for common virtual-camera software. Substring
# match, case-insensitive. This list is necessarily incomplete -- it is a
# fast path for lazy spoofing, not a security boundary (see module docstring
# on why jitter is still required as the fallback).
KNOWN_VIRTUAL_CAMERA_LABELS = (
    "obs virtual camera",
    "obs-camera",
    "snap camera",
    "manycam",
    "camtwist",
    "xsplit vcam",
    "ndi virtual input",
    "droidcam",
    "iriun",
    "epoccam",
    "virtual-cam",
    "v4l2loopback",
)


@dataclass(frozen=True)
class DeviceLabelVerdict:
    label: str
    matched_signature: str | None
    suspicious: bool


def check_device_label(label: str) -> DeviceLabelVerdict:
    """
    Case-insensitive substring match against known virtual-camera device
    labels, as reported by the browser's MediaDeviceInfo.label (from
    navigator.mediaDevices.enumerateDevices()) or an equivalent OS-level
    device enumeration.

    An empty or missing label is NOT treated as suspicious here -- browsers
    withhold device labels entirely until microphone/camera permission has
    been granted, so an empty label is a normal pre-permission state, not a
    spoofing signal. (Documented so this isn't mistaken for another silent
    false-positive, the same class of bug fixed in capture_integrity.py.)
    """
    normalized = (label or "").strip().lower()
    for signature in KNOWN_VIRTUAL_CAMERA_LABELS:
        if signature in normalized:
            return DeviceLabelVerdict(label=label, matched_signature=signature, suspicious=True)
    return DeviceLabelVerdict(label=label, matched_signature=None, suspicious=False)


def to_pillar_verdict(verdict: DeviceLabelVerdict) -> "PillarVerdict":  # noqa: F821
    """
    Bridge to decision.PillarVerdict. Confidence is fixed at 1.0 on a match:
    this is a string match against a known signature, not a statistical
    estimate, so there is no meaningful "how sure" gradient the way there is
    for jitter margin. Note this pillar reuses the "capture_integrity" name
    deliberately -- it is a second signal feeding the same pillar, not a
    fifth pillar, and fuse() already handles multiple suspicious verdicts
    per name correctly (it just iterates verdicts.values()).
    """
    from decision import PillarVerdict

    if verdict.suspicious:
        return PillarVerdict(
            name="capture_integrity",
            suspicious=True,
            confidence=1.0,
            detail=f"known virtual-camera label match: {verdict.matched_signature}",
        )
    return PillarVerdict(
        name="capture_integrity",
        suspicious=False,
        confidence=0.0,
        detail="device label not in known virtual-camera list",
    )
