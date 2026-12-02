/* Autosave as a real save: the game's own save routine, run between two frames.
 *
 * The church save is a job (020aad2c, one step per frame); its heavy step calls the serialiser 020a9ec8(job, save data,
 * flags, 0), which writes the whole save (0x6FE4 bytes, CRCs included) into a buffer, and the job then sends the buffer to
 * the save chip twice (0x10 and 0x8010). Here the serialiser is called when the ARM9 idles (every game thread is
 * waiting then, none is half way through a change), the buffer goes into the chip image, and the
 * save file is written. What a church save also does around it (the dialogue, the lock of the card bus) isn't needed.
 * Only the USA game's addresses are known (checked by the code at the address); other builds simply don't do it.
 *
 * realsave_request(snapshot file): at the next safe frame the save is written, then the live snapshot is taken (so the
 * snapshot is the newer of the two and "newest wins" at start keeps working). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "nds.h"
#ifdef _WIN32
#include <direct.h>
#define RS_MKDIR(p) _mkdir(p)
#else
#include <sys/stat.h>
#define RS_MKDIR(p) mkdir(p, 0755)
#endif

extern uint64_t g_frame;
extern char g_scene_map[32], g_scene_movie[32];
extern uint64_t g_scene_movie_frame;
int session_requested(void);
void snapshot_request(const char* path);
int snapshot_available(void);
void backup_poke(uint32_t off, const uint8_t* d, uint32_t n);
void backup_flush(void);
const uint8_t* backup_image(uint32_t* size);
int threads_on_arm9_thread(void);

#define SER 0x020A9EC8u         /* serialiser: job, save data, flags, 0 -> r0 != 0 on success */
#define FLAGS_FN 0x0202C550u    /* the church scene's flag source */
#define SAVE_DATA 0x0211E33Cu
#define IOBUF_PTR 0x02108E00u   /* the job points this at the buffer while the serialiser runs */
#define SIZE 0x6FE4u

static void note_place(void);
static int g_want, g_wrote, g_ok_count;
static uint64_t g_want_frame;
static char g_snap[600];

static int known_game(void) {   /* the USA game's serialiser starts like this */
    return mem_read32(SER) == 0xE92D4FF0u && mem_read32(SER + 4) == 0xE24DDF43u && mem_read32(FLAGS_FN) == 0xE92D4008u;
}

void realsave_request(const char* snapfile) {
    snprintf(g_snap, sizeof g_snap, "%s", snapfile ? snapfile : "");
    g_want = 1; g_want_frame = g_frame;
}
int realsave_wrote(void) { int w = g_wrote; g_wrote = 0; return w; }
int realsave_count(void) { return g_ok_count; }

static void keep_previous_save(void) {   /* once per run: the save file as it was before the first autosave, in backups/ */
    static int done; if (done) return; done = 1;
    uint32_t n; const uint8_t* img = backup_image(&n); (void)img;
    extern const char* backup_path(void);
    const char* sp = backup_path(); if (!sp || !sp[0]) return;
    FILE* f = fopen(sp, "rb"); if (!f) return;
    static uint8_t buf[0x20000]; size_t got = fread(buf, 1, sizeof buf, f); fclose(f);
    if (!got) return;
    time_t now = time(NULL); struct tm* t = localtime(&now);
    char p[96]; snprintf(p, sizeof p, "backups/before-autosave-%04d%02d%02d-%02d%02d%02d.sav", t->tm_year + 1900, t->tm_mon + 1, t->tm_mday, t->tm_hour, t->tm_min, t->tm_sec);
    RS_MKDIR("backups");
    FILE* o = fopen(p, "wb"); if (o) { fwrite(buf, 1, got, o); fclose(o); }
}

/* the save itself; 1 = written. The ARM9's idle thread has a tiny stack, so the call runs on the DTCM's middle (8 KB):
 * its content is put back afterwards; nothing else runs meanwhile, and the serialiser doesn't read it. */
