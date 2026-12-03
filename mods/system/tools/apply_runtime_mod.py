#!/usr/bin/env python3
"""Put the mods' part of the game itself in place.

  apply_runtime_mod.py [project folder]

1. Live cheats that also work while playing with friends: it copies
   mod_cheats.c and ar_engine.h into runtime/ (the build compiles every .c file
   there) and changes one place in runtime/input.c so each frame's input goes
   through them.
2. "Instant loading" (a launch option) only when you play alone: one place in
   runtime/card.c. In a session every PC has to take the same time for the
   cartridge, or the PCs stop agreeing within two seconds ("OUT OF SYNC at
   frame 120"). With this the game keeps the cartridge's real timing whenever
   a session runs, whatever the window says.

Each change sits between two marker lines. An update of the game brings fresh
files without them; running this again (Apply.bat does, every time)
puts them back. How a place is found when an update changed the game's code:

  - each patched file is made from an untouched copy of the game's own file
    (mods/system/bin/pristine/, taken whenever the file comes without markers,
    e.g. right after an update) plus the changes that are on, so one change
    can also be taken out again exactly;
  - a place is found by its exact lines, else by another known form of it
    (newer games build the menu bar from a table), else by the same code with
    other spaces, line breaks or comments (only if that fits exactly once);
  - a change that a build failed on (repatch.py reads the compiler's errors)
    is left out (mods/system/bin/sites-off.txt) until the game's file changes
    again, so an update can never leave a game that doesn't build.

If a place isn't found, that change is left out and said so: nothing is
half-changed. mods/system/bin/repatch.txt says how each place was found.

"sync_cheats = no" in mods/settings.txt takes all of it out again.

Exit code: 0 = nothing changed, 10 = the game has to be rebuilt, 1 = something
is wrong (the game wasn't changed).
"""
import os
import re
import sys

END = "    /* <<< mods */\n"

INPUT_BEGIN = "    /* >>> mods: live cheats (mods/tools/apply_runtime_mod.py; an update removes this, Play with mods.bat puts it back) */\n"
INPUT_ORIGINAL = """\
    if (session_running()) {                            /* lockstep: what was pressed `delay` frames ago, on every PC */
        uint32_t v = session_frame_input(g_frame, session_pack(g_keys_down, g_touch_down, g_touch_x, g_touch_y));
        session_unpack(v, &g_keys_down, &g_touch_down, &g_touch_x, &g_touch_y);
    }
"""
INPUT_PATCHED = INPUT_BEGIN + """\
    {   /* tests: DQIX_CONTROL=<folder> = remote control, the game waits for commands (mod_control.c, tools/drive.py) */
        void mod_control(uint16_t*, int*, int*, int*);
        mod_control(&g_keys_down, &g_touch_down, &g_touch_x, &g_touch_y);
    }
    {   /* cheats travel in this console's input stream, so every PC of a session carries them out alike */
        uint32_t mod_cheats_out(uint32_t), mod_cheats_in(uint32_t);
        uint32_t pressed = session_pack(g_keys_down, g_touch_down, g_touch_x, g_touch_y);
        uint32_t v = mod_cheats_out(pressed);
        if (session_running()) v = session_frame_input(g_frame, v);   /* lockstep: what was pressed `delay` frames ago, on every PC */
        v = mod_cheats_in(v);
        if (session_running() || v != pressed) session_unpack(v, &g_keys_down, &g_touch_down, &g_touch_x, &g_touch_y);
    }
""" + END

CARD_BEGIN = "    /* >>> mods: instant loading only alone (mods/tools/apply_runtime_mod.py; an update removes this, Play with mods.bat puts it back) */\n"
CARD_ORIGINAL = """\
    if (g_card_timing < 0) g_card_timing = getenv("DQIX_CARD_INSTANT") == NULL;
"""
CARD_PATCHED = CARD_BEGIN + """\
    {   /* in a session every PC must take the same time for the cartridge: the real one */
        int session_running(void);
        static int instant = -1;
        if (instant < 0) instant = getenv("DQIX_CARD_INSTANT") != NULL;
        g_card_timing = !instant || session_running();
    }
""" + END

DATA_BEGIN = "    /* >>> mods: encounter tables for metal slimes only (mods/tools/apply_runtime_mod.py; an update removes this, Play with mods.bat puts it back) */\n"
DATA_ORIGINAL = """\
        int dmas = 0;
"""
DATA_PATCHED = DATA_BEGIN + """\
        {   /* the cheat "Metal slimes only" hands the game changed encounter tables (mod_data.c) */
            void mod_card_overlay(uint32_t, uint32_t, uint8_t*);
            mod_card_overlay(addr, len, g_card_buf);
        }
        int dmas = 0;
""" + END

MENU_BEGIN = "    /* >>> mods: Cheats tab in the menu bar (mods/tools/apply_runtime_mod.py; an update removes this, Play with mods.bat puts it back) */\n"
MENU_ORIGINAL = """\
    HMENU help = sub(g_bar, L"&Help");
"""
MENU_PATCHED = MENU_BEGIN + """\
    HMENU cheats = sub(g_bar, L"&Cheats");
    item(cheats, 9360, L"&Cheats...");                      /* 9360-9363, 9367: handled in frontend_sdl.c, mod_menu.c, mod_cheatwin.c */
    { int mod_overlay_on(void); item(cheats, 9367, L"&Battle Overlay"); CheckMenuItem(cheats, 9367, MF_BYCOMMAND | (mod_overlay_on() ? MF_CHECKED : MF_UNCHECKED)); }   /* 9367: a tick, handled in mod_cheatwin.c */
    item(cheats, 9362, L"&Save editor...");
    item(cheats, 9363, L"&Treasure maps...");
    sep(cheats);
    item(cheats, 9361, L"&What is this?");
    item(cheats, 9368, L"Check for &update...");          /* 9368: handled in frontend_sdl.c, mod_cheatwin.c */
    { int mod_update_auto(void); item(cheats, 9369, L"Update &automatically after each start"); CheckMenuItem(cheats, 9369, MF_BYCOMMAND | (mod_update_auto() ? MF_CHECKED : MF_UNCHECKED)); }   /* 9369: mod_cheatwin.c */
""" + MENU_ORIGINAL + END

