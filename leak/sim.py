"""Simulator: realistic MsgSend round-trip timings without a QNX target.

Model of the demo key server: a fixed IPC cost, plus a per-byte check cost for every byte
the compare routine examines, plus RTOS noise (small Gaussian jitter and rare preemption
spikes). The leaky server stops at the first wrong byte; the fixed one always checks all 16.
"""
from __future__ import annotations

import random

KEY_LEN = 16
BASE_CYCLES = 4200.0     # IPC round trip (send, receive, reply)
PER_BYTE = 60.0          # cost of checking one key byte
JITTER = 25.0
SPIKE_P = 0.004          # chance of a preemption/interrupt spike
SPIKE = 9000.0
SUCCESS = 150.0          # the accept path does extra work (unlock, log)


class SimServer:
    def __init__(self, key: bytes, leaky: bool, seed: int = 1) -> None:
        if len(key) != KEY_LEN:
            raise ValueError("key must be 16 bytes")
        self.key = key
        self.leaky = leaky
        self.rng = random.Random(seed)

    def checked_bytes(self, guess: bytes) -> int:
        if not self.leaky:
            return KEY_LEN
        n = 0
        for a, b in zip(self.key, guess):
            n += 1
            if a != b:
                break
        return n

    def time(self, guess: bytes) -> float:
        t = BASE_CYCLES + PER_BYTE * self.checked_bytes(guess) + self.rng.gauss(0.0, JITTER)
        if guess == self.key:
            t += SUCCESS
        if self.rng.random() < SPIKE_P:
            t += self.rng.random() * SPIKE
        return t


def dudect_samples(server: SimServer, n: int, seed: int = 2) -> list[tuple[int, float]]:
    """Class 0: a fixed guess sharing the first 8 key bytes. Class 1: random guesses."""
    rng = random.Random(seed)
    fixed = server.key[:8] + bytes(8)
    out: list[tuple[int, float]] = []
    for _ in range(n):
        c = rng.randrange(2)
        g = fixed if c == 0 else bytes(rng.randrange(256) for _ in range(KEY_LEN))
        out.append((c, server.time(g)))
    return out
