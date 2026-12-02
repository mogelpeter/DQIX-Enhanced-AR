# How the game saves (church save), found 2026-12-02

Goal: an autosave that writes the real save like a church save (see the plan in the chat of 2026-12-02). EU/USA main-RAM
addresses are the ones of the USA ROM that is built here (check the other ROMs before relying on them).

## The save is an asynchronous job, ticked once per frame
- Scene: overlay 3, `fn_ov003_02159d0c` (the church/confession scene). Its state byte is at `scene+0x580`:
  - `0x65`: starts the job: `020a9eb4(job)` zeroes `{u8 state, u8 b1, u32 buffer}` (job = `scene+0x1B8+0x400`), then state `0x66`.
  - `0x66`: every frame `020aad2c(job, r1 = 0x0211E33C, r2 = flags, r3 = 0)`; flags = `1`, or `1 | 0x14` when `0202c550()` is true.
    Before it: `0202f7d8` + `0202f7b8` (BackgroundLoader lock / free allocations), after it `0202f7f8` (unlock).
    It returns `1` when the job is done, `0` while it is going on. Then the scene goes to state 3 and shows the end message.
- `020aad2c` is a small state machine on `job.state` (0..4):
  - 0: allocates the buffer (`02075920`, 0x6FE4 bytes) and prepares.
  - 1: `020a9ec8(job, r1, r2, r3)` = the serialiser (3.7 KB of code, CRC16 per block via `01ff85b8`, about 28,600 calls of the byte
    routine `01ff85f0`), then `02075adc` starts the asynchronous write of 0x6FE4 bytes to chip address `0x10` (`0x8010` when r3 != 0).
  - 2: waits (`02075cb0` = "write done?"), `02075cc8`, writes the second (mirror) copy to `0x8010`.
  - 3: waits, then the end: state 4, return 1.
- The save chip is a 64 KB EEPROM with two mirrored copies of 0x6FE4 bytes at `0x0010` and `0x8010`; writes reach the emulator as
  SPI commands `0x02`/`0x0A` in `card.c: backup_xfer`, which sets `g_backup_dirty` and calls `backup_flush`.
- Other callers of `020aad2c`: ov001 `02163070`, ov002 `02169efc`, ov003 `02164400` / `02165278` / `0216c00c`, ov004 `0215c974`,
  ov006 `0215cc70` / `0215e69c` (the same job started from other scenes: auto-save on scene changes, wireless, ...).
- The module around it (`020a9298`..`020ae000`) is the save system; the CRC helper `01ff85b8` is called by ten of its functions.

## What this means for an "autosave like a church save"
- It is not necessary to call one function from outside and hope: the job can be started from a safe point on the ARM9 thread
  (init the 12-byte job, call `020aad2c` once per frame with the same arguments as the church scene) and ticked until it returns 1.
  The serialiser runs in one call (a consistent state of that frame); only the chip writes are asynchronous.
- Or, to skip ARM7 and the async part: run states 0 and 1 and copy the buffer to `g_backup[0x10]` and `g_backup[0x8010]` ourselves.
- Still to find out before building it: which game states make the serialiser unsafe (battle, cutscene, menu, warp; the church scene
  holds `0202f7d8` locks and shows its own screen), and what a visitor's save holds while in another world.

## How it was found (for repeating it)
`DQIX_SAVETRACE` hook (temporary, not in the repo): at the first chip write dump the function-entry ring (grown to 4M entries,
with `r14` at entry as the caller) and climb caller by caller: chip IPC `020d0fd4` <- card read thread; CRC `01ff85b8` <-
`020a9ec8` <- `020aad2c` <- `fn_ov003_02159d0c` (return address `0215a104`). The test save's `--field` start already is right after a
church save; press A on "Confession (Save)", confirm twice more, the first chip write came about 190 frames later.
