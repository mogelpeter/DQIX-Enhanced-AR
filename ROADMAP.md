# Roadmap (next session)

Everything below is open. Cheat/feature work goes into BOTH repos (this one and `DQIX-Enhanced-Full`), see CLAUDE.md.

## 1. Press R in battle: skip the skill animation  (DONE as a hold-R speed-up, NOTES 102)
- "Hold R to speed up battle animations" (animskip.c): animation time x3 while R is held. It speeds the current action's animation rather than jumping to its end; if a true skip is wanted, the hook point is the same (GameState::GetAnimationDeltaTime, 02010218 USA).

## 2. Complete one quest from the cheat menu
- Not started; the quest state IS located now (NOTES 102: status nibbles 0x02108B10, cleared bits 0x0210949C), but what the NPC reads is not tested. The save has it (dqix editor: https://github.com/dqix/editor knows the layout), the same bytes should sit in main RAM near the party records (0x020F54B4 downwards) / the player block (gold 0x020F6D48, bank 0x020F6D44). Diff RAM before/after accepting and finishing a quest with `drive.py read`.
- Wanted: a drop-down of quests; picking one sets its requirement done (so the NPC accepts it), then a notification tells how to finish it ("talk to the quest giver"). Quest texts: `data/bin/quest_msg.bin`.
- UI: a group like "Set level" (catalog.py, Party page) or a Records & quests drop-down; the notification can be the cheat's grey note / a Win32 message box from mod_cheatwin.c.

## 3. Battle overlay on Linux  (DONE 2026-12-03, NOTES 102)
- Works in WSL/xvfb; a real click on a Steam Deck is unchecked.

## 4. Verify what was shipped untested
- (checked in the code, NOTES 102) **Monsters always drop their items** (cheats/monsters-always-drop-items.txt): never tested in a fight. Turn it on with `Apply.bat`, force a battle, check every slot drops. Check whether quest items really are one of the three slots (patch at ov023 021f47ec); if not, find the quest-drop path (r11 record bits at 021f47a8..021f47dc are map special drops, not quests).
- **Set level**: check attack/defence after the menu recalculates, the vocation byte for each member (+0x914), going down in level, and that the game's next level-up is correct. Spells of the new level are not added.
- **Full repo updater**: run a real update from an older folder (git clone and unpacked zip) with `gh` signed in; `DQIX_AR_UPDATE_FAKE="1,v9.9.9"` + `DQIX_AR_UPDATE_TEST=1` prints the check.
- **Discord webhook on the Full repo** (id 720073603): confirm the next push/release shows up in Discord.
- (fixed, NOTES 102) `dev test static` failed on `test_repatch` step 2 ("relaxed places not found: menu, act"), already before these changes; the mods' "input" place is left out by the build (`mods\system\bin\build-failed-1.log`), find out why `mod_cheats.c` / input.c fails there on a clean build.

## Facts found this session (for the next one)
- Party record (0x020F54B4 - i * 0x964): EXP per vocation +0xFC + 4v, level per vocation +0x130 + 2v, vocation byte +0x914, max HP +0x30, max MP +0x32.
- `data/prm/level0..12.bin`: from word 8, 13 words per level: 2 flags, EXP, ten stats (HP = stat 7, MP = stat 8).
- ROM files are readable with `rom_text.Nds(path).read("data/...")` (see catalog.py); the drop routine is ov023 021f454c (slots at 021f4778).
- Main-program addresses differ EU/USA by +0x10 in places (wrap.txt names vs recomp), overlay addresses are the same; RAM data addresses are the same.
