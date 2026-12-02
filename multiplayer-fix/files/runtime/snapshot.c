/* Live snapshots of the running game (like an emulator's savestates).
 *
 * The emulated DS's whole state is (build.mk, SNAP_CORE): the variables of the
 * emulation's files, which the build puts into two sections of their own
 * (.dqd, .dqb), and the native stacks of the game's threads (threads.c: one
 * region at a fixed address). The program always loads at the same address, so
 * the pointers in that state stay valid in another run of the same build.
 *
 * Taking one: snapshot_request() asks; at the next frame (io.c, right before
 * the window's frame, on the ARM9's stack) snapshot_point() switches to a
 * helper stack of its own, which writes the sections and the used part of
 * every thread's stack to the file, then switches back. Loading one:
 * snapshot_boot() (threads_run_arm9, instead of starting the game) reads the
 * file, copies it all back and continues in the thread that took it, as if the
 * switch had just returned.
 *
 * Kept across a load (snapshot_keep): what belongs to this run, not to the
 * game - pointers to this run's heap (the ROM, the overlays' images, the
 * function tables), the save chip and its file (a load never changes your save
 * file), test settings.
 *
 * File: "DQIXSNP1", version, build (hash of the program's code), frame, time,
 * section sizes, then the sections, then regions {address, length, bytes}. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "nds.h"
#include "coro.h"
#include "snapshot.h"
#include "session.h"

int threads_stack_regions(void** lo, size_t* len, int max);
int threads_on_arm9_thread(void);
Coro* threads_current_arm9_coro(void);
void threads_after_snapshot_load(void);
void threads_commit_live_stacks(void);

#if defined(_WIN32) && defined(DQIX_MPFIX) && defined(DQIX_CORO_OWN)
#include <windows.h>

#define SNAP_MAGIC "DQIXSNP1"
#define SNAP_VERSION 1u
#define MAX_KEEP 256
#define MAX_REGIONS 160

typedef struct { void* p; size_t n; } Keep;
static Keep g_keep[MAX_KEEP]; static int g_nkeep;
static int g_inited, g_ok;
static uint8_t *g_dqd, *g_dqb; static size_t g_dqd_n, g_dqb_n;
static uint64_t g_build;
static char g_want_path[600]; static volatile int g_want;
static char g_last_path[600]; static volatile long g_last_time; static volatile int g_last_ok = -1;
static volatile uint64_t g_last_frame;

void snapshot_keep(void* p, size_t n) {
    if (g_nkeep < MAX_KEEP) { g_keep[g_nkeep].p = p; g_keep[g_nkeep].n = n; g_nkeep++; }
}

static uint8_t* own_module(void) {         /* the program, or this copy of dqixcore.dll */
    HMODULE h = NULL;
    GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)(void*)&own_module, &h);
    return (uint8_t*)h;
}
static int find_section(const char* name, uint8_t** p, size_t* n) {
    uint8_t* m = own_module();
    IMAGE_NT_HEADERS* nt = (IMAGE_NT_HEADERS*)(m + ((IMAGE_DOS_HEADER*)m)->e_lfanew);
    IMAGE_SECTION_HEADER* s = IMAGE_FIRST_SECTION(nt);
    for (unsigned i = 0; i < nt->FileHeader.NumberOfSections; i++)
        if (!strncmp((const char*)s[i].Name, name, 8)) { *p = m + s[i].VirtualAddress; *n = s[i].Misc.VirtualSize; return 1; }
    return 0;
}

void card_snapshot_keeps(void); void dispatch_snapshot_keeps(void); void main_snapshot_keeps(void);
void input_snapshot_keeps(void); void gpu3d_snapshot_keeps(void); void threads_snapshot_keeps(void);
void io_snapshot_keeps(void); void cpu_bios_snapshot_keeps(void); void air_snapshot_keeps(void);

