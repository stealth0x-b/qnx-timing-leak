# qnx-timing-leak

**Does your QNX service leak its secret through *time*?**

On QNX 8.0 every service is a separate process reached by a synchronous `MsgSend`.
Any process on the same ECU can time that call with `ClockCycles()`. If a service
that guards a secret — a digital car key, an update-signature check, a PIN — takes
a different amount of time depending on the secret, an attacker on the same chip can
measure thousands of calls and rebuild the secret, one byte at a time. This is a
classic timing side channel (Kocher, 1996); the surprise is that almost nobody tests
for it *across QNX message passing*, where the channel is clean and local.

This tool measures it and proves the impact.

## What it does
1. `target/demo_keyserver.c` — a demo QNX service that checks a 16-byte key. Default
   mode is **leaky** (early-exit compare, like most real checks); `--fixed` is a
   constant-time compare.
2. `target/probe.c` — a QNX client that times the `MsgSend` round trip with
   `ClockCycles()`, pins itself to one CPU and runs at a fixed priority. It writes
   `class,cycles` CSV lines (dudect two-class design), or, in `recover` mode, attempts to rebuild
   the demo key from timings alone.
3. `leak/` — the host analyzer: a Welch *t*-test with dudect-style percentile cropping
   and Welford statistics. Verdict: |t| > 4.5 = leak, > 10 = definite leak. It also
   estimates how many measurements an attacker needs, and writes a report in plain
   language, in JSON, and as an **AI-ready block** you paste to an assistant together
   with the handler source to locate the leaking line.
4. `--sim` mode — reproduces the whole thing without a QNX board, so you can see a
   leaky service caught and a constant-time one cleared.

## Method
dudect (Reparaz, Balasch, Verbauwhede, *"Dude, is my code constant time?"*, DATE 2017):
feed two input classes, test whether their timing distributions differ, crop the tail
that preemption adds. Cropping matters less on an RTOS than on Linux but is not zero.

## Try it without hardware
```
python -m leak sim --mode leaky  --recover    # caught, and the demo key rebuilt
python -m leak sim --mode fixed                # cleared
```
Reports land in `./workspace/`.

## On a real QNX 8.0 target
```
qcc -Vgcc_ntox86_64 -o demo_keyserver target/demo_keyserver.c
qcc -Vgcc_ntox86_64 -o probe          target/probe.c
on the target:  ./demo_keyserver &        (add --fixed to test the safe version)
                ./probe test 200000 00000000000000000000000000000000 > out.csv
on the host:    mv out.csv workspace/ ; python -m leak analyze --csv out.csv
```

## Honest limits
- Absolute cycle counts and the samples-needed estimate must be re-measured on the real ECU.
- The analyzer is a leak **detector**, not a prover: "no leak detected" means none was
  visible at this sample size, not that none exists. Raise `--samples` to push further.
- `recover` rebuilds the demo key in the simulator. On QEMU it did not converge with 101–301 samples per guess; full recovery on hardware needs more samples or a more robust statistic. Leak detection is the verified feature.

## Safety
No network code, no listening ports, no shell. Host side is Python standard library only.
All file I/O is confined to `./workspace/`. Reports redact emails, home paths, usernames
and non-VM IP addresses. See `SECURITY.md`. Run `python scripts/check_before_publish.py`
before sharing anything.

MIT License. (c) 2026 Stealth0x.

## Verified on real QNX 8.0

QNX SDP 8.0, QEMU x86_64 VM:

- All target C programs compile with `qcc -Vgcc_ntox86_64 -Wall -Wextra` with no warnings.
- The demo server in early-exit mode produced **definite leak**, |t| = 33.3 (20,000 samples); constant-time mode produced **no leak detected**, |t| = 1.4.

A second independent run (the one recorded in the demo video) gave |t| = 294.6 for the early-exit server and |t| = 1.8 for the constant-time server (leak threshold 4.5).

Measurement note: the QNX 8.0 VM ran in QEMU with CPU emulation (no KVM acceleration), so absolute timings differ from real hardware; verdicts and pass/fail results are what is verified.
