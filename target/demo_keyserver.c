/* Demo key server for qnx_timing_leak.
 *
 *   demo_keyserver [--fixed] [--key HEX32]
 *
 * Registers the name "qtl_keyserver" and answers QTL_CHECK messages with 1 (accepted) or 0.
 * Default mode is LEAKY: the compare stops at the first wrong byte, like many real PIN,
 * token and signature checks. --fixed uses a constant-time compare.
 * slow_step() stands for the per-byte work a real check does (decode, lookup, MAC step);
 * it makes the demo visible on fast CPUs. Real services leak with less.
 * Local IPC only: no network code.
 */
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/dispatch.h>
#include <sys/neutrino.h>
#include "qtl_proto.h"

#define WORK 200

static uint8_t secret[QTL_KEYLEN] = {
    0x51, 0xce, 0x7a, 0x5e, 0x0f, 0x1d, 0x2c, 0x3b,
    0x4a, 0x59, 0x68, 0x77, 0x86, 0x95, 0xa4, 0xb3};

static void slow_step(void) {
    for (volatile int i = 0; i < WORK; i++) {
    }
}

static int32_t check_leaky(const uint8_t *k) {
    for (int i = 0; i < QTL_KEYLEN; i++) {
        slow_step();
        if (k[i] != secret[i]) return 0;   /* early exit: time depends on the secret */
    }
    return 1;
}

static int32_t check_fixed(const uint8_t *k) {
    uint8_t diff = 0;
    for (int i = 0; i < QTL_KEYLEN; i++) {
        slow_step();
        diff |= (uint8_t)(k[i] ^ secret[i]);   /* always all 16 bytes, no branch */
    }
    return diff == 0;
}

int qtl_parse_hex(const char *s, uint8_t out[QTL_KEYLEN]) {
    if (strlen(s) != 2 * QTL_KEYLEN) return -1;
    for (int i = 0; i < QTL_KEYLEN; i++) {
        unsigned v;
        if (sscanf(s + 2 * i, "%2x", &v) != 1) return -1;
        out[i] = (uint8_t)v;
    }
    return 0;
}

typedef union {
    uint16_t type;
    struct _pulse pulse;
    qtl_check_t check;
} recv_buf_t;

int main(int argc, char **argv) {
    int fixed = 0;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--fixed") == 0) {
            fixed = 1;
        } else if (strcmp(argv[i], "--key") == 0 && i + 1 < argc) {
            if (qtl_parse_hex(argv[++i], secret) != 0) {
                fprintf(stderr, "--key needs 32 hex digits\n");
                return 2;
            }
        } else {
            fprintf(stderr, "usage: demo_keyserver [--fixed] [--key HEX32]\n");
            return 2;
        }
    }
    name_attach_t *att = name_attach(NULL, QTL_NAME, 0);
    if (att == NULL) {
        perror("name_attach");
        return 1;
    }
    printf("demo_keyserver ready (%s compare)\n", fixed ? "constant-time" : "LEAKY");
    fflush(stdout);
    for (;;) {
        recv_buf_t m;
        struct _msg_info info;
        int rcvid = MsgReceive(att->chid, &m, sizeof m, &info);
        if (rcvid == -1) continue;
        if (rcvid == 0) {
            if (m.pulse.code == _PULSE_CODE_DISCONNECT) ConnectDetach(m.pulse.scoid);
            continue;
        }
        if (m.type == _IO_CONNECT) {
            MsgReply(rcvid, EOK, NULL, 0);
            continue;
        }
        if (m.type != QTL_CHECK || info.srcmsglen < (int)sizeof(qtl_check_t)) {
            MsgError(rcvid, ENOSYS);
            continue;
        }
        int32_t ok = fixed ? check_fixed(m.check.key) : check_leaky(m.check.key);
        MsgReply(rcvid, EOK, &ok, sizeof ok);
    }
}