static void init(void) {
    if (g_inited) return;
    g_inited = 1;
    uint8_t* m = own_module();
    IMAGE_NT_HEADERS* nt = (IMAGE_NT_HEADERS*)(m + ((IMAGE_DOS_HEADER*)m)->e_lfanew);
    uint8_t* sb; size_t ss;
    g_ok = (uintptr_t)m == (uintptr_t)nt->OptionalHeader.ImageBase      /* loaded where it was linked */
        && find_section(".dqd", &g_dqd, &g_dqd_n) && find_section(".dqb", &g_dqb, &g_dqb_n)
        && threads_stacks(&sb, &ss);
    {   /* the build: a hash of the program's code (a snapshot only fits the program that took it) */
        uint8_t* t; size_t tn; uint64_t h = 1469598103934665603ull;
        if (find_section(".text", &t, &tn)) for (size_t i = 0; i < tn; i += 7) { h ^= t[i]; h *= 1099511628211ull; }
        h ^= g_dqd_n * 31 + g_dqb_n;
        g_build = h;
    }
    card_snapshot_keeps(); dispatch_snapshot_keeps(); main_snapshot_keeps(); input_snapshot_keeps();
    gpu3d_snapshot_keeps(); threads_snapshot_keeps(); io_snapshot_keeps(); cpu_bios_snapshot_keeps(); air_snapshot_keeps();
    snapshot_keep(&g_frame_limit, sizeof g_frame_limit);
    LOG_INFO("snapshot: %s (state %zu + %zu bytes)\n", g_ok ? "available" : "not available in this build/run", g_dqd_n, g_dqb_n);
}

int snapshot_available(void) { init(); return g_ok; }

void snapshot_request(const char* path) {
    init();
    if (!g_ok) return;
    snprintf(g_want_path, sizeof g_want_path, "%s", path);
    g_want = 1;
}
int snapshot_last(char* path, size_t n, long* when, uint64_t* frame) {
    if (path) snprintf(path, n, "%s", g_last_path);
    if (when) *when = g_last_time;
    if (frame) *frame = g_last_frame;
    return g_last_ok;
}

/* ---------------------------------------------------------------- taking one */
typedef struct { char magic[8]; uint32_t version, nregions; uint64_t build, frame; int64_t time; uint64_t dqd_n, dqb_n; } Header;
typedef struct { uint64_t addr, len; } RegionHdr;

static Coro g_worker; static Coro* g_back;
static uint8_t* g_worker_stack;
static int write_all(FILE* f, const void* p, size_t n) { return fwrite(p, 1, n, f) == n; }

static int save_now(const char* path) {
    void* lo[MAX_REGIONS]; size_t len[MAX_REGIONS];
    int nr = threads_stack_regions(lo, len, MAX_REGIONS);
    if (nr < 0) return 0;
    char tmp[620]; snprintf(tmp, sizeof tmp, "%s.tmp", path);
    FILE* f = fopen(tmp, "wb");
    if (!f) return 0;
    Header h; memset(&h, 0, sizeof h);
    memcpy(h.magic, SNAP_MAGIC, 8); h.version = SNAP_VERSION; h.nregions = (uint32_t)nr;
    h.build = g_build; h.frame = g_frame; h.time = (int64_t)time(NULL); h.dqd_n = g_dqd_n; h.dqb_n = g_dqb_n;
    int ok = write_all(f, &h, sizeof h) && write_all(f, g_dqd, g_dqd_n) && write_all(f, g_dqb, g_dqb_n);
    for (int i = 0; ok && i < nr; i++) {
        RegionHdr r = { (uint64_t)(uintptr_t)lo[i], (uint64_t)len[i] };
        ok = write_all(f, &r, sizeof r) && write_all(f, lo[i], len[i]);
    }
    if (fclose(f) != 0) ok = 0;
    if (ok) {                                           /* the one before stays as <file>.prev */
        char prev[620]; snprintf(prev, sizeof prev, "%s.prev", path);
        MoveFileExA(path, prev, MOVEFILE_REPLACE_EXISTING);
        ok = MoveFileExA(tmp, path, MOVEFILE_REPLACE_EXISTING) != 0;
    }
    if (!ok) remove(tmp);
    return ok;
}

