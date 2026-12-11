"""Leakage statistics: Welch t-test with dudect-style percentile cropping.

Method from Reparaz, Balasch, Verbauwhede, "Dude, is my code constant time?" (DATE 2017):
measure the target with two input classes (fixed secret-relevant input vs random input),
then test whether the two timing distributions differ. Cropping removes the long right
tail caused by interrupts and preemption, which on an RTOS is small but not zero.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

LEAK_T: float = 4.5        # |t| above this: leak (dudect threshold)
DEFINITE_T: float = 10.0   # |t| above this: definite leak
CROP_PERCENTILES: tuple[float, ...] = (1.0, 0.99, 0.95, 0.90, 0.80)


@dataclass
class Welford:
    """Numerically stable running mean/variance."""
    n: int = 0
    mean: float = 0.0
    m2: float = 0.0

    def add(self, x: float) -> None:
        self.n += 1
        d = x - self.mean
        self.mean += d / self.n
        self.m2 += d * (x - self.mean)

    @property
    def var(self) -> float:
        return self.m2 / (self.n - 1) if self.n > 1 else 0.0


@dataclass
class TTest:
    a: Welford = field(default_factory=Welford)
    b: Welford = field(default_factory=Welford)

    def add(self, cls: int, x: float) -> None:
        (self.a if cls == 0 else self.b).add(x)

    @property
    def t(self) -> float:
        if self.a.n < 2 or self.b.n < 2:
            return 0.0
        se = math.sqrt(self.a.var / self.a.n + self.b.var / self.b.n)
        if se == 0.0:
            return 0.0 if self.a.mean == self.b.mean else math.copysign(math.inf, self.a.mean - self.b.mean)
        return (self.a.mean - self.b.mean) / se


def percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        raise ValueError("no samples")
    k = min(len(sorted_vals) - 1, max(0, int(math.ceil(p * len(sorted_vals))) - 1))
    return sorted_vals[k]


@dataclass(frozen=True)
class Verdict:
    t: float
    crop: float
    n_fixed: int
    n_random: int
    mean_fixed: float
    mean_random: float
    level: str          # "no leak detected" | "leak" | "definite leak"
    samples_for_leak: int | None   # estimate of samples an attacker needs to see it

    def to_dict(self) -> dict[str, object]:
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


def analyze(samples: list[tuple[int, float]]) -> Verdict:
    """samples: (class, cycles) with class 0 = fixed input, 1 = random input."""
    if len(samples) < 20:
        raise ValueError("need at least 20 samples")
    vals = sorted(x for _, x in samples)
    best: tuple[float, float, TTest] | None = None
    for p in CROP_PERCENTILES:
        cut = percentile(vals, p)
        tt = TTest()
        for c, x in samples:
            if x <= cut:
                tt.add(c, x)
        t = tt.t
        if best is None or abs(t) > abs(best[0]):
            best = (t, p, tt)
    assert best is not None
    t, p, tt = best
    at = abs(t)
    level = "definite leak" if at > DEFINITE_T else "leak" if at > LEAK_T else "no leak detected"
    n = tt.a.n + tt.b.n
    # |t| grows ~ sqrt(n): samples needed to cross the leak threshold.
    need = None if at == 0 or math.isinf(at) else max(20, int(math.ceil(n * (LEAK_T / at) ** 2)))
    return Verdict(t, p, tt.a.n, tt.b.n, tt.a.mean, tt.b.mean, level, need)
