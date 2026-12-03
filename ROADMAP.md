# Roadmap (next session)

Everything below is open. Cheat/feature work goes into BOTH repos (this one and `DQIX-Enhanced-Full`), see CLAUDE.md.

## 1. Press R in battle: skip the skill animation (one attack, not all four)
- Not started. Look at: how a battle action's animation is played (the battle overlay `mod_hud.c` already reads battle RAM; `view-battle-animation.txt` and the "animation before" Encounters cheat show where the game decides to play one).
- Needs: the R button read in battle (input.c / `mod_cheats_in` keys), a way to end only the current action's animation (finish/skip the animation player for that actor), not a global speed-up.
- Check headless with `drive.py` (`do "R"` during a forced fight: `DQIX_MOD_FORCE=3`).

## 2. Complete one quest from the cheat menu
- Not started; the quest state is NOT located in RAM yet. The save has it (dqix editor: https://github.com/dqix/editor knows the layout), the same bytes should sit in main RAM near the party records (0x020F54B4 downwards) / the player block (gold 0x020F6D48, bank 0x020F6D44). Diff RAM before/after accepting and finishing a quest with `drive.py read`.
- Wanted: a drop-down of quests; picking one sets its requirement done (so the NPC accepts it), then a notification tells how to finish it ("talk to the quest giver"). Quest texts: `data/bin/quest_msg.bin`.
- UI: a group like "Set level" (catalog.py, Party page) or a Records & quests drop-down; the notification can be the cheat's grey note / a Win32 message box from mod_cheatwin.c.

## 3. Battle overlay on Linux
- The overlay (mod_hud.c) is drawn into the Windows window's overlay layer (`gl_set_overlay`, frontend_sdl.c) and its buttons go through `mod_cheatwin.c` (Win32). NOTES (100) removed the menu item from the in-game (Linux) menu.
- Needs: check `mod_hud.c` for Win32-only calls, draw into the SDL frontend's overlay on Linux, route button presses (`mod_hud_press`) without Win32, test in WSL/podman (see memory `dqix-linux`). Only this (AR) repo: the Full repo has no Linux part.

## 4. Verify what was shipped untested
- **Monsters always drop their items** (cheats/monsters-always-drop-items.txt): never tested in a fight. Turn it on with `Apply.bat`, force a battle, check every slot drops. Check whether quest items really are one of the three slots (patch at ov023 021f47ec); if not, find the quest-drop path (r11 record bits at 021f47a8..021f47dc are map special drops, not quests).
- **Set level**: check attack/defence after the menu recalculates, the vocation byte for each member (+0x914), going down in level, and that the game's next level-up is correct. Spells of the new level are not added.
- **Full repo updater**: run a real update from an older folder (git clone and unpacked zip) with `gh` signed in; `DQIX_AR_UPDATE_FAKE="1,v9.9.9"` + `DQIX_AR_UPDATE_TEST=1` prints the check.
- **Discord webhook on the Full repo** (id 720073603): confirm the next push/release shows up in Discord.
- `dev test static` fails on `test_repatch` step 2 ("relaxed places not found: menu, act"), already before these changes; the mods' "input" place is left out by the build (`mods\system\bin\build-failed-1.log`), find out why `mod_cheats.c` / input.c fails there on a clean build.

## Facts found this session (for the next one)
- Party record (0x020F54B4 - i * 0x964): EXP per vocation +0xFC + 4v, level per vocation +0x130 + 2v, vocation byte +0x914, max HP +0x30, max MP +0x32.
- `data/prm/level0..12.bin`: from word 8, 13 words per level: 2 flags, EXP, ten stats (HP = stat 7, MP = stat 8).
- ROM files are readable with `rom_text.Nds(path).read("data/...")` (see catalog.py); the drop routine is ov023 021f454c (slots at 021f4778).
- Main-program addresses differ EU/USA by +0x10 in places (wrap.txt names vs recomp), overlay addresses are the same; RAM data addresses are the same.
