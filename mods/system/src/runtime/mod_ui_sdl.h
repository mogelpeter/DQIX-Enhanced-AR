/* DQIX Enhanced mods: the Linux cheat menu (mod_cheatmenu.c) in the game's window. Included by runtime/frontend_sdl.c in a
 * marked place (apply_runtime_mod.py), right before frontend_frame, so it can use that file's own functions; the window's
 * frame and the in-game menu's loop call mod_ui_frame. */
#ifndef _WIN32
#include "mod_ui.h"
#include "menu_ingame.h"

int mod_editor_waiting(void);                /* mod_menu.c: the save editor pressed Export */

static void mu_open(void) { ingame_menu_open(); }
static void mu_list(const char* title, const char* const* items, const char* const* rights, int n, int sel, const char* foot) { ingame_list_begin(title, items, rights, n, sel, foot); }
static int mu_list_result(void) { return ingame_list_result(); }
static void mu_text(const char* title, const char* prompt, const char* initial, int max) { ingame_text_begin(title, prompt, initial, max); SDL_StartTextInput(); }
static int mu_text_result(char* out, size_t n) {
    int r = ingame_text_result(out, n);
    if (r != -2) SDL_StopTextInput();
    return r;
}
static void mu_dialog(const char* title, const char* text, const char* const* buttons, int n, int def, int cancel) { ingame_dialog_begin(title, text, buttons, n, def, cancel, NULL, 0); }
static int mu_dialog_result(void) { return ingame_dialog_result(NULL); }
static int mu_busy(void) { return ingame_dialog_is_on(); }
static void mu_clip_set(const char* text) { SDL_SetClipboardText(text); }
static char* mu_clip_get(void) {
    char* s = SDL_HasClipboardText() ? SDL_GetClipboardText() : NULL;
    char* out = s ? strdup(s) : NULL;
    if (s) SDL_free(s);
    return out;
}
static void mu_restart(void) { restart_with(NULL); }
static void mu_quit(void) { backup_flush(); settings_save(); exit(0); }

static void mod_ui_frame(void) {
    static const ModUi ui = { mu_open, mu_list, mu_list_result, mu_text, mu_text_result, mu_dialog, mu_dialog_result, mu_busy, mu_clip_set, mu_clip_get, mu_restart, mu_quit };
    if (!g_win || !g_gl) return;
    static unsigned calls;
    if (++calls % 20 == 0 && mod_editor_waiting()) do_action(9364);
    mod_ui_tick(&ui);
}
#endif
