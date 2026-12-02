/* Live snapshots of the running game (snapshot.c). */
#pragma once
#include <stddef.h>
#include <stdint.h>

int snapshot_available(void);                 /* this build and run can take and load them */
void snapshot_request(const char* path);      /* take one at the next frame, into that file */
/* the last one taken or loaded: 1 ok, 0 failed, -1 none yet */
int snapshot_last(char* path, size_t n, long* when, uint64_t* frame);
void snapshot_point(void);
int snapshot_take(const char* path);           /* on the game's thread at the snapshot point: take one now (1 = written) */
int snapshot_frame_of(const char* path, uint64_t* frame);
int snapshot_extract_save(const char* path, const char* out);   /* the save inside a snapshot, as a .sav file */   /* the frame a snapshot file holds (any build) */                    /* io.c, each frame: takes a requested one */
int snapshot_boot(void);                      /* threads.c: DQIX_SNAPSHOT_LOAD=file -> loaded (1), the game continues from it */
void snapshot_keep(void* p, size_t n);        /* this run's own, left as it is by a load */
int snapshot_probe(const char* path, long* when, uint64_t* frame);   /* a snapshot this program can load? */