# Newer versions of the game (v34 on) build the menu bar from a table (runtime/menu_items.c): there is no "Help" line to put
# the tab in front of. There the tab goes in after the table is built, in front of Help.
MENU2_BEGIN = "    /* >>> mods: Cheats tab in the menu bar, table menus (mods/system/tools/apply_runtime_mod.py; an update removes this, Apply.bat puts it back) */\n"
MENU2_ORIGINAL = """\
    SetMenu(g_hwnd, g_bar);
    SDL_EventState(SDL_SYSWMEVENT, SDL_ENABLE);
"""
MENU2_PATCHED = MENU2_BEGIN + """\
    {
        HMENU cheats = CreatePopupMenu();
        item(cheats, 9360, L"&Cheats...");                  /* 9360-9363, 9367: handled in frontend_sdl.c, mod_menu.c, mod_cheatwin.c */
        { int mod_overlay_on(void); item(cheats, 9367, L"&Battle Overlay"); CheckMenuItem(cheats, 9367, MF_BYCOMMAND | (mod_overlay_on() ? MF_CHECKED : MF_UNCHECKED)); }   /* 9367: a tick, handled in mod_cheatwin.c */
        item(cheats, 9362, L"&Save editor...");
        item(cheats, 9363, L"&Treasure maps...");
        sep(cheats);
        item(cheats, 9361, L"&What is this?");
        item(cheats, 9368, L"Check for &update...");       /* 9368: handled in frontend_sdl.c, mod_cheatwin.c */
        { int mod_update_auto(void); item(cheats, 9369, L"Update &automatically after each start"); CheckMenuItem(cheats, 9369, MF_BYCOMMAND | (mod_update_auto() ? MF_CHECKED : MF_UNCHECKED)); }   /* 9369: mod_cheatwin.c */
        for (int k = GetMenuItemCount(g_bar) - 1; k >= 0; k--) {     /* the game's own Cheats tab (its table, menu_items.c) goes: two tabs of that name only confuse; this project's is the one that works */
            wchar_t o[32];
            if (GetMenuStringW(g_bar, (UINT)k, o, 32, MF_BYPOSITION) && !lstrcmpW(o, L"&Cheats")) DeleteMenu(g_bar, (UINT)k, MF_BYPOSITION);
        }
        int n = GetMenuItemCount(g_bar), at = n; wchar_t t[32];
        if (n > 0 && GetMenuStringW(g_bar, (UINT)(n - 1), t, 32, MF_BYPOSITION) && !lstrcmpW(t, L"&Help")) at = n - 1;
        InsertMenuW(g_bar, (UINT)at, MF_BYPOSITION | MF_POPUP | MF_STRING, (UINT_PTR)cheats, L"&Cheats");
    }
""" + MENU2_ORIGINAL + END

ACT_BEGIN = "    /* >>> mods: what the Cheats tab does (mods/tools/apply_runtime_mod.py; an update removes this, Play with mods.bat puts it back) */\n"
ACT_ORIGINAL = """\
    case MI_UPDATE: update_menu(); break;
"""
ACT_PATCHED = ACT_BEGIN + r"""
    case 9368: { void mod_update_check(void); mod_update_check(); break; }
    case 9369: { int mod_update_auto_toggle(void); int on = mod_update_auto_toggle(); menu_check(9369, on); notice(on ? "The cheats update themselves after each start" : "No automatic update of the cheats"); break; }
    case 9360: case 9361: case 9362: case 9363: case 9367: {
        void mod_cheatwin_show(void);
        if (id == 9367) { int mod_overlay_toggle(void); int on = mod_overlay_toggle(); menu_check(9367, on); notice(on ? "Battle overlay on" : "Battle overlay off"); break; }
        int mod_editor_launch(const char* tab), mod_open_url(const char* url);
        if (id == 9361) {
            info_box(SDL_MESSAGEBOX_INFORMATION, "Cheats",
#ifndef _WIN32
                "Cheats... opens the cheat list: every cheat is a switch (a controller, the keyboard or the mouse), and it works as soon as you are back "
                "in the game (no restart, no rebuild). Pick one of several (experience x2, x4...) where the list says so.\n\n"
                "Save editor opens your save in the editor website; Export there puts the edited save into the game, which starts again with it. Treasure maps opens the map search website.\n\n"
                "Your save is not touched by the cheats (copies go to mods/system/save-backups). After an update of the game run mods/Apply.sh: it puts this menu back.", g_win);
#else
                "Cheats... opens the cheat list in a window of its own: every cheat is a switch, and it works at once while you play "
                "(no restart, no rebuild). Pick one of several (experience x2, x4...) where the list says so.\n\n"
                "Save editor opens your save in the editor website; Export there puts the edited save into the game, which starts again with it. Treasure maps opens the map search website.\n\n"
                "Your save is not touched by the cheats (copies go to mods\system\save-backups). Updating the game from the Help menu keeps this tab.", g_win);
#endif
            break;
        }
        if (id == 9362) { if (!mod_editor_launch("party")) info_box(SDL_MESSAGEBOX_ERROR, "Save editor", "The editor couldn't be started: the editor helper is missing. Run Install.bat (Linux: Install.sh) again.", g_win); break; }
        if (id == 9363) { if (!mod_open_url("https://dqix.github.io/Grotto-Searcher/")) info_box(SDL_MESSAGEBOX_ERROR, "Treasure maps", "The browser couldn't be opened. The page is https://dqix.github.io/Grotto-Searcher/", g_win); break; }
        mod_cheatwin_show();
        break;
    }
    case 9364: {   /* the save editor pressed Export while the game runs (dqix-editor.exe, mod_menu.c): take the save, start again with it */
        static uint8_t ed[0x10000], base[0x10000];
        uint32_t en = 0, bn = 0, cn = 0;
        int mod_editor_take(uint8_t*, uint32_t*, uint8_t*, uint32_t*);
        void mod_editor_result(const char*);
        if (!mod_editor_take(ed, &en, base, &bn)) break;
        if (session_requested()) {
            mod_editor_result("session");
            info_box(SDL_MESSAGEBOX_INFORMATION, "Save editor", "Leave the session first (Wireless menu), then press Export in the editor again.", g_win);
            break;
        }
        if (backup_check_image(ed, en) == 0) { mod_editor_result("bad"); break; }
        const uint8_t* cur = backup_image(&cn);
        if (bn != cn || memcmp(base, cur, cn)) {   /* the game saved after the editor read the save */
            if (!ask_yes("Save editor", "You saved in the game after the editor opened your save.\n\nUse the editor's save anyway? "
                         "What you saved since then is lost (your current save is kept as a copy in the save-backups folder, next to the game).", "Use the editor's save")) {
                mod_editor_result("cancel");
                break;
            }
        }
        char kept[300];
        save_backup_copy(kept, sizeof kept);
        if (!kept[0]) { mod_editor_result("nobackup"); break; }
        mod_editor_result("ok");
        backup_replace(ed, en);
        restart_with(NULL);
        break;
    }
""" + ACT_ORIGINAL + END
ACT_PATCHED = ACT_PATCHED.replace(ACT_BEGIN + "\n", ACT_BEGIN, 1)

