.intel_syntax noprefix
.text
.global policy
policy:
    # RAX = ECAM base, RBX = IIO context. Keep two original GPIO reads.
    test WORD PTR [rax+0xfff308c], 0x1ff8
    lea rcx,[rbx+0x249]
    mov edx,0x50c
    in eax,dx
    mov r8d,eax
    in eax,dx
    jnz limited
    # IOU2 values 0 and 1 are valid. Fall back to x8 for Auto.
    cmp BYTE PTR [rcx+8],1
    jbe group0
    mov BYTE PTR [rcx+8],1
group0:
    # 0..3 respect the x8 boundary. Full x16 requires GPIO6 high.
    cmp BYTE PTR [rcx],3
    jbe group1
    test al,0x40
    jz share0
    mov BYTE PTR [rcx],4
    jmp group1
limited:
    mov BYTE PTR [rcx+8],0
    mov BYTE PTR [rcx],3
    jmp original1
share0:
    mov BYTE PTR [rcx],3
group1:
    cmp BYTE PTR [rcx+4],3
    jbe done
original1:
    bt r8d,21
    jc done
    mov BYTE PTR [rcx+4],3
done:
    .org 0x57,0x90
