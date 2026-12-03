/* DQIX Enhanced mods: encounter tables for "Metal slimes only in the areas that have them" (and, for the tests, a
 * forced monster; the menu's "Battle any monster you want" is a live cheat, see forcebtl.c).
 *
 * The monsters that roam a place are in three loose tables of the cartridge (see the DQIX wiki, "Encounters"):
 *   /data/prm/encfld.bin      by map and zone: tag 0x68 opens a zone, tag 0x67 is a monster that roams it
 *                             (the monster's number in the low 12 bits of the first value, its weight above)
 *   /data/prm/encbtl.bin      the same zones: tag 0x66 the roamers again, tag 0x67 the monsters that may join a battle
 *   /data/prm/fld_mondata.bin one tag 0x65 record per monster; value 1 is its level, -99 on the metal family
 *
 * The game reads the first two tables once, while it starts (found out by logging the cartridge reads of a headless run:
 * one pass each, at about frame 19), so these are set when the game is started:
 *   DQIX_MOD_METAL=1   launch option of the Cheats window: in every zone that has a metal monster among its roamers, every
 *                      other roamer and companion becomes that metal monster (the table keeps its size and layout; only the
 *                      monster numbers change, the weights stay). Zones without a metal monster are untouched.
 *   DQIX_MOD_FORCE=n   tests only: every roamer and companion of every zone becomes monster number n.
 * The ROM in memory is never changed: card.c calls mod_card_overlay after it filled its buffer and the changed copy of the
 * two tables is laid over it. In a session every player must start with the same choice, or the PCs read different tables.
 *
 * DQIX_MODLOG=1 prints what was handed out.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "nds.h"


typedef struct { const char* name; uint32_t start, size; uint8_t* data; } MdFile;
static MdFile g_f[3] = { { "data/prm/encfld.bin" }, { "data/prm/encbtl.bin" }, { "data/prm/fld_mondata.bin" } };
static int g_ready;                                   /* 0 not built, 1 built, -1 can't */
static uint32_t g_key;                                /* what the built copies are for: 1 metal, 0x10000 + n force n */
static uint16_t g_metal[128];
static int g_nmetal;

static uint32_t rd32(const uint8_t* p) { uint32_t v; memcpy(&v, p, 4); return v; }

/* NitroFS: a file's place in the ROM, by path */
int mod_nds_lookup(const char* path, uint32_t* start, uint32_t* size) {
    if (!g_rom || g_rom_size < 0x50) return 0;
    uint32_t fnt = rd32(g_rom + 0x40), fat = rd32(g_rom + 0x48);
    uint16_t dir = 0xF000;
    const char* p = path;
    for (;;) {
        const char* slash = strchr(p, '/');
        size_t l = slash ? (size_t)(slash - p) : strlen(p);
        uint32_t base = fnt + (uint32_t)(dir & 0xFFF) * 8u;
        if (base + 8 > g_rom_size) return 0;
        uint32_t sub = rd32(g_rom + base); uint16_t fid; memcpy(&fid, g_rom + base + 4, 2);
        uint32_t q = fnt + sub; int found = 0;
        while (q < g_rom_size) {
            uint8_t b = g_rom[q++];
            if (!b) break;
            size_t nl = b & 0x7F;
            if (q + nl + 2 > g_rom_size) return 0;
            int match = nl == l && memcmp(g_rom + q, p, l) == 0;
            q += (uint32_t)nl;
            if (b & 0x80) {
                uint16_t sid; memcpy(&sid, g_rom + q, 2); q += 2;
                if (match && slash) { dir = sid; found = 1; break; }
            } else {
                if (match && !slash) {
                    uint32_t s = rd32(g_rom + fat + (uint32_t)fid * 8u), e = rd32(g_rom + fat + (uint32_t)fid * 8u + 4);
                    if (e <= s || e > g_rom_size) return 0;
                    *start = s; *size = e - s; return 1;
                }
                fid++;
            }
        }
        if (!found) return 0;
        p = slash + 1;
    }
}

/* the records of a tagged data table: header (records, string table offset, size, count), then u16 tag, u8 count,
 * two bits of type per value padded to a word, 4-byte values */
