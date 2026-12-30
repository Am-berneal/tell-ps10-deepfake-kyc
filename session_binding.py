"""
PS-10 capture-integrity signal #3: session nonce binding.

Honesty note (do not drop this if this file is quoted in the pitch): this
technique is NOT novel. It mirrors the capture-attestation idea raised and
then closed by the WG in w3c/webauthn#1580, and the general shape overlaps
with existing patents on challenge-response camera attestation found during
prior-art review. What's being added here is not a new idea -- it's an
actual runnable, tested implementation of an idea that, elsewhere, exists
only as a declined spec proposal or a patent claim, neither of which you can
clone and run.

Design: the server issues a random nonce at session start. The client is
expected to prove, by some out-of-band channel this module does not
implement (e.g. overlaying the nonce into the video feed, or signing it with
a device-bound key), that the live capture session is the one the nonce was
issued for. This module only implements the issue/verify primitive -- the
"prove it live" half is explicitly out of scope for this MVP, same as the
other three stubbed pillars.
"""

from __future__ import annotations

import hmac
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class SessionBinding:
    nonce: str
    tag: str


def generate_nonce(nbytes: int = 16) -> str:
    """Cryptographically random, hex-encoded. Not sequential, not
    timestamp-derived -- a predictable nonce defeats the whole point."""
    return os.urandom(nbytes).hex()


def bind_session(nonce: str, secret: bytes) -> str:
    """
    HMAC-SHA256 of the nonce under a server-held secret. The client never
    sees `secret`; it only ever sees `nonce` and must return a tag that
    matches once the out-of-band proof-of-liveness channel (not implemented
    here) has bound the nonce to this specific capture session.
    """
    return hmac.new(secret, nonce.encode("utf-8"), "sha256").hexdigest()


def verify_binding(nonce: str, tag: str, secret: bytes) -> bool:
    """Constant-time compare -- a timing side-channel on tag verification
    would undermine the exact kind of attack this is meant to catch."""
    expected = bind_session(nonce, secret)
    return hmac.compare_digest(expected, tag)