UPD_BEGIN = "    /* >>> mods: put the mods back after an update (mods/tools/apply_runtime_mod.py; an update removes this, Play with mods.bat puts it back) */\n"
UPD_ORIGINAL = r"""    "echo == Building the game again from your ROM (this can take a while)\r\n"
"""
UPD_PATCHED = UPD_BEGIN + UPD_ORIGINAL + r"""    "if exist \"mods\\Apply.bat\" call \"mods\\Apply.bat\" apply\r\n"
""" + END

FAST_BEGIN = "    /* >>> mods: DQIX_FAST for runs without a window (mods/tools/apply_runtime_mod.py; an update removes this, Play with mods.bat puts it back) */\n"
FAST_ORIGINAL = """    } else g_fe_keys = pad_bits();
"""
FAST_PATCHED = FAST_BEGIN + """    } else {   /* tests: DQIX_FAST=1 also lifts the 60 fps pacing of a run without a window (the window's own runs already do) */
        static int ff = -1; if (ff < 0) ff = getenv("DQIX_FAST") != NULL;
        g_fe_keys = pad_bits(); g_fast = ff;
    }
""" + END

# (file in runtime/, the lines as the game has them, with the mods, first marker line, what it is)
# The marker lines (*_BEGIN, WRAP_BEGIN) are found by their exact text in games that already have them: never reword
# them (they still name "Play with mods.bat", the patcher's old name), or those games keep an orphaned block.
# Linux (and the Steam Deck): there is no menu bar, the Cheats entry is in the in-game menu and the cheat menu is made of that
# menu's own lists (mod_cheatmenu.c, mod_ui_sdl.h). These places are put in on Linux only (LINUX_KEYS).
UI_BEGIN = "    /* >>> mods: the cheat menu in the window (mods/tools/apply_runtime_mod.py; an update removes this, Apply.sh puts it back) */\n"
UI_ORIGINAL = """\
void frontend_frame(void) {
"""      # (only the line with the name: v36.4 put a line of its own between it and "if (g_hidden)", and later versions may again)
UI_PATCHED = UI_BEGIN + """\
#ifndef _WIN32
#include "mod_ui_sdl.h"
#endif
""" + UI_ORIGINAL + END

TICK_BEGIN = "    /* >>> mods: the cheat menu, once per frame (mods/tools/apply_runtime_mod.py; an update removes this, Apply.sh puts it back) */\n"
TICK_ORIGINAL = """\
        if (ingame_menu_is_open()) {                          /* the game waits while it is open (playing with friends: it goes on) */
"""
TICK_PATCHED = TICK_BEGIN + """\
#ifndef _WIN32
        mod_ui_frame();
#endif
""" + TICK_ORIGINAL + END

LOOP_BEGIN = "    /* >>> mods: the cheat menu, while the in-game menu holds the game (mods/tools/apply_runtime_mod.py; an update removes this, Apply.sh puts it back) */\n"
LOOP_ORIGINAL = """\
                if (alone && ingame_menu_is_open()) { present(); SDL_Delay(15); }
"""
LOOP_PATCHED = LOOP_BEGIN + """\
#ifndef _WIN32
                mod_ui_frame();
#endif
""" + LOOP_ORIGINAL + END

ITEMS_BEGIN = "    /* >>> mods: Cheats in the in-game menu (mods/tools/apply_runtime_mod.py; an update removes this, Apply.sh puts it back) */\n"
ITEMS_ORIGINAL = """\
    SUB("&Help"),
"""
ITEMS_PATCHED = ITEMS_BEGIN + """\
#ifndef _WIN32
    SUB("&Cheats"),                          /* 9360-9363, 9367, 9368: handled in frontend_sdl.c, mod_cheatmenu.c, mod_hud.c */
        IT(9360, "&Cheats...", NULL),
        IT(9362, "&Save editor...", NULL),
        IT(9363, "&Treasure maps...", NULL),
        IT(9367, "&Battle Overlay", NULL),
        SEP,
        IT(9361, "&What is this?", NULL),
        IT(9368, "Check for &update...", NULL),
        IT(9369, "Update &automatically after each start", NULL),
    END,
#endif
""" + ITEMS_ORIGINAL + END

HUD_BEGIN = "    /* >>> mods: the battle overlay (mods/tools/apply_runtime_mod.py; an update removes this, Apply.bat puts it back) */\n"
HUD_ORIGINAL = """\
    if (ingame_menu_is_open()) {                                  /* the in-game menu over the picture */
        const uint8_t* m = ingame_menu_draw(w, h, 0);
        if (m) gl_set_overlay(m, w, h);
        v.overlay = 1;
    }
"""
HUD_PATCHED = HUD_BEGIN + """\
    if (ingame_menu_is_open()) {                                  /* the in-game menu over the picture */
        const uint8_t* m = ingame_menu_draw(w, h, 0);
        if (m) gl_set_overlay(m, w, h);
        v.overlay = 1;
        { void mod_hud_invalidate(void); mod_hud_invalidate(); }    /* (the layer is the menu's now: the overlay sends its own again afterwards) */
    }
    else if (!getenv("DQIX_NO_HUD")) {                            /* the battle overlay: life bars, status icons, the Effects button (mod_hud.c) */
        const uint8_t* mod_hud_draw(int ww, int wh, const float* lay, int mx, int my, int down, int* shown);
        int hmx = -1, hmy = -1, hww = 0, hwh = 0, hdown = 0, hside = 0, hshown = 0;
        uint32_t hb = SDL_GetMouseState(&hmx, &hmy); SDL_GetWindowSize(g_win, &hww, &hwh);
        if (SDL_GetMouseFocus() == g_win && hww > 0 && hwh > 0) { hmx = hmx * w / hww; hmy = hmy * h / hwh; hdown = (hb & SDL_BUTTON_LMASK) != 0; } else hmx = hmy = -1;
        int hwhich = g_gl ? gl_wide_shown(&hside) : -1;
        if (hwhich < 0) { uint16_t hpw; memcpy(&hpw, &g_io[0x304], 2); hwhich = (hpw >> 15) ? 0 : 1; hside = 0; }   /* (not composed wide: the screen with the 3D, as canvas_layout_for tells it) */
        float hlay[10] = { v.ox, v.oy, v.sc, v.top[0], v.top[1], v.top[2], v.top[3], v.topx[0], v.topx[1], hwhich == 0 ? (float)hside : -1.0f };
        const uint8_t* hm = mod_hud_draw(w, h, hlay, hmx, hmy, hdown, &hshown);
        if (hm) gl_set_overlay(hm, w, h);
        if (hshown) v.overlay = 1;
    }
""" + END

