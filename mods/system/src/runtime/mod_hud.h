/* DQIX Enhanced mods: the battle overlay (mod_hud.c): life bars under the enemies, their status icons and a button that opens the effects. It is drawn into
 * the game window's own layer (frontend_sdl.c asks for it once per frame), so it is on the picture, in fullscreen too. What it knows comes from this
 * console's RAM (mod_hud_scan, mod_cheats.c); what its buttons do is what the Cheats window's Battle buttons do (mod_hud_press, mod_cheatwin.c). */
#pragma once
#include <stdint.h>

typedef struct {
    int inbattle;
    struct { int alive, hp, hpmax, sp, x, z; uint32_t st, lvl; uint8_t b14, b15, b16; } e[6];     /* the enemies: HP, maximum, where they stand (the actor's world x / z), status bytes */
    struct { int here, hp, hpmax; char name[12]; } p[4];                                                     /* the party: is there, HP now, maximum (battle only) */
} ModHud;
void mod_hud_scan(ModHud* h);                                  /* mod_cheats.c */

/* mod_cheatwin.c: what a Battle button does (a one-time cheat runs, a switch toggles). 0 = not done (no such cheat, locked in a session...). */
int mod_hud_press(const char* id);
int mod_hud_is_on(const char* id);                             /* 1 on, 0 off, -1 no such cheat */
const char* mod_hud_enemy_name(int species);          /* "Metal slime" (monsters.tsv: the species whose field values, +8 / +0xA of its record, are these), or NULL */

/* frontend_sdl.c, once per frame. lay: ox, oy, sc, then top[0..3], topx[0..1], side, which (the picture's layout, GlPresent); mx, my: the mouse in window
 * pixels, down: left button. Returns the layer (RGBA, rows top-down, ww x wh) when it changed, else NULL; *shown says whether anything is on it. */
const uint8_t* mod_hud_draw(int ww, int wh, const float* lay, int mx, int my, int down, int* shown);
int mod_overlay_on(void);                                      /* mod_cheatwin.c: Cheats > Battle Overlay is ticked */
int mod_overlay_toggle(void);                                  /* flips it, returns the new state */
void mod_hud_invalidate(void);                                /* the overlay texture was used by something else: send the layer again */
