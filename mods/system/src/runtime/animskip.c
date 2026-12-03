/* DQIX Enhanced mods: "Hold R to speed up battle animations".
 *
 * The game's animations (a skill's, a spell's, the monsters' moves) advance by GameState::GetAnimationDeltaTime (EU 02010228,
 * USA 02010218: it returns the time step in the GameState at +0x3c0). The function is wrapped (wrap.txt line, added by
 * mods/system/tools/apply_runtime_mod.py): while the cheat is on, a battle is going and R is held, the step is multiplied, so
 * the animations of the current action run through in a fraction of the time and the battle goes on to the next step. The factor is 3: with 6 a
 * battle stopped on a damage message for good (the step overflowed what the animation code can take); 2 and 4 ran fine. Nothing
 * else is sped up (the game's own logic, the music and the input are not touched), so this is not a fast forward.
 *
 * R is read as the game sees it (input_keyinput(), bit 8, 0 = held), which every PC of a session gets the same, so a session
 * stays in sync. DQIX_MODLOG=1 logs the first step it changed in each battle (tests).
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "cpu.h"

extern uint8_t g_mod_animskip;         /* mod_cheats.c: set each frame by the cheat while it is on */
extern uint64_t g_frame;
int mod_in_battle(void);               /* mod_cheats.c */
uint16_t input_keyinput(void);         /* input.c */
void wrap_animdelta_orig(Cpu* c);
void mod_status_refresh(Cpu* c);       /* challenges.c */

static unsigned skip_factor(void) {    /* the animations run this many times as fast while R is held (tests: DQIX_ANIMSKIP=n) */
    static unsigned f;
    if (!f) { const char* e = getenv("DQIX_ANIMSKIP"); f = e && atoi(e) > 0 ? (unsigned)atoi(e) : 3u; }
    return f;
}

void wrap_animdelta(Cpu* c) {
    wrap_animdelta_orig(c);
    mod_status_refresh(c);
    if (!g_mod_animskip || (input_keyinput() & 0x100u) || !mod_in_battle()) return;
    static uint64_t last;
    if (getenv("DQIX_MODLOG") && g_frame != last) { last = g_frame; fprintf(stderr, "mod: animskip step %u -> %u at frame %llu\n", (unsigned)c->r[0], (unsigned)(c->r[0] * skip_factor()), (unsigned long long)g_frame); }
    c->r[0] *= skip_factor();
}