CAM_BEGIN = "    /* >>> mods: the 3D scene's camera, for the battle overlay (mods/tools/apply_runtime_mod.py; an update removes this, Apply.bat puts it back) */\n"
CAM_ORIGINAL = """\
static void exec(uint8_t cmd, const u32* p) {
"""
CAM_PATCHED = CAM_BEGIN + """\
typedef struct { s32 pos[16], proj[16]; int n; } ModCam;
static ModCam mc_cand[4], mc_pub; static int mc_ncand, mc_pub_ok; static uint64_t mc_frame, mc_pub_frame;
static void mod_cam_note(void) {                      /* a batch of vertices begins: which position / projection matrices it is drawn with (the most used pair is the scene's camera) */
    if (g_frame != mc_frame) {
        int best = -1; for (int i = 0; i < mc_ncand; i++) if (best < 0 || mc_cand[i].n > mc_cand[best].n) best = i;
        if (best >= 0) { mc_pub = mc_cand[best]; mc_pub_ok = 1; mc_pub_frame = mc_frame; }
        mc_ncand = 0; mc_frame = g_frame;
    }
    for (int i = 0; i < mc_ncand; i++) if (!memcmp(mc_cand[i].pos, m_pos, 64) && !memcmp(mc_cand[i].proj, m_proj, 64)) { mc_cand[i].n++; return; }
    if (mc_ncand < 4) { memcpy(mc_cand[mc_ncand].pos, m_pos, 64); memcpy(mc_cand[mc_ncand].proj, m_proj, 64); mc_cand[mc_ncand].n = 1; mc_ncand++; }
}
int gpu3d_camera(int32_t* pos, int32_t* proj) {       /* the last scene's matrices (0: none seen in the last frames) */
    if (!mc_pub_ok || g_frame > mc_pub_frame + 3) return 0;
    memcpy(pos, mc_pub.pos, 64); memcpy(proj, mc_pub.proj, 64); return 1;
}
""" + CAM_ORIGINAL + END

CAM2_BEGIN = "        /* >>> mods: camera note (mods/tools/apply_runtime_mod.py; an update removes this, Apply.bat puts it back) */\n"
CAM2_ORIGINAL = """\
        cur_poly_attr = poly_attr;
        break;
"""
CAM2_PATCHED = CAM2_BEGIN + """\
        mod_cam_note();
""" + CAM2_ORIGINAL + END

SITES = [
    ("input.c", INPUT_ORIGINAL, INPUT_PATCHED, INPUT_BEGIN, "Cheats with friends"),
    ("card.c", CARD_ORIGINAL, CARD_PATCHED, CARD_BEGIN, "Instant loading only alone"),
    ("card.c", DATA_ORIGINAL, DATA_PATCHED, DATA_BEGIN, "Metal slimes only"),
    ("menu_win32.c", MENU_ORIGINAL, MENU_PATCHED, MENU_BEGIN, "Cheats tab in the menu bar"),
    ("frontend_sdl.c", ACT_ORIGINAL, ACT_PATCHED, ACT_BEGIN, "Cheats tab: what it does"),
    ("update.c", UPD_ORIGINAL, UPD_PATCHED, UPD_BEGIN, "Cheats stay after an update of the game"),
    ("frontend_sdl.c", FAST_ORIGINAL, FAST_PATCHED, FAST_BEGIN, "Fast test runs without a window"),
    ("frontend_sdl.c", UI_ORIGINAL, UI_PATCHED, UI_BEGIN, "Cheat menu: in the window"),
    ("frontend_sdl.c", TICK_ORIGINAL, TICK_PATCHED, TICK_BEGIN, "Cheat menu: every frame"),
    ("frontend_sdl.c", LOOP_ORIGINAL, LOOP_PATCHED, LOOP_BEGIN, "Cheat menu: while the menu is open"),
    ("frontend_sdl.c", HUD_ORIGINAL, HUD_PATCHED, HUD_BEGIN, "Battle overlay"),
    ("gpu3d.c", CAM_ORIGINAL, CAM_PATCHED, CAM_BEGIN, "Battle overlay: the camera"),
    ("gpu3d.c", CAM2_ORIGINAL, CAM2_PATCHED, CAM2_BEGIN, "Battle overlay: the camera, noted"),
    ("menu_items.c", ITEMS_ORIGINAL, ITEMS_PATCHED, ITEMS_BEGIN, "Cheats in the in-game menu"),
]
LINUX_KEYS = {"ui", "uitick", "uiloop", "items"}              # the Linux cheat menu's places
NEEDS_INPUT = {"data", "act", "menu", "hud", "cam", "cam2"} | LINUX_KEYS                               # they call the mods' own files, which come with "input" (the menu entry opens the window: without them it would do nothing)
SITE_KEYS = ["input", "card", "data", "menu", "act", "update", "fast", "ui", "uitick", "uiloop", "hud", "cam", "cam2", "items"]   # SITES in order; "wrap" is the lines in wrap.txt (live code mods)
VARIANTS = {"menu": [(MENU2_ORIGINAL, MENU2_PATCHED, MENU2_BEGIN)]}    # other forms of a place: tried after the first one
FILES = ["mod_cheats.c", "ar_engine.h", "mod_data.c", "livepatch.c", "mod_cheatwin.c", "mod_control.c",
         "mod_cheatcore.h", "mod_cheatmenu.c", "mod_ui.h", "mod_ui_sdl.h", "mod_hud.h"]                                 # belong to the first site
HUD_FILES = ["mod_hud.c"]                          # belong to the "Battle overlay" site: if only that fails to build, only the overlay is left out
MENU_FILES = ["mod_menu.c"]                                  # belong to the "what it does" site (frontend_sdl.c)
GONE = ["nuzlocke.c"]                                       # files of earlier versions of the mods: taken out of runtime/ again


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


# places of earlier versions of the mods, taken out of the game's files again: (file, the marker line's words, the game's own lines)
RETIRED = [
    ("session.c", "reconnect keeps the relay code", "        relay_new_code(code, sizeof code);\n"),
    ("session.c", "reconnect joins again until the host is back",
     '        if (!relay_join_start(code, &lp, why, sizeof why)) { news("%s", why); g_state = 5; }\n'),
    ("session.c", "reconnect joins again until the host is back, direct", "        if (!start_join(a, port)) { g_state = 5; }\n"),
]


