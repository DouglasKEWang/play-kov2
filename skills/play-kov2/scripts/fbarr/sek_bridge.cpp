// RR's uncalled assembly-only Lua callback references a PC even in Musashi builds.
// Satisfy its declaration locally without changing the CPU or driver sources.
#ifndef BUILD_A68K
static struct { unsigned pc; } M68000_regs = {};
#endif
#include "sek.cpp"