static void worker_main(void) {
    for (;;) {
        int ok = save_now(g_want_path);
        snprintf(g_last_path, sizeof g_last_path, "%s", g_want_path);
        g_last_frame = g_frame; g_last_time = (long)time(NULL); g_last_ok = ok;
        LOG_INFO("snapshot: %s %s at frame %llu\n", ok ? "saved" : "could not save", g_want_path, (unsigned long long)g_frame);
        coro_switch(&g_worker, g_back);
    }
}

void snapshot_point(void) {
    {   /* tests: DQIX_SNAPSHOT_EXTRACT=snapshot,out.sav writes the save inside a snapshot (frame 5) and stops */
        static int done; const char* e = getenv("DQIX_SNAPSHOT_EXTRACT");
        if (e && !done && g_frame >= 5) { done = 1; init(); char in[600]; const char* c = strchr(e, ',');
            if (c) { snprintf(in, sizeof in, "%.*s", (int)(c - e), e); int r = snapshot_extract_save(in, c + 1); fprintf(stderr, "snapshot extract: %s\n", r ? "ok" : "failed"); exit(r ? 0 : 1); } }
    }
    {   /* tests: DQIX_SNAPSHOT_AT=frame[,file] takes one at that frame (default test.snap) */
        static long long at = -2; static char p[600];
        if (at == -2) { const char* e = getenv("DQIX_SNAPSHOT_AT"); at = -1;
            if (e) { at = atoll(e); const char* c = strchr(e, ','); snprintf(p, sizeof p, "%s", c ? c + 1 : "test.snap"); } }
        if (at >= 0 && g_frame >= (uint64_t)at) { at = -1; snapshot_request(p); }
    }
    session_resume_point();                              /* playing together: every console of the session, same frame */
    if (!g_want || !g_ok || !threads_on_arm9_thread()) return;
    g_want = 0;
    char p[600]; snprintf(p, sizeof p, "%s", g_want_path);
    snapshot_take(p);
}

