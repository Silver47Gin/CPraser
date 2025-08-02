.data

.text
.global main
GLOBAL_INIT:
FUNC_fibonacci:
    cmp R0, #0
    beq L0
    mov R0, R1
    bx lr
    jmp L1
L0:
L1:
    sub R2, R1, 1
    bl fibonacci
    sub R3, R1, 2
    bl fibonacci
    add R6, R4, R5
    mov R0, R6
    bx lr
    mov R0, 0
    bx lr
FUNC_main:
    mov R7, #0
    mov R8, #0
    jmp L3
L2:
    bl fibonacci
    mov R10, R9
    add R11, R7, R10
    mov R7, R11
L4:
    add R12, R8, 1
    mov R8, R12
L3:
    cmp R13, #0
    bne L2
L5:
    mov R0, R7
    bx lr
    mov R0, 0
    bx lr
    mov R7, #1
    swi 0