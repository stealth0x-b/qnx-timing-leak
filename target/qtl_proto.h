/* Shared message format between probe and demo key server. */
#ifndef QTL_PROTO_H
#define QTL_PROTO_H
#include <stdint.h>
#include <sys/iomsg.h>

#define QTL_NAME   "qtl_keyserver"
#define QTL_KEYLEN 16
#define QTL_CHECK  (_IO_MAX + 1)   /* user message type, outside the I/O range */

typedef struct {
    uint16_t type;
    uint16_t subtype;
    uint8_t  key[QTL_KEYLEN];
} qtl_check_t;

int qtl_parse_hex(const char *s, uint8_t out[QTL_KEYLEN]);
#endif