def retire(root):
    """-> changed"""
    changed = False
    for name, words, original in RETIRED:
        path = os.path.join(root, "runtime", name)
        if not os.path.isfile(path):
            continue
        text = read(path)
        nl = "\r\n" if "\r\n" in text else "\n"
        block = r"[ \t]*/\* >>> mods: " + re.escape(words) + r" \(mods/.*?/\* <<< mods \*/\r?\n"
        new = re.sub(block, lambda m: original.replace("\n", nl), text, flags=re.S)
        if new != text:
            write(path, new)
            changed = True
    return changed


def is_linux():
    """the platform the game is built for: this one (DQIX_MODS_PLATFORM: tests)"""
    return os.environ.get("DQIX_MODS_PLATFORM", sys.platform).startswith("linux")


def wanted(root):
    try:
        for line in open(os.path.join(root, "mods", "settings.txt"), encoding="utf-8-sig"):
            m = re.match(r"\s*sync_cheats\s*=\s*(\w+)", line)
            if m:
                return m.group(1).lower() not in ("no", "n", "off", "false", "0")
    except OSError:
        pass
    return True


WRAP_BEGIN = "# >>> mods: lower-level characters get more experience (mods/tools/apply_runtime_mod.py; an update removes this, Play with mods.bat puts it back)"
WRAP_END = "# <<< mods"
WRAP_LINES = """main 0202053c lowlvl
ov023 021f4098 lowexp
ov017 02196430 enccheck
main 0208a91c noflee
main 02010218 animdelta
ov017 021970a0 firststrike
ov000 0215d414 forcebtl
main 0201b5d8 legacystats
ov000 02159dbc legacylevel
main 0209c480 forcebgm
ov024 021e6a90 toughdmg
ov024 021eb5d0 actrecalc
ov000 02163524 btlmgr
"""
WRAP_FILES = ["lowexp.c", "vanish.c", "noflee.c", "animskip.c", "firststrike.c", "forcebtl.c", "challenges.c"]   # forcebtl.c: a forced boss is the battle a roamer starts


def wrap_site(root, on, extra=""):
    """lowexp.c and its two lines in wrap.txt (USA addresses; region.py moves them). -> changed"""
    changed = False
    path = os.path.join(root, "wrap.txt")
    if not os.path.isfile(path):
        return False
    text = read(path)
    cr, lf = chr(13), chr(10)
    nl = cr + lf if cr + lf in text else lf
    pat = r"\r?\n?" + re.escape(WRAP_BEGIN) + r".*?" + re.escape(WRAP_END) + r"\r?\n?"
    stripped = re.sub(pat, lambda m: nl, text, flags=re.S)
    stripped = stripped.rstrip(cr + lf) + nl
    new = stripped + (nl + WRAP_BEGIN + nl + (WRAP_LINES + extra).replace(lf, nl) + WRAP_END + nl if on else "")
    if new != text:
        write(path, new)
        changed = True
    for f in WRAP_FILES:
        dst = os.path.join(root, "runtime", f)
        if on:
            src = read(os.path.join(root, "mods", "system", "src", "runtime", f))
            if not os.path.isfile(dst) or read(dst) != src:
                write(dst, src)
                changed = True
        elif os.path.isfile(dst):
            os.remove(dst)
            changed = True
    for hname, empty in (("mod_legacy99.h", "#define LEG99_N 0\nstatic const struct { uint16_t mon, song; uint32_t w[4]; } LEG99[] = { { 0, 0, { 0, 0, 0, 0 } } };\n"),   # the legacy bosses at Lv 99 for forcebtl.c's random bosses
                         ("mod_itemdt.h", "#define ITEMDT_N 0\nstatic const struct { uint32_t len, w0, w2; } ITEMDT[] = { { 0, 0, 0 } };\n"),
                         ("mod_levels.h", "#define LV_N 0\n")):             # the item tables, for the shop prices (mod_data.c)
        dst = os.path.join(root, "runtime", hname)               # made by catalog.py from the ROM, empty without
        src = os.path.join(root, "mods", "system", "bin", hname)
        if on:
            want = read(src) if os.path.isfile(src) else empty
            if not os.path.isfile(dst) or read(dst).replace("\r\n", "\n") != want.replace("\r\n", "\n"):
                write(dst, want)
                changed = True
        elif os.path.isfile(dst):
            os.remove(dst)
            changed = True
    return changed


# The game's recompiler (recomp/build.py) keeps one wrap.txt line per function: the last one wins and the others' wrap_<name>_orig
# is never made (v36.1 hooks three functions the mods hook too: "undefined reference to wrap_damage_orig"). These places make it
# chain them: the first line is the outermost hook (the game's own lines come first), the last one calls the game's code.
CHAIN_BEGIN = "# >>> mods: several hooks on one function (mods/tools/apply_runtime_mod.py; an update removes this, Apply.bat puts it back)\n"
CHAIN_END = "# <<< mods\n"
CHAIN_SITES = [(      # (original lines, the same changed)
    """                wrap[(line[0], int(line[1], 16))] = line[2] if len(line) == 3 else None
""",
    """                wrap.setdefault((line[0], int(line[1], 16)), []).append(line[2] if len(line) == 3 else None)
"""), (
    """                name = wrap[(fn.module.name, fn.addr)]
                if name:      # named: the runtime's wrap_<name>, whatever the address is in this ROM (the European one moves)
                    body += (f"\\n/* {fn.name}: watched by the runtime's wrap_{name} */\\n"
                             f"void wrap_{name}(Cpu* c);\\n"
                             f"void {fn.cname}(Cpu* c) {{ wrap_{name}(c); }}\\n"
                             f"void wrap_{name}_orig(Cpu* c) {{ {fn.cname}_orig(c); }}")
""",
    """                names = [n for n in wrap[(fn.module.name, fn.addr)] if n]
                if names:     # named: the runtime's wrap_<name>; several: each one's _orig is the next, the last one's the game's code
                    body += f"\\n/* {fn.name}: watched by the runtime's {', '.join('wrap_' + n for n in names)} */"
                    body += "".join(f"\\nvoid wrap_{n}(Cpu* c);" for n in names)
                    body += f"\\nvoid {fn.cname}(Cpu* c) {{ wrap_{names[0]}(c); }}"
                    for n, inner in zip(names, ["wrap_" + n for n in names[1:]] + [fn.cname + "_orig"]):
                        body += f"\\nvoid wrap_{n}_orig(Cpu* c) {{ {inner}(c); }}"
""")]


