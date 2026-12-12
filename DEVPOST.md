# qnx_timing_leak

Author: Stealth0x

## Inspiration

Timing differences in QNX message passing can reveal secrets.

## What it does

Measures demo-service response timings and analyzes two classes with a Welch t-test.

## How we built it

A QNX C demo server and probe use MsgSend and ClockCycles; a Python standard-library analyzer reports results.

## Challenges

Preemption adds noise; percentile cropping reduces its effect.

## Accomplishments

On QNX 8.0 QEMU, early exit yielded definite leak, |t| = 33.3 with 20,000 samples; constant-time yielded no leak detected, |t| = 1.4.

## What we learned

No leak detected is limited to the tested sample size. Recovery rebuilt the demo key in simulation but did not converge on QEMU with 101–301 samples per guess.

## What's next

Full hardware recovery needs more samples or a more robust statistic.

## Built with

QNX SDP 8.0, QEMU x86_64, C, Python standard library, qcc.
