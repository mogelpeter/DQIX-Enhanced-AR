/* The coroutine switch for Windows x64 (coro.h).
 *
 * dq_coro_swap(&from_sp, to_sp) saves the callee-saved registers (rbx rbp rdi
 * rsi r12-r15, xmm6-xmm15) and the thread's stack bounds from the TIB
 * (StackBase gs:0x08, StackLimit gs:0x10, DeallocationStack gs:0x1478) on the
 * current stack, stores the stack pointer, then loads the other stack and
 * restores the same from it. A new coroutine's stack is laid out as if it had
 * been switched out just before its first instruction (dq_coro_prepare); it
 * starts in dq_coro_start, which calls fn(). */
#include <stdint.h>
#include <string.h>
#include "coro.h"
/* Compiled only with the multiplayer fix's own coro.h (it defines DQIX_CORO_OWN): an update of the game can replace coro.h
 * and leave this file lying around; it must then build to nothing instead of breaking the build. */
#if defined(_WIN32) && defined(DQIX_CORO_OWN)

__asm__(
    ".text\n"
    ".globl dq_coro_swap\n"
    ".def dq_coro_swap; .scl 2; .type 32; .endef\n"
    "dq_coro_swap:\n"
    "    push %rbp\n    push %rbx\n    push %rdi\n    push %rsi\n"
    "    push %r12\n    push %r13\n    push %r14\n    push %r15\n"
    "    sub $160, %rsp\n"
    "    movdqu %xmm6, 0(%rsp)\n    movdqu %xmm7, 16(%rsp)\n    movdqu %xmm8, 32(%rsp)\n    movdqu %xmm9, 48(%rsp)\n"
    "    movdqu %xmm10, 64(%rsp)\n  movdqu %xmm11, 80(%rsp)\n   movdqu %xmm12, 96(%rsp)\n   movdqu %xmm13, 112(%rsp)\n"
    "    movdqu %xmm14, 128(%rsp)\n movdqu %xmm15, 144(%rsp)\n"
    "    pushq %gs:0x08\n    pushq %gs:0x10\n    pushq %gs:0x1478\n"
    "    mov %rsp, (%rcx)\n"
    "    mov %rdx, %rsp\n"
    "    popq %gs:0x1478\n    popq %gs:0x10\n    popq %gs:0x08\n"
    "    movdqu 0(%rsp), %xmm6\n    movdqu 16(%rsp), %xmm7\n    movdqu 32(%rsp), %xmm8\n    movdqu 48(%rsp), %xmm9\n"
    "    movdqu 64(%rsp), %xmm10\n  movdqu 80(%rsp), %xmm11\n   movdqu 96(%rsp), %xmm12\n   movdqu 112(%rsp), %xmm13\n"
    "    movdqu 128(%rsp), %xmm14\n movdqu 144(%rsp), %xmm15\n"
    "    add $160, %rsp\n"
    "    pop %r15\n    pop %r14\n    pop %r13\n    pop %r12\n"
    "    pop %rsi\n    pop %rdi\n    pop %rbx\n    pop %rbp\n"
    "    ret\n"
    ".globl dq_coro_start\n"
    ".def dq_coro_start; .scl 2; .type 32; .endef\n"
    "dq_coro_start:\n"                       /* entered by ret: rsp % 16 == 8, like a function's entry */
    "    sub $40, %rsp\n"
    "    call *%r12\n"
    "    ud2\n");

void dq_coro_start(void);

void dq_coro_prepare(Coro* c, void (*fn)(void), void* stack_lo, size_t size) {
    uintptr_t top = ((uintptr_t)stack_lo + size) & ~(uintptr_t)15;
    uint64_t* a = (uint64_t*)(top - 16);     /* the "return address" the first switch returns to (16-aligned) */
    a[1] = 0;
    a[0] = (uint64_t)(uintptr_t)dq_coro_start;
    uint64_t* p = a;
    *--p = 0;                                /* rbp */
    *--p = 0;                                /* rbx */
    *--p = 0;                                /* rdi */
    *--p = 0;                                /* rsi */
    *--p = (uint64_t)(uintptr_t)fn;          /* r12: what dq_coro_start calls */
    *--p = 0;                                /* r13 */
    *--p = 0;                                /* r14 */
    *--p = 0;                                /* r15 */
    p -= 20; memset(p, 0, 160);              /* xmm6-xmm15 */
    *--p = (uint64_t)top;                    /* StackBase */
    *--p = (uint64_t)(uintptr_t)stack_lo;    /* StackLimit (the whole stack is committed) */
    *--p = (uint64_t)(uintptr_t)stack_lo;    /* DeallocationStack */
    c->sp = p;
}
#endif