def chain_site(root, on):
    """recomp/build.py chains several hooks on one function (on) or is the game's own (off). -> (changed, it chains now)"""
    path = os.path.join(root, "recomp", "build.py")
    if not os.path.isfile(path):
        return False, False
    text = read(path)
    nl = "\r\n" if "\r\n" in text else "\n"
    originals = iter(o for o, _ in CHAIN_SITES)       # back to the game's own first (a newer form replaces an older one)
    new = re.sub(r"[ \t]*# >>> mods:.*?# <<< mods\r?\n", lambda m: next(originals).replace("\n", nl), text, flags=re.S)
    for original, patched in CHAIN_SITES if on else []:
        indent = original[:len(original) - len(original.lstrip(" "))]
        o = original.replace("\n", nl)
        if o not in new:
            return False, False                       # written differently: nothing is touched
        new = new.replace(o, (indent + CHAIN_BEGIN + patched + indent + CHAIN_END).replace("\n", nl), 1)
    if new != text:
        write(path, new)
    return new != text, on


def wrapped_twice(root, lines):
    """do the mods' wrap lines hook a function the game's own wrap.txt hooks already?"""
    path = os.path.join(root, "wrap.txt")
    if not os.path.isfile(path):
        return False
    own = re.sub(re.escape(WRAP_BEGIN) + r".*?" + re.escape(WRAP_END), "", read(path), flags=re.S)
    keys = lambda text: {(w[0], int(w[1], 16)) for w in (l.split("#")[0].split() for l in text.splitlines()) if len(w) in (2, 3)}
    return bool(keys(own) & keys(lines))


def livepatch_plan(root):
    """The functions the build wraps so that code mods can be switched while the game runs, and the instruction sites in them.
    -> (functions [(module, start, usa_start)], sites [(module, address, function number, allowed words)]) or None if the game isn't built yet.
    A function another mod already wraps, a Thumb function and anything that is not in a known function is left out: the code
    mods that touch those stay "built in" (rebuild)."""
    if not os.path.isfile(os.path.join(root, "build", "recomp", "dispatch_table.c")):
        return None
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import catalog
    rom = catalog.Rom(root)
    _, entries, _ = catalog.build(root)
    fixed = set()
    for line in WRAP_LINES.splitlines():
        w = line.split()
        if len(w) >= 2:
            fixed.add((w[0], int(w[1], 16)))
    found, words = {}, {}
    for e in entries:
        if e["id"].startswith("launch:") or not (e["kind"] == "code" or e.get("lp")):
            continue
        for n, a, w in e["patch"]:
            m = rom.by_name.get(n)
            if m is None or a & 3:
                continue
            f = rom.func_at(m, a)
            if f is None or f[2]:
                continue
            usa = rom.from_rom(f[0]) if n == "main" else f[0]
            if (n, usa) not in fixed:
                found[(n, a)] = (f[0], usa)
                words.setdefault((n, a), set()).add(w)
    sites = sorted(found)
    fns = sorted({(n, found[(n, a)][0], found[(n, a)][1]) for n, a in sites})
    num = {(n, st): i for i, (n, st, usa) in enumerate(fns)}
    return fns, [(n, a, num[(n, found[(n, a)][0])], sorted(words[(n, a)])) for n, a in sites]


def livepatch_files(root, on, need_tab=False):
    """runtime/mod_livepatch_tab.c, mods/system/bin/livepatch.txt and the extra wrap.txt lines. -> (changed, wrap lines, functions, sites)
    need_tab: livepatch.c (one of the "input" files) is in the game: it needs the table even with no live sites (off: empty)"""
    plan = livepatch_plan(root) if on else None
    fns, sites = plan if plan else ([], [])
    tab = ["/* written by mods/system/tools/apply_runtime_mod.py: the functions that live code mods can patch (see livepatch.c) */",
           "#include <stdint.h>", '#include "cpu.h"',
           "void lp_call(unsigned, Cpu*, void (*)(Cpu*));"]
    tab.append("const unsigned g_lp_nfn = %d, g_lp_nsite = %d;" % (len(fns), len(sites)))
    first, count = {}, {}
    for k, (n, a, fi, ws) in enumerate(sites):
        first.setdefault(fi, k)
        count[fi] = count.get(fi, 0) + 1

    def arr(t, name, vals):
        return "const %s %s[%d] = { %s };" % (t, name, max(1, len(vals)), ", ".join(vals) if vals else "0")
    tab.append(arr("uint32_t", "g_lp_entry", ["0x%08xu" % st for n, st, usa in fns]))
    tab.append(arr("uint16_t", "g_lp_first", [str(first.get(i, 0)) for i in range(len(fns))]))
    tab.append(arr("uint16_t", "g_lp_count", [str(count.get(i, 0)) for i in range(len(fns))]))
    tab.append(arr("uint16_t", "g_lp_site_fn", [str(fi) for n, a, fi, ws in sites]))
    tab.append(arr("uint32_t", "g_lp_site_addr", ["0x%08xu" % a for n, a, fi, ws in sites]))
    # the only instruction words a site may be patched with: the ones the catalog's code mods use (a peer in a session
    # can't make the interpreter run anything else)
    allw, wfirst = [], []
    for n, a, fi, ws in sites:
        wfirst.append(len(allw)); allw += ["0x%08xu" % x for x in ws]
    tab.append(arr("uint32_t", "g_lp_words", allw))
    tab.append(arr("uint16_t", "g_lp_wfirst", [str(x) for x in wfirst]))
    tab.append(arr("uint8_t", "g_lp_wcount", [str(len(ws)) for n, a, fi, ws in sites]))
    for i in range(len(fns)):
        tab.append("void wrap_lp%d_orig(Cpu* c); void wrap_lp%d(Cpu* c) { lp_call(%d, c, wrap_lp%d_orig); }" % (i, i, i, i))
    text = "\n".join(tab) + "\n"
    changed = False
    dst = os.path.join(root, "runtime", "mod_livepatch_tab.c")
    if on or need_tab:
        if not os.path.isfile(dst) or read(dst).replace("\r\n", "\n") != text:
            write(dst, text)
            changed = True
    elif os.path.isfile(dst):
        os.remove(dst)
        changed = True
    lp = ["# The instruction sites the built game can patch while it runs (apply_runtime_mod.py): number, module, address, function"]
    lp += ["%d %s %08x %08x" % (k, n, a, fns[fi][1]) for k, (n, a, fi, ws) in enumerate(sites)]
    out = os.path.join(root, "mods", "system", "bin", "livepatch.txt")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    old = read(out) if os.path.isfile(out) else ""
    if old.replace("\r\n", "\n") != "\n".join(lp) + "\n":
        write(out, "\n".join(lp) + "\n")
    wrap = "".join("%s %08x lp%d\n" % (n, usa, i) for i, (n, st, usa) in enumerate(fns))
    return changed, wrap, len(fns), len(sites)