typedef void (*RecFn)(uint8_t* values, uint16_t tag, int cnt, void* ctx);
void mod_each_record(uint8_t* b, uint32_t size, RecFn fn, void* ctx) {
    if (size < 16) return;
    uint32_t stab = rd32(b + 4);
    if (stab > size) stab = size;
    uint32_t p = 16;
    while (p + 4 <= stab) {
        if (rd32(b + p) == 0xFFFFFFFFu) { p += 4; continue; }
        uint16_t tag = (uint16_t)(b[p] | b[p + 1] << 8);
        int cnt = b[p + 2];
        uint32_t tb = (uint32_t)(cnt * 2 + 7) / 8, hdr = ((3 + tb + 3) / 4) * 4;
        if (p + hdr + 4u * (uint32_t)cnt > stab) break;
        fn(b + p + hdr, tag, cnt, ctx);
        p += hdr + 4u * (uint32_t)cnt;
    }
}

static int is_metal(uint32_t mon) {
    for (int i = 0; i < g_nmetal; i++) if (g_metal[i] == mon) return 1;
    return 0;
}

static void metal_rec(uint8_t* v, uint16_t tag, int cnt, void* ctx) {
    (void)ctx;
    if (tag == 0x65 && cnt >= 3 && (int32_t)rd32(v + 4) == -99 && g_nmetal < 128) g_metal[g_nmetal++] = (uint16_t)(rd32(v) & 0xFFF);
}

/* A boss has no field model in fld_mondata (value 3, the model, is 0 on every boss): forced onto the field it is not drawn and nothing
 * roams ("nothing in the field", reported with Zoma and the Master of Nu'un). So the forced boss borrows the model of the first
 * ordinary monster (the slime, number 1): it roams as that model, the battle is the boss's. */
static uint32_t g_donor[2]; static int g_have_donor, g_mondata_changed;
static void donor_rec(uint8_t* v, uint16_t tag, int cnt, void* ctx) {
    (void)ctx;
    if (tag == 0x65 && cnt >= 5 && !g_have_donor && rd32(v) == 1 && rd32(v + 8) != 0) { g_donor[0] = rd32(v + 12); g_donor[1] = rd32(v + 16); g_have_donor = 1; }
}
static void boss_rec(uint8_t* v, uint16_t tag, int cnt, void* ctx) {
    if (tag == 0x65 && cnt >= 5 && rd32(v) == (uint32_t)(uintptr_t)ctx && rd32(v + 8) == 0 && rd32(v + 12) == 0 && g_have_donor) {
        memcpy(v + 12, &g_donor[0], 4); memcpy(v + 16, &g_donor[1], 4); g_mondata_changed++;
    }
}

#define ZMAX 256
typedef struct { int roam_tag, comp_tag, force; uint8_t* rec[ZMAX]; int roamer[ZMAX]; int n; int changed; } Zone;

static void zone_flush(Zone* z) {
    int m = z->force ? z->force : -1;
    for (int i = 0; i < z->n && m < 0; i++)
        if (z->roamer[i] && is_metal(rd32(z->rec[i]) & 0xFFF)) m = (int)(rd32(z->rec[i]) & 0xFFF);
    if (m >= 0)
        for (int i = 0; i < z->n; i++) {
            uint32_t w = rd32(z->rec[i]);
            if (z->force || !is_metal(w & 0xFFF)) { w = (w & ~0xFFFu) | (uint32_t)m; memcpy(z->rec[i], &w, 4); z->changed++; }
        }
    z->n = 0;
}

static void zone_rec(uint8_t* v, uint16_t tag, int cnt, void* ctx) {
    Zone* z = (Zone*)ctx;
    if (tag == 0x68 || tag == 0x69) { zone_flush(z); return; }
    if (cnt < 1 || z->n >= ZMAX) return;
    if (tag == z->roam_tag) { z->rec[z->n] = v; z->roamer[z->n++] = 1; }
    else if (tag == z->comp_tag) { z->rec[z->n] = v; z->roamer[z->n++] = 0; }
}

