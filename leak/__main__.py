"""Command line.

  python -m leak sim --mode leaky|fixed [--samples N] [--recover]
  python -m leak analyze --csv FILE        (CSV written by target/probe on QNX)

All output files go to ./workspace/ only.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .recover import recover_key
from .report import markdown, to_json
from .security import SecurityError, Workspace
from .sim import SimServer, dudect_samples
from .stats import analyze

MAX_CSV_BYTES = 64 * 1024 * 1024
MAX_ROWS = 5_000_000
DEMO_KEY = bytes.fromhex("51ce7a5e0f1d2c3b4a5968778695a4b3")


def parse_csv(text: str) -> list[tuple[int, float]]:
    """Tolerant parser for 'class,cycles' lines. Anything else is ignored."""
    out: list[tuple[int, float]] = []
    for line in text.splitlines():
        parts = line.strip().split(",")
        if len(parts) != 2 or parts[0] not in ("0", "1"):
            continue
        try:
            x = float(parts[1])
        except ValueError:
            continue
        if 0 < x < 1e12:
            out.append((int(parts[0]), x))
        if len(out) >= MAX_ROWS:
            break
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="leak")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sim")
    s.add_argument("--mode", choices=["leaky", "fixed"], default="leaky")
    s.add_argument("--samples", type=int, default=20000)
    s.add_argument("--recover", action="store_true")
    a = sub.add_parser("analyze")
    a.add_argument("--csv", required=True, help="file name inside ./workspace")
    ap.add_argument("--workspace", default="workspace")
    args = ap.parse_args(argv)
    ws = Workspace(Path(args.workspace))
    try:
        if args.cmd == "sim":
            n = max(100, min(args.samples, 1_000_000))
            srv = SimServer(DEMO_KEY, leaky=args.mode == "leaky")
            v = analyze(dudect_samples(srv, n))
            rec = None
            if args.recover:
                key, _ = recover_key(srv.time)
                rec = key.hex()
            title = f"simulated key server ({args.mode})"
        else:
            p = ws.path(args.csv)
            if p.stat().st_size > MAX_CSV_BYTES:
                raise SecurityError("CSV too large")
            v = analyze(parse_csv(p.read_text(encoding="utf-8", errors="replace")))
            rec, title = None, f"measurements {args.csv}"
        ws.path("report.md").write_text(markdown(v, title, rec), encoding="utf-8")
        ws.path("report.json").write_text(to_json(v, recovered_key=rec), encoding="utf-8")
        print(f"{v.level}: |t|={abs(v.t):.1f}" + (f" | recovered demo key {rec}" if rec else ""))
        print("report: workspace/report.md")
        return 2 if v.level != "no leak detected" else 0
    except (SecurityError, ValueError, OSError) as exc:
        print(f"refused: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