MARK_RE = re.compile(r"[ \t]*/\* >>> mods:.*?/\* <<< mods \*/\r?\n", re.S)


def fingerprint(text):
    import hashlib
    text = re.sub(r"\r?\n?" + re.escape(WRAP_BEGIN) + r".*?" + re.escape(WRAP_END) + r"\r?\n?", "\n", MARK_RE.sub("", text), flags=re.S)
    return hashlib.sha1(text.replace("\r\n", "\n").strip().encode("utf-8")).hexdigest()[:16]


def mods_print(root):
    """the mods' own part (their files and this patcher): a newer version of the mods tries a left-out place again too"""
    import hashlib
    h = hashlib.sha1()
    src = os.path.join(root, "mods", "system", "src", "runtime")
    for f in sorted(os.listdir(src)) if os.path.isdir(src) else []:
        h.update(f.encode() + open(os.path.join(src, f), "rb").read().replace(b"\r\n", b"\n"))
    h.update(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:8]


def off_list(root):
    """mods/system/bin/sites-off.txt: places a build failed on: {key: fingerprint of the game's file then}"""
    out = {}
    try:
        for line in open(os.path.join(root, "mods", "system", "bin", "sites-off.txt"), encoding="utf-8"):
            p = line.split()
            if len(p) >= 2 and not line.startswith("#"):
                out[p[0]] = p[1]
    except OSError:
        pass
    return out


def write_off_list(root, off):
    path = os.path.join(root, "mods", "system", "bin", "sites-off.txt")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not off:
        if os.path.isfile(path):
            os.remove(path)
        return
    write(path, "# places of the mods a build of the game failed on (repatch.py): left out until the game's file changes\n"
          + "".join(f"{k} {v}\n" for k, v in sorted(off.items())))


def pristine_of(root, name):
    """the game's own file without the mods: the current one when it has no markers (it is kept), else the kept copy,
    else (a game patched by an older version of this) the current one with each known place put back."""
    path = os.path.join(root, "runtime", name)
    keep = os.path.join(root, "mods", "system", "bin", "pristine", name)
    text = read(path)
    if ">>> mods:" not in text:
        os.makedirs(os.path.dirname(keep), exist_ok=True)
        if not os.path.isfile(keep) or read(keep) != text:
            write(keep, text)
        return text
    if os.path.isfile(keep):                            # (an update always brings the file without markers: then it is kept anew)
        return read(keep)
    nl = "\r\n" if "\r\n" in text else "\n"
    for i, (n, original, patched, begin, what) in enumerate(SITES):
        if n != name:
            continue
        for orig, pat, beg in [(original, patched, begin)] + VARIANTS.get(SITE_KEYS[i], []):
            b, e = beg.replace("\n", nl), END.replace("\n", nl)
            if b in text:
                text = re.sub(re.escape(b) + r".*?" + re.escape(e), lambda m: orig.replace("\n", nl), text, count=1, flags=re.S)
    if ">>> mods:" in text:
        return None
    os.makedirs(os.path.dirname(keep), exist_ok=True)
    write(keep, text)
    return text


TOKEN = re.compile(r'"(?:\\.|[^"\\\n])*"|\w+|\S')


def loose_find(text, original):
    """where the original lines are when an update changed only spaces, line breaks or comments: (start, end), or None
    when they aren't there or are there more than once"""
    lines = []
    for line in original.strip("\n").split("\n"):
        code = re.sub(r"/\*.*?\*/\s*$|//.*$", "", line).strip()
        if code:
            lines.append(TOKEN.findall(code))
    if not lines:
        return None
    gap = r"(?:\s|/\*.*?\*/|//[^\n]*\n)*"
    body = gap.join(gap.join(re.escape(t) for t in toks) for toks in lines)
    pat = re.compile(r"^[ \t]*" + body + r"[ \t]*(?:/\*.*?\*/|//[^\n]*)?[ \t]*\r?\n", re.M | re.S)
    found = list(pat.finditer(text))
    return (found[0].start(), found[0].end()) if len(found) == 1 else None


def put_site(text, original, patched):
    """one place into the text: (new text, how) or (None, "") when it isn't there"""
    nl = "\r\n" if "\r\n" in text else "\n"
    o, p = original.replace("\n", nl), patched.replace("\n", nl)
    if o in text:
        return text.replace(o, p, 1), "exact"
    span = loose_find(text, o)
    if span:
        actual = text[span[0]:span[1]]
        if not actual.endswith(nl):
            actual = actual.rstrip("\r\n") + nl
        return text[:span[0]] + (p.replace(o, actual) if o in p else p) + text[span[1]:], "relaxed"
    return None, ""


def patch_file(root, name, on_keys, report):
    """the game's file = its own copy + the places that are on. -> (changed, {key: state}) with state on / off / unknown"""
    path = os.path.join(root, "runtime", name)
    states = {}
    if not os.path.isfile(path):
        return False, {SITE_KEYS[i]: "unknown" for i, site_ in enumerate(SITES) if site_[0] == name}
    cur = read(path)
    base = pristine_of(root, name)
    if base is None:                                    # can't tell the game's own lines apart: as before, place by place
        changed = False
        for i, (n, original, patched, begin, what) in enumerate(SITES):
            if n == name:
                did, st = site(root, name, original, patched, begin, SITE_KEYS[i] in on_keys)
                changed |= did; states[SITE_KEYS[i]] = st; report.append(f"{SITE_KEYS[i]} {st} (in place)")
        return changed, states
    text = base
    for i, (n, original, patched, begin, what) in enumerate(SITES):
        if n != name:
            continue
        key = SITE_KEYS[i]
        if key not in on_keys:
            states[key] = "off"; report.append(f"{key} off"); continue
        for k, (orig, pat, beg) in enumerate([(original, patched, begin)] + VARIANTS.get(key, [])):
            new, how = put_site(text, orig, pat)
            if new is not None:
                text = new; states[key] = "on"
                report.append(f"{key} on ({how}{', form ' + str(k + 1) if k else ''})")
                break
        else:
            states[key] = "unknown"; report.append(f"{key} not found")
    if text != cur:
        write(path, text)
    return text != cur, states