static void build(uint32_t key) {
    g_ready = -1; g_key = key;
    int force = (key & 0x10000u) ? (int)(key & 0xFFF) : 0;
    for (int i = 0; i < 3; i++) {
        if (!mod_nds_lookup(g_f[i].name, &g_f[i].start, &g_f[i].size)) return;
        free(g_f[i].data);
        g_f[i].data = (uint8_t*)malloc(g_f[i].size);
        if (!g_f[i].data) return;
        memcpy(g_f[i].data, g_rom + g_f[i].start, g_f[i].size);
    }
    g_nmetal = 0;
    mod_each_record(g_f[2].data, g_f[2].size, metal_rec, NULL);
    if (!g_nmetal) return;
    Zone z;
    g_have_donor = 0; g_mondata_changed = 0;
    if (force) { mod_each_record(g_f[2].data, g_f[2].size, donor_rec, NULL); mod_each_record(g_f[2].data, g_f[2].size, boss_rec, (void*)(uintptr_t)force); }
    memset(&z, 0, sizeof z); z.roam_tag = 0x67; z.comp_tag = -1; z.force = force;   /* encfld: tag 0x67 roams */
    mod_each_record(g_f[0].data, g_f[0].size, zone_rec, &z); zone_flush(&z);
    int c0 = z.changed;
    memset(&z, 0, sizeof z); z.roam_tag = 0x66; z.comp_tag = 0x67; z.force = force;   /* encbtl: 0x66 roamers, 0x67 companions */
    mod_each_record(g_f[1].data, g_f[1].size, zone_rec, &z); zone_flush(&z);
    g_ready = 1;
    if (getenv("DQIX_MODLOG")) fprintf(stderr, "mod_data: %d metal monsters; %d roamer numbers changed in encfld, %d in encbtl\n", g_nmetal, c0, z.changed);
}

/* card.c, after it filled its buffer with the bytes at ROM address addr */
void mod_card_overlay(uint32_t addr, uint32_t len, uint8_t* buf) {
    static int init;
    static uint32_t key;                                  /* 0 off, 1 metal only, 0x10000 + n: everything is monster n */
    if (!init) {
        init = 1;
        const char* f = getenv("DQIX_MOD_FORCE");
        int n = f ? atoi(f) : 0;
        key = n > 0 && n < 4096 ? 0x10000u | (uint32_t)n : getenv("DQIX_MOD_METAL") ? 1u : 0u;
    }
    if (!len || !key) return;
    if (!g_ready || g_key != key) build(key);
    if (g_ready < 0) return;
    for (int i = 0; i < (g_mondata_changed ? 3 : 2); i++) {
        const MdFile* f = &g_f[i];
        uint32_t lo = addr > f->start ? addr : f->start;
        uint32_t hi = addr + len < f->start + f->size ? addr + len : f->start + f->size;
        if (lo < hi) {
            memcpy(buf + (lo - addr), f->data + (lo - f->start), hi - lo);
            if (getenv("DQIX_MODLOG")) fprintf(stderr, "mod_data: %s bytes %u..%u handed out\n", f->name, lo - f->start, hi - f->start);
        }
    }
}


/* ---- shop prices ----
 * The game's item tables (data/prm/itemdt_{a,b,d,h,l,s,t,u,w}.gp2: weapons, armour, shields, accessories, tools ...) are a header of 3 words (word 0: the number of records in its
 * low 12 bits, word 1: 0, word 2: where the texts start), then records of 8 words; the word at +24 of a record is price << 15 | an index. While the cheat "Shop prices" is on,
 * mod_price_poll (called every few frames by mod_cheats.c) looks through main RAM for those headers (the words 0 and 2 of every table of the ROM are in mod_itemdt.h, made by
 * catalog.py) and scales the prices by g_mod_price (quarters: 4 = x1; 0 = off). Each table found is remembered with its original prices, so a change of the cheat
 * (mod_price_refresh) is carried out on the ones still in memory, and turning it off puts the original prices back. A table whose memory was used for something else since (its id
 * or index words differ) is forgotten, never written to. */
#if __has_include("mod_itemdt.h")
#include "mod_itemdt.h"
#else
#define ITEMDT_N 0
static const struct { uint32_t len, w0, w2; } ITEMDT[] = { { 0, 0, 0 } };
#endif
extern uint32_t g_mod_price;
typedef struct { uint32_t dst; int n; uint32_t hdr[2]; uint32_t* id; uint32_t* orig; } PriceBuf;
static PriceBuf g_pb[48]; static int g_npb;
static uint8_t* g_pram;                                   /* main RAM (02000000 ...) */
#define PRAM_SIZE 0x400000u
static uint32_t pr32(uint32_t a) { uint32_t v = 0; if (g_pram && a >= 0x02000000u && a - 0x02000000u + 4 <= PRAM_SIZE) memcpy(&v, g_pram + (a - 0x02000000u), 4); return v; }
static void pw32(uint32_t a, uint32_t v) { if (g_pram && a >= 0x02000000u && a - 0x02000000u + 4 <= PRAM_SIZE) memcpy(g_pram + (a - 0x02000000u), &v, 4); }

