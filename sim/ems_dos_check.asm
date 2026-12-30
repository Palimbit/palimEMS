; SPDX-License-Identifier: GPL-3.0-or-later
; Copyright (c) 2026 rtzor (Palimbit). See LICENSE.
; Original 8086-only DOS guest; no host interception of DOS or EMS services.
bits 16
cpu 8086
org 100h
start:
    push cs
    pop ds
    cld
    mov ax,1
    call stage
    mov ah,30h
    int 21h
    mov [version],ax
    cmp ax,1403h
    jne fail
    mov ah,40h
    int 67h
    or ah,ah
    jnz fail
    mov ah,42h
    int 67h
    or ah,ah
    jnz fail
    mov [free_pages],bx
    cmp dx,128
    jne fail
    cmp bx,128                  ; RAMDRIVE must already own EMS pages
    jae fail
    cmp bx,2
    jb fail
    mov ax,2
    call stage
    mov ah,41h
    int 67h
    or ah,ah
    jnz fail
    cmp bx,0d000h
    jne fail
    mov [frame],bx
    mov bx,2
    mov ah,43h
    int 67h
    or ah,ah
    jnz fail
    mov [handle],dx
    xor bx,bx
    mov ax,4400h
    int 67h
    or ah,ah
    jnz fail
    mov es,[frame]
    xor di,di
    mov cx,2000h
    mov ax,0a55ah
    rep stosw
    mov dx,[handle]
    mov ah,47h                  ; save mapping context for this handle
    int 67h
    or ah,ah
    jnz fail
    mov bx,1
    mov ax,4400h
    int 67h
    or ah,ah
    jnz fail
    xor di,di
    mov cx,2000h
    mov ax,05aa5h
    rep stosw
    mov ah,48h                  ; restore mapping context
    int 67h
    or ah,ah
    jnz fail
    xor di,di
    mov cx,2000h
    mov ax,0a55ah
    repe scasw
    jne fail
    mov bx,1
    mov ax,4400h
    int 67h
    or ah,ah
    jnz fail
    xor di,di
    mov cx,2000h
    mov ax,05aa5h
    repe scasw
    jne fail
    mov ah,45h                  ; free handle after checking both pages
    int 67h
    or ah,ah
    jnz fail
    mov ax,3
    call stage
    mov dx,filename
    xor cx,cx
    mov ah,3ch
    int 21h
    jc fail
    mov [filehandle],ax
    mov bp,6
    xor bl,bl
write_block:
    call pattern
    mov bx,[filehandle]
    mov dx,buffer
    mov cx,32768
    mov ah,40h
    int 21h
    jc fail
    cmp ax,32768
    jne fail
    inc byte [block]
    dec bp
    jnz write_block
    mov bx,[filehandle]
    mov ah,3eh
    int 21h
    jc fail
    mov ax,4
    call stage
    mov dx,filename
    mov ax,3d00h
    int 21h
    jc fail
    mov [filehandle],ax
    mov byte [block],0
    mov bp,6
read_block:
    mov bx,[filehandle]
    mov dx,buffer
    mov cx,32768
    mov ah,3fh
    int 21h
    jc fail
    cmp ax,32768
    jne fail
    mov si,buffer
    mov cx,32768
    mov al,[block]
    mov dl,al
compare:
    lodsb
    cmp al,dl
    jne fail
    add dl,13
    loop compare
    inc byte [block]
    dec bp
    jnz read_block
    mov bx,[filehandle]
    mov cx,1
    mov dx,buffer
    mov ah,3fh
    int 21h
    jc fail
    or ax,ax
    jnz fail
    mov ah,3eh
    int 21h
    jc fail
    mov ax,5
    call stage
    xor ax,ax
    mov es,ax
    mov word [es:500h],08686h
    mov ax,[free_pages]
    mov [es:504h],ax
    mov ax,[version]
    mov [es:508h],ax
    mov dx,success
    mov ah,9
    int 21h
    mov ax,4c00h
    int 21h
fail:
    xor ax,ax
    mov es,ax
    mov word [es:500h],0e001h
    mov dx,failure
    mov ah,9
    int 21h
    mov ax,4c01h
    int 21h
stage:
    push es
    push bx
    xor bx,bx
    mov es,bx
    mov [es:502h],ax
    pop bx
    pop es
    ret
pattern:
    push ds
    pop es
    mov di,buffer
    mov cx,32768
    mov al,[block]
fill:
    stosb
    add al,13
    loop fill
    ret
frame dw 0
handle dw 0
filehandle dw 0
free_pages dw 0
version dw 0
block db 0
filename db 'C:\EMSTEST.BIN',0
success db 'EMS AND RAMDRIVE PASS',13,10,'$'
failure db 'EMS TEST FAIL',13,10,'$'
buffer:
    times 32768 db 0