def site(root, name, original, patched, begin, on):
    """-> (changed, state) with state "on", "off" or "unknown" (the file isn't what this expects)."""
    path = os.path.join(root, "runtime", name)
    if not os.path.isfile(path):
        return False, "unknown"
    text = read(path)
    nl = "\r\n" if "\r\n" in text else "\n"
    original, patched = original.replace("\n", nl), patched.replace("\n", nl)
    begin, end = begin.replace("\n", nl), END.replace("\n", nl)
    block = re.escape(begin) + r".*?" + re.escape(end)
    if begin in text:
        new = re.sub(block, lambda m: patched if on else original, text, count=1, flags=re.S)
    elif original in text:
        new = text.replace(original, patched, 1) if on else text
    else:
        return False, "unknown"
    if new != text:
        write(path, new)
    return new != text, "on" if on else "off"


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    if not os.path.isfile(os.path.join(root, "runtime", "input.c")):
        print("   No runtime\\input.c here: is this the DQIX Enhanced folder?", root)
        return 1
    on = wanted(root)
    changed = retire(root)
    if len(sys.argv) > 3 and sys.argv[2] == "--off":     # repatch.py: a build failed on these places
        off = off_list(root)
        for key in sys.argv[3].split(","):
            name = SITES[SITE_KEYS.index(key)][0] if key in SITE_KEYS else "wrap.txt"
            pp = os.path.join(root, "runtime" if key in SITE_KEYS else "", name)
            base = pristine_of(root, name) if key in SITE_KEYS and os.path.isfile(pp) else (read(pp) if os.path.isfile(pp) else "")
            off[key] = fingerprint(base or "") + mods_print(root)
        write_off_list(root, off)
    off = off_list(root)
    fresh = {}
    for key, fp in off.items():                          # a place stays out only while the game's file is the one the build failed with
        if key not in SITE_KEYS and key != "wrap":       # a place an earlier version of the mods had
            continue
        name = SITES[SITE_KEYS.index(key)][0] if key in SITE_KEYS else "wrap.txt"
        pp = os.path.join(root, "runtime", name) if key in SITE_KEYS else os.path.join(root, name)
        now = (pristine_of(root, name) if key in SITE_KEYS else read(pp)) if os.path.isfile(pp) else None
        if now is not None and fingerprint(now) + mods_print(root) == fp:
            fresh[key] = fp
        else:
            print(f"   The game or the mods changed since the build failed with \"{key}\": trying it again.")
    if fresh != off:
        write_off_list(root, fresh)
    off = fresh
    on_keys = {k for k in SITE_KEYS if on and k not in off}
    if not is_linux():
        on_keys -= LINUX_KEYS
    if "act" not in on_keys:
        on_keys -= {"menu"} | LINUX_KEYS                 # the Cheats entry without what it does would be an entry that does nothing
    report, states = [], {}
    for name in dict.fromkeys(n for n, *_ in SITES):     # (input.c first: the places below call into its files)
        did, st = patch_file(root, name, on_keys, report)
        changed |= did
        states.update(st)
        if states.get("input") != "on":
            on_keys -= NEEDS_INPUT
        if "ui" in states and states["ui"] != "on":      # (menu_items.c comes after frontend_sdl.c)
            on_keys.discard("items")
    for i, (name, original, patched, begin, what) in enumerate(SITES):
        state = states.get(SITE_KEYS[i], "unknown")
        if state == "off" and on and SITE_KEYS[i] in off:
            print(f"   [off] {what}: the game didn't build with it (mods\\system\\bin\\build.log); it is tried again after the next update.")
        files = FILES if i == 0 else MENU_FILES if SITE_KEYS[i] == "act" else HUD_FILES if SITE_KEYS[i] == "hud" else []
        for f in files:          # the mods' own files go with their call in the game: without it they would be dead weight
            dst = os.path.join(root, "runtime", f)
            if state == "on":
                src = read(os.path.join(root, "mods", "system", "src", "runtime", f))
                if not os.path.isfile(dst) or read(dst) != src:
                    write(dst, src)
                    changed = True
            elif os.path.isfile(dst):
                os.remove(dst)
                changed = True
        if state == "on":
            print(f"   [on] {what}")
        elif state == "unknown":
            print(f"   [skipped] {what}: this version of the game has runtime\\{name} written differently."
                  + ("  Cheats still work when you play alone." if i == 0 else "  Cheats can still be switched in the files (see USER GUIDE.txt in the download)."
                     if name in ("menu_win32.c", "frontend_sdl.c", "update.c") else "  \"Instant loading\" stays off."))
    for f in GONE:
        dst = os.path.join(root, "runtime", f)
        if os.path.isfile(dst):
            os.remove(dst)
            changed = True
    wrap_on = on and states.get("input") == "on" and "wrap" not in off      # live code mods need the mods' own files (input)
    lp_changed, lp_wrap, nfn, nsite = livepatch_files(root, wrap_on, states.get("input") == "on")
    changed |= lp_changed
    chain_changed, chains = chain_site(root, wrap_on)
    changed |= chain_changed
    unchained = wrap_on and not chains and wrapped_twice(root, WRAP_LINES + lp_wrap)
    if unchained:                                   # two hooks on one function and the game's recompiler can't be made to chain them
        wrap_on = False
        changed |= livepatch_files(root, False, states.get("input") == "on")[0]
        print("   [skipped] Code mods that switch while the game runs: this version of the game has recomp\\build.py written differently.")
    if wrap_site(root, wrap_on, lp_wrap):
        changed = True
    report.append("wrap " + ("on" if wrap_on else "off"))
    rp = os.path.join(root, "mods", "system", "bin", "repatch.txt")
    os.makedirs(os.path.dirname(rp), exist_ok=True)
    write(rp, "# how each place of the mods was found in the game's code (apply_runtime_mod.py)\n" + "\n".join(report) + "\n")
    if wrap_on and nfn:
        print(f"   [on] Code mods switch while the game runs: {nsite} instruction sites in {nfn} functions")
    if wrap_on:
        print("   [on] Lower-level characters get more experience (when switched on in the Cheats window)")
    elif on and "wrap" in off:
        print("   [off] Code mods that switch while the game runs: the game didn't build with them; tried again after the next update.")
    if not on:
        print("   The mods' part of the game: off (sync_cheats = no).")
    if changed:
        print("   The game will be rebuilt.")
    return 10 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