static uint32_t price_word(uint32_t orig) {
    uint32_t price = orig >> 15, idx = orig & 0x7FFFu;
    if (g_mod_price && price) {
        uint64_t p = (uint64_t)price * g_mod_price / 4;
        if (!p) p = 1;
        if (p > 0x1FFFF) p = 0x1FFFF;
        price = (uint32_t)p;
    }
    return price << 15 | idx;
}

static void price_apply(PriceBuf* b) {
    if (b->n <= 0) return;
    if (pr32(b->dst) != b->hdr[0] || (pr32(b->dst + 8) & 0x7FFFFFFFu) != b->hdr[1]) { if (getenv("DQIX_MODLOG")) fprintf(stderr, "mod_data: item table at %08X is gone\n", b->dst); b->n = -1; return; }
    for (int i = 0; i < b->n; i++) {                       /* still ours? (the game changes the other words of a record when it loads the table, never the index in the price word) */
        uint32_t at = b->dst + 12u + 32u * (uint32_t)i;
        if ((pr32(at + 24) & 0x7FFFu) != (b->orig[i] & 0x7FFFu)) { if (getenv("DQIX_MODLOG")) fprintf(stderr, "mod_data: item table at %08X, record %d changed: %08X, was %08X\n", b->dst, i, pr32(at + 24), b->orig[i]); b->n = -1; return; }
    }
    for (int i = 0; i < b->n; i++) {
        uint32_t at = b->dst + 12u + 32u * (uint32_t)i + 24u, want = price_word(b->orig[i]);
        if (pr32(at) != want) pw32(at, want);
    }
}

static void price_register(uint32_t dst, uint32_t w0, uint32_t maxlen) {
    int n = (int)(w0 & 0xFFF);
    if (!n || 12u + 32u * (uint32_t)n > maxlen) return;
    PriceBuf* b = NULL;
    for (int j = 0; j < g_npb && !b; j++) if (g_pb[j].dst == dst && g_pb[j].n > 0) return;       /* known (its prices are scaled again by price_apply anyway) */
    for (int j = 0; j < g_npb && !b; j++) if (g_pb[j].n <= 0) b = &g_pb[j];
    if (!b && g_npb < 48) b = &g_pb[g_npb++];
    if (!b) return;
    free(b->id); free(b->orig);
    b->dst = dst; b->n = 0;
    b->id = (uint32_t*)malloc(sizeof(uint32_t) * (size_t)n); b->orig = (uint32_t*)malloc(sizeof(uint32_t) * (size_t)n);
    if (!b->id || !b->orig) return;
    for (int i = 0; i < n; i++) { b->id[i] = pr32(dst + 12u + 32u * (uint32_t)i); b->orig[i] = pr32(dst + 12u + 32u * (uint32_t)i + 24u); }
    b->hdr[0] = pr32(dst); b->hdr[1] = pr32(dst + 8) & 0x7FFFFFFFu;     /* (the game sets bit 31 of word 2 once it has worked on the table) */
    b->n = n;
    price_apply(b);
    if (getenv("DQIX_MODLOG")) fprintf(stderr, "mod_data: item table at %08X, %d records, prices x%u/4\n", dst, n, g_mod_price);
}

/* mod_cheats.c, every few frames while the cheat is on */
void mod_price_poll(uint8_t* ram) {
    if (!ITEMDT_N || !ram) return;
    g_pram = ram;
    for (uint32_t off = 0; off + 12 <= PRAM_SIZE; off += 4) {
        uint32_t w0; memcpy(&w0, ram + off, 4);
        if (!(w0 & 0x80000000u) || !(w0 & 0xFFF)) continue;
        uint32_t w1, w2; memcpy(&w1, ram + off + 4, 4); if (w1) continue;
        memcpy(&w2, ram + off + 8, 4); w2 &= 0x7FFFFFFFu;
        for (int i = 0; i < ITEMDT_N; i++)
            if (ITEMDT[i].w0 == w0 && ITEMDT[i].w2 == w2) { price_register(0x02000000u + off, w0, ITEMDT[i].len); break; }
    }
    for (int j = 0; j < g_npb; j++) price_apply(&g_pb[j]);         /* (what the game has loaded again over a scaled table is found as new by the scan above) */
}

/* the cheat changed: the tables still in memory follow */
void mod_price_refresh(void) {
    if (!g_pram) return;
    for (int j = 0; j < g_npb; j++) price_apply(&g_pb[j]);
}