/* take one now (on the game's ARM9 thread, at the frame's snapshot point); 1 = written. A load continues in here. */
int snapshot_take(const char* path) {
    init();
    if (!g_ok || !threads_on_arm9_thread()) return 0;
    if (!g_worker_stack) {
        g_worker_stack = VirtualAlloc(NULL, 1u << 20, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
        if (!g_worker_stack) return 0;
        coro_create_on(&g_worker, worker_main, g_worker_stack, 1u << 20);
    }
    snprintf(g_want_path, sizeof g_want_path, "%s", path);
    /* the game thread's registers go onto its own stack (and its sp into its Thread), the helper copies everything;
     * a load continues right here */
    g_back = threads_current_arm9_coro();
    coro_switch(g_back, &g_worker);
    return g_last_ok == 1;
}

/* the save (the save chip's contents) inside a snapshot this program can load, written to out as a .sav (the save editor) */
int snapshot_extract_save(const char* path, const char* out) {
    if (!snapshot_probe(path, NULL, NULL)) return 0;
    uint32_t n; const uint8_t* b = backup_image(&n);
    if (!n || b < g_dqb || b + n > g_dqb + g_dqb_n) return 0;        /* (the save chip is part of the state) */
    uint64_t at = sizeof(Header) + g_dqd_n + (uint64_t)(b - g_dqb);
    FILE* f = fopen(path, "rb");
    if (!f) return 0;
    uint8_t* buf = malloc(n);
    int ok = buf && _fseeki64(f, (long long)at, SEEK_SET) == 0 && fread(buf, 1, n, f) == n;
    fclose(f);
    if (ok) { FILE* o = fopen(out, "wb"); ok = o && fwrite(buf, 1, n, o) == n; if (o && fclose(o) != 0) ok = 0; }
    free(buf);
    return ok;
}

/* the frame a snapshot file was taken at, whichever program made it (1 = readable) */
int snapshot_frame_of(const char* path, uint64_t* frame) {
    FILE* f = fopen(path, "rb");
    if (!f) return 0;
    Header h; int ok = fread(&h, 1, sizeof h, f) == sizeof h && !memcmp(h.magic, SNAP_MAGIC, 8) && h.version == SNAP_VERSION;
    fclose(f);
    if (ok) *frame = h.frame;
    return ok;
}

/* does this file hold a snapshot this program can load? (when it was taken, its frame) */
int snapshot_probe(const char* path, long* when, uint64_t* frame) {
    init();
    if (!g_ok) return 0;
    FILE* f = fopen(path, "rb");
    if (!f) return 0;
    Header h; int ok = fread(&h, 1, sizeof h, f) == sizeof h && !memcmp(h.magic, SNAP_MAGIC, 8) && h.version == SNAP_VERSION
                       && h.build == g_build && h.dqd_n == g_dqd_n && h.dqb_n == g_dqb_n && h.nregions <= MAX_REGIONS;
    if (ok) { _fseeki64(f, 0, SEEK_END); ok = (uint64_t)_ftelli64(f) > sizeof h + g_dqd_n + g_dqb_n; }
    fclose(f);
    if (ok) { if (when) *when = (long)h.time; if (frame) *frame = h.frame; }
    return ok;
}

/* DQIX_SNAPSHOT_DEBUG: a crash prints where (and the return addresses on the stack), for addr2line */
static LONG WINAPI crash_print(EXCEPTION_POINTERS* e) {
    CONTEXT* c = e->ContextRecord;
    uint8_t* m = own_module(); uint8_t* t; size_t tn;
    fprintf(stderr, "snapshot debug: exception %08lx at rip %p (rsp %p) addr %p\n", e->ExceptionRecord->ExceptionCode,
            (void*)c->Rip, (void*)c->Rsp, e->ExceptionRecord->NumberParameters > 1 ? (void*)e->ExceptionRecord->ExceptionInformation[1] : NULL);
    if (find_section(".text", &t, &tn)) {
        uint64_t* s = (uint64_t*)c->Rsp; int shown = 0;
        for (int i = 0; i < 4096 && shown < 40; i++) {
            MEMORY_BASIC_INFORMATION mi;
            if (((uintptr_t)(s + i) & 0xFFF) == 0 && (!VirtualQuery(s + i, &mi, sizeof mi) || mi.State != MEM_COMMIT)) break;
            if (s[i] >= (uint64_t)(uintptr_t)t && s[i] < (uint64_t)(uintptr_t)(t + tn)) { fprintf(stderr, "  [%d] %p\n", i, (void*)s[i]); shown++; }
        }
    }
    (void)m;
    fflush(stderr);
    return EXCEPTION_CONTINUE_SEARCH;
}

/* ---------------------------------------------------------------- loading one */
int snapshot_boot(void) {
    if (getenv("DQIX_SNAPSHOT_DEBUG")) AddVectoredExceptionHandler(1, crash_print);
    const char* path = getenv("DQIX_SNAPSHOT_LOAD");
    if (!path || !*path) return 0;
    init();
    if (!g_ok) { LOG_WARN("snapshot: can't load %s: snapshots aren't available in this run\n", path); return 0; }
    FILE* f = fopen(path, "rb");
    if (!f) { LOG_WARN("snapshot: %s not found\n", path); return 0; }
    Header h;
    if (fread(&h, 1, sizeof h, f) != sizeof h || memcmp(h.magic, SNAP_MAGIC, 8) || h.version != SNAP_VERSION
        || h.build != g_build || h.dqd_n != g_dqd_n || h.dqb_n != g_dqb_n || h.nregions > MAX_REGIONS) {
        LOG_WARN("snapshot: %s is from another version of the game (or damaged): starting normally\n", path);
        fclose(f); return 0;
    }
    /* read it all first: a broken file must not leave the game half loaded */
    uint8_t* d = malloc(g_dqd_n ? g_dqd_n : 1); uint8_t* b = malloc(g_dqb_n ? g_dqb_n : 1);
    RegionHdr* rh = calloc(h.nregions ? h.nregions : 1, sizeof *rh); uint8_t** rd = calloc(h.nregions ? h.nregions : 1, sizeof *rd);
    int ok = d && b && rh && rd && fread(d, 1, g_dqd_n, f) == g_dqd_n && fread(b, 1, g_dqb_n, f) == g_dqb_n;
    uint8_t* sb; size_t ss; threads_stacks(&sb, &ss);
    for (uint32_t i = 0; ok && i < h.nregions; i++) {
        ok = fread(&rh[i], 1, sizeof rh[i], f) == sizeof rh[i]
          && rh[i].addr >= (uint64_t)(uintptr_t)sb && rh[i].addr + rh[i].len <= (uint64_t)(uintptr_t)(sb + ss)
          && (rd[i] = malloc(rh[i].len ? rh[i].len : 1)) && fread(rd[i], 1, rh[i].len, f) == rh[i].len;
    }
    fclose(f);
    if (ok) {
        void backup_copy_before_snapshot(void);
        backup_copy_before_snapshot();                  /* (the save chip's contents come from the snapshot) */
        Keep saved[MAX_KEEP]; uint8_t* kb = NULL; size_t total = 0;
        for (int i = 0; i < g_nkeep; i++) total += g_keep[i].n;
        kb = malloc(total ? total : 1);
        ok = kb != NULL;
        if (ok) {
            size_t o = 0;
            for (int i = 0; i < g_nkeep; i++) { saved[i] = g_keep[i]; memcpy(kb + o, g_keep[i].p, g_keep[i].n); o += g_keep[i].n; }
            memcpy(g_dqd, d, g_dqd_n); memcpy(g_dqb, b, g_dqb_n);
            o = 0;
            for (int i = 0; i < g_nkeep; i++) { memcpy(saved[i].p, kb + o, saved[i].n); o += saved[i].n; }
            threads_commit_live_stacks();               /* (the restored thread table says which) */
            for (uint32_t i = 0; i < h.nregions; i++) {
                void* at = (void*)(uintptr_t)rh[i].addr;
                if (!VirtualAlloc(at, rh[i].len, MEM_COMMIT, PAGE_READWRITE)) rt_fatal("snapshot: no memory for a thread's stack\n");
                memcpy(at, rd[i], rh[i].len);
            }
            free(kb);
        }
    }
    for (uint32_t i = 0; i < h.nregions; i++) free(rd[i]);
    free(rd); free(rh); free(d); free(b);
    if (!ok) { LOG_WARN("snapshot: %s couldn't be read: starting normally\n", path); return 0; }
    threads_after_snapshot_load();
    SetEnvironmentVariableA("DQIX_SNAPSHOT_LOAD", NULL); _putenv_s("DQIX_SNAPSHOT_LOAD", "");   /* (a restart of the game doesn't load it again) */
    snprintf(g_last_path, sizeof g_last_path, "%s", path);
    g_last_frame = h.frame; g_last_time = (long)h.time; g_last_ok = 1;
    LOG_INFO("snapshot: loaded %s (frame %llu)\n", path, (unsigned long long)h.frame);
    return 1;
}

#else   /* elsewhere: not yet */
void snapshot_keep(void* p, size_t n) { (void)p; (void)n; }
int snapshot_available(void) { return 0; }
void snapshot_request(const char* path) { (void)path; }
int snapshot_last(char* path, size_t n, long* when, uint64_t* frame) { (void)path; (void)n; (void)when; (void)frame; return -1; }
void snapshot_point(void) {
#ifdef DQIX_MPFIX
    session_resume_point();
#endif
}
int snapshot_take(const char* path) { (void)path; return 0; }
int snapshot_frame_of(const char* path, uint64_t* frame) { (void)path; (void)frame; return 0; }
int snapshot_extract_save(const char* path, const char* out) { (void)path; (void)out; return 0; }
int snapshot_boot(void) { return 0; }
int snapshot_probe(const char* path, long* when, uint64_t* frame) { (void)path; (void)when; (void)frame; return 0; }
#endif