extern uint32_t g_dtcm_base;
#define STK_LO 0x0400u
#define STK_LEN 0x2000u
static int do_save(Cpu* c) {
    Cpu keep = *c;
    static uint8_t stash[STK_LEN];
    for (uint32_t i = 0; i < STK_LEN; i++) stash[i] = mem_read8(g_dtcm_base + STK_LO + i);
    uint32_t top = g_dtcm_base + STK_LO + STK_LEN;
    uint32_t job = top - 32;                                      /* the job (12 bytes) */
    uint32_t buf = SAVE_DATA + 0x1C + 0x29000;                     /* where the church job's state 0 puts it */
    mem_write8(job, 1); mem_write8(job + 1, 0); mem_write32(job + 4, buf); mem_write32(job + 8, 0);
    c->r[13] = job - 16; c->r[14] = 0; c->r[0] = 0;
    dispatch_call(c, FLAGS_FN, 0);
    uint32_t flags = (c->r[0] ? 1u | 0x14u : 1u);
    c->r[13] = job - 16;
    mem_write32(IOBUF_PTR, buf);
    c->r[0] = job; c->r[1] = SAVE_DATA; c->r[2] = flags; c->r[3] = 0; c->r[14] = 0;
    dispatch_call(c, SER, 0);
    int ok = c->r[0] != 0;
    mem_write32(IOBUF_PTR, 0);
    *c = keep;
    for (uint32_t i = 0; i < STK_LEN; i++) mem_write8(g_dtcm_base + STK_LO + i, stash[i]);
    if (!ok) return 0;
    static uint8_t data[SIZE];
    for (uint32_t i = 0; i < SIZE; i++) data[i] = mem_read8(buf + 0x10 + i);
    keep_previous_save();
    backup_poke(0x0010, data, SIZE);
    backup_poke(0x8010, data, SIZE);
    backup_flush();
    return 1;
}

/* called when the ARM9 is about to idle (cpu_bios.c: CP15 wait for interrupt): every game thread is waiting */
void realsave_hook(Cpu* c) {
    static long long test_at = -2;
    if (test_at == -2) { const char* e = getenv("DQIX_REALSAVE_AT"); test_at = e ? atoll(e) : -1; }
    if (test_at >= 0 && g_frame >= (uint64_t)test_at) { test_at = -1; g_want = 1; g_snap[0] = 0; g_want_frame = g_frame; }
    if (!g_want) return;
    if (!threads_on_arm9_thread()) return;
    g_want = 0;
    int ok = 0;
    const char* off = getenv("DQIX_REALSAVE");
    if (!(off && !strcmp(off, "0")) && g_scene_map[0] != 'B' && !(g_scene_movie[0] && g_frame - g_scene_movie_frame < 600) && known_game()) ok = do_save(c);
    if (ok) { g_wrote = 1; g_ok_count++; }
    fprintf(stderr, "[REALSAVE] frame %llu: %s\n", (unsigned long long)g_frame, ok ? "real save written" : "not possible now (snapshot only)");
    if (g_snap[0]) { note_place(); snapshot_request(g_snap); }
}

/* where the autosave was taken: autosave.map keeps "<time> <map code>" for the last few (the dialog at start shows it) */
static void note_place(void) {
    char keep[8][64]; int n = 0;
    FILE* f = fopen("autosave.map", "r");
    if (f) { char l[64]; while (n < 7 && fgets(l, sizeof l, f)) snprintf(keep[n++], 64, "%s", l); fclose(f); }
    f = fopen("autosave.map", "w");
    if (!f) return;
    for (int i = n > 6 ? n - 6 : 0; i < n; i++) fputs(keep[i], f);
    fprintf(f, "%ld %s%c", (long)time(NULL), g_scene_map[0] ? g_scene_map : "-", 10);
    fclose(f);
}
int realsave_place(long when, char* out, size_t cap) {      /* the map code noted nearest to this time (within 10 s) */
    FILE* f = fopen("autosave.map", "r"); if (!f) return 0;
    char l[64], code[40]; long t, bestd = 11; int got = 0;
    while (fgets(l, sizeof l, f)) if (sscanf(l, "%ld %39s", &t, code) == 2) { long d = t > when ? t - when : when - t; if (d < bestd) { bestd = d; snprintf(out, cap, "%s", code); got = 1; } }
    fclose(f);
    return got && strcmp(out, "-") != 0;
}

/* every frame (the autosave's own bookkeeping): if the hook never got a safe frame, the snapshot is taken anyway */
void realsave_tick(void) {
    if (g_want && g_frame > g_want_frame + 600) { g_want = 0; if (g_snap[0]) { note_place(); snapshot_request(g_snap); } }
}
