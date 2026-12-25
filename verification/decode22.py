"""Run isolated vendor DXE LZMA decoder in Unicorn, compare output with liblzma."""
from make22 import *
from unicorn import Uc,UC_ARCH_X86,UC_MODE_64
from unicorn.x86_const import *
if not __debug__:raise RuntimeError('asserts needed')
image=Path(sys.argv[1])
b=image.read_bytes()
core=next(Path(str(image)+'.dump').rglob('* DxeCore/*/*PE32*/body.bin')).read_bytes()
assert sha(core)=='4baf7d71d452fb45e58da561c9fe69b35b2db7e399faf4e33e9760b048531fc4'
for name,(_,sec,_) in regions.items():
 s=b[sec:sec+u(b,sec,3)]
 orig=lzma.decompress(s[24:])
 m=Uc(UC_ARCH_X86,UC_MODE_64)
 m.mem_map(0,0x100000);m.mem_map(0x110000,0x10000)
 m.mem_map(0x200000,0x100000);m.mem_map(0x400000,0x400000)
 m.mem_write(0,core);m.mem_write(0x200000,s)
 m.mem_write(0x90000,pack('<Q',0x400000))
 m.mem_write(0x80008,pack('<Q',0x91000))
 for r,v in [(UC_X86_REG_RSP,0x80008),(UC_X86_REG_RCX,0x200000),(UC_X86_REG_RDX,0x90000),(UC_X86_REG_R8,0x110000),(UC_X86_REG_R9,0x90010)]:m.reg_write(r,v)
 m.emu_start(0x12114,0x91000,timeout=60000000)
 assert m.reg_read(UC_X86_REG_RIP)==0x91000 and m.reg_read(UC_X86_REG_RAX)==0
 actual=bytes(m.mem_read(0x400000,len(orig)))
 assert actual==orig
 print(name,'LZMA',hex(s[24]),len(orig),sha(actual),'OK',flush=True)
