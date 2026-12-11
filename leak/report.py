"""Reports: Markdown for people, JSON for tools, and a compact AI-ready block."""
from __future__ import annotations

import json

from .security import redact
from .stats import DEFINITE_T, LEAK_T, Verdict


def plain_words(v: Verdict) -> str:
    diff = v.mean_fixed - v.mean_random
    if v.level == "no leak detected":
        return ("The service answered in the same time for both kinds of input. "
                f"No leak was visible in {v.n_fixed + v.n_random} measurements.")
    side = "slower" if diff > 0 else "faster"
    return (f"The service answers {abs(diff):.0f} CPU cycles {side} when the input is close to the "
            "secret. A program on the same ECU can measure this and rebuild the secret step by step. "
            f"An attacker needs about {v.samples_for_leak} measurements to see it.")


def markdown(v: Verdict, title: str, recovered: str | None = None) -> str:
    lines = [f"# Timing leak report: {title}", "",
             f"**Verdict: {v.level.upper()}** (|t| = {abs(v.t):.1f}; leak above {LEAK_T}, "
             f"definite above {DEFINITE_T})", "", plain_words(v), "",
             "| | fixed input | random input |", "|---|---|---|",
             f"| samples | {v.n_fixed} | {v.n_random} |",
             f"| mean cycles | {v.mean_fixed:.1f} | {v.mean_random:.1f} |", "",
             f"Cropping kept the fastest {v.crop * 100:.0f}% of samples (removes preemption spikes)."]
    if recovered:
        lines += ["", f"**Impact proof:** the demo key was rebuilt from timings alone: `{recovered}`"]
    lines += ["", "## AI-ready summary", "Paste this block together with the server source to an AI "
              "assistant and ask which line makes the timing depend on the secret.", "", "```",
              ai_block(v), "```"]
    return redact("\n".join(lines)) + "\n"


def ai_block(v: Verdict) -> str:
    return (f"TIMING-LEAK-CHECK v1 | verdict={v.level} | welch_t={v.t:.2f} | "
            f"mean_fixed={v.mean_fixed:.1f}cyc | mean_random={v.mean_random:.1f}cyc | "
            f"n={v.n_fixed + v.n_random} | crop={v.crop} | "
            "task: find secret-dependent branches, early exits, table lookups or "
            "variable-length loops in the request handler; propose a constant-time fix.")


def to_json(v: Verdict, **extra: object) -> str:
    d = v.to_dict()
    d.update(extra)
    return json.dumps(d, indent=2, default=str)
