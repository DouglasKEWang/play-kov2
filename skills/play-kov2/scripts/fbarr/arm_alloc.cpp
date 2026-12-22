// v007's 32-bit ARM7 host page table uses sizeof(int) per host pointer.
// Adapt only the host allocation size, leaving CPU and driver sources unchanged.
// The pinned arm7_intf.cpp contains one malloc call for the page tables.
#include <stdlib.h>

static void* pointerTable(size_t n) {
    const size_t entries = n / sizeof(int);
    void* table = calloc(entries, sizeof(unsigned char*));
    if (!table) abort();
    return table;
}
#define malloc(n) pointerTable(n)
#include "arm7_intf.cpp"
#undef malloc
