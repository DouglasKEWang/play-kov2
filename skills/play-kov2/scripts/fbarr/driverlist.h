// Minimal standard BurnDriver catalog for the original v007 PGM driver.
extern struct BurnDriver BurnDrvKov2p;
extern struct BurnDriver BurnDrvPgm;
static struct BurnDriver *pDriver[] = { &BurnDrvKov2p, &BurnDrvPgm };
