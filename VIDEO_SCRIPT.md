# Video script (under 2:50)

**0:00–0:15 — Problem.** A service can reveal a secret through the time it takes to respond. Caption: “Timing leaks”. QNX processes communicate with synchronous message passing, so we measure that local round trip.

**0:15–1:20 — Live demo.** From the project directory, with QNX binaries in `~/qnx/bin` on the VM and SSH access configured for root:

```sh
mkdir -p workspace
ssh -p 2222 root@127.0.0.1 '~/qnx/bin/demo_keyserver --key 00000000000000000000000000000000 > /tmp/qtl-server.log 2>&1 &'
ssh -p 2222 root@127.0.0.1 '~/qnx/bin/probe test 20000 00000000000000000000000000000000' > workspace/leaky.csv
python3 -m leak analyze --csv leaky.csv
ssh -p 2222 root@127.0.0.1 'slay demo_keyserver'
ssh -p 2222 root@127.0.0.1 '~/qnx/bin/demo_keyserver --fixed --key 00000000000000000000000000000000 > /tmp/qtl-server.log 2>&1 &'
ssh -p 2222 root@127.0.0.1 '~/qnx/bin/probe test 20000 00000000000000000000000000000000' > workspace/fixed.csv
python3 -m leak analyze --csv fixed.csv
ssh -p 2222 root@127.0.0.1 'slay demo_keyserver'
```

Show the two analysis reports. Caption: “Early exit vs constant time”.

**1:20–1:45 — Result and impact.** In the measured QNX 8.0 QEMU run, the early-exit server produced “definite leak”, |t| = 33.3; constant-time produced “no leak detected”, |t| = 1.4. A negative result is limited to the samples tested. Caption: “Detect before deployment”.
