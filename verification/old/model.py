"""Offline test of selected 4001 functions only. No system firmware or host PCI access."""
import sys, csv, itertools, hashlib, uuid
from pathlib import Path
from struct import pack
from unicorn import *
from unicorn.x86_const import *
root=Path(sys.argv[1] if len(sys.argv)>1 else 'candidate.offline.dump')
default=next(root.rglob('* IntelSetup/body.bin')).read_bytes()
assert len(default)==0x17d6 and not default[0x177d]
def image(name,digest):
    for f in root.rglob('* '+name+'/*/* PE32 image section/body.bin'):
        b=f.read_bytes()
        if hashlib.sha256(b).hexdigest()==digest:return b
    raise RuntimeError('Need original '+name+' PE, UEFIExtract dump')
fw=image('IioInit','b59db2f99e907c119a46d955d0b818bcbdd45d92263cd60c22335b12d1678b97')
ofs=[0x533,0x537,0x53b]
C=0x110000
E=0xe0000000
H=0x300000
ids=[i<<15|0x190 for i in (1,2,3)]
def values(b):return tuple(b[o] for o in ofs)
def show(t):return '/'.join('%02X'%x for x in t)
class Model:
    def __init__(self,code,rt,mode):
        m=self.m=Uc(UC_ARCH_X86, UC_MODE_64)
        m.mem_map(0,0x400000)
        m.mem_write(0,code)
        self.get=m.reg_read
        self.set=m.reg_write
        self.r=lambda a,n=8:int.from_bytes(m.mem_read(a,n),'little')
        self.p=lambda a,x,n=8:m.mem_write(a,x.to_bytes(n,'little'))
        self.nv={'IntelSetup':default,'Setup':bytes(0x145),'FTMActiveFlag':b'\1'}
        self.saves=[]
        self.p(rt,0x210000)
        for i in range(2):
            a=0x220000+i*16
            self.p(0x210048+i*16,a)
            self.mock(a,self.access)
    def mock(self,a,fn):
        self.m.mem_write(a,b'\xc3')
        self.m.hook_add(UC_HOOK_CODE,fn,None,a,a)
    def access(self,m,at,sz,ud):
        name=bytes(m.mem_read(self.get(UC_X86_REG_RCX),64)).decode('utf-16le','replace').split(chr(0))[0]
        assert name in self.nv,name
        if name=='IntelSetup':
            assert bytes(m.mem_read(self.get(UC_X86_REG_RDX),16))==uuid.UUID('EC87D643-EBA4-4BB5-A1E5-3F3E36B20DA9').bytes_le
        arg=self.get(UC_X86_REG_R9)
        attr=self.get(UC_X86_REG_R8)
        buf=self.r(self.get(UC_X86_REG_RSP)+0x28)
        if at==0x220000:
            b=self.nv[name]
            assert self.r(arg)>=len(b),(name,self.r(arg))
            m.mem_write(buf,b)
            self.p(arg,len(b))
            if attr:self.p(attr,3,4)
        else:
            assert name=='IntelSetup' and arg==len(default),(name,arg)
            b=bytes(m.mem_read(buf,arg))
            self.saves.append((values(b),attr))
            self.nv[name]=b
        self.set(UC_X86_REG_RAX,0)
    def call(self,rva,x=C,y=0):
        self.set(UC_X86_REG_RCX,x)
        self.set(UC_X86_REG_RDX,y)
        sp=0x380008
        self.set(UC_X86_REG_RSP,sp)
        self.p(sp,0x390000)
        try:self.m.emu_start(rva,0x390000,count=300000)
        finally:
            if self.get(UC_X86_REG_RIP)!=0x390000:
                raise RuntimeError(hex(rva),hex(self.get(UC_X86_REG_RIP)),hex(self.r(self.get(UC_X86_REG_RSP))))
        return self.get(UC_X86_REG_RAX)
def dxe(opts,g21,g6,mask,early=0,pei=(),kind=2,phase=0,links=1,code=fw,nv=None,captured=None):
    s=Model(code,0x17320,'dxe')
    m=s.m
    if nv is None:
        b=bytearray(default)
        for o,v in zip(ofs,opts):b[o]=v
        b[0x177d]=phase
    else:
        b=bytes(nv)
        assert len(b)==len(default) and values(b)==opts and b[0x177d]==phase
    s.p(0x18440,C)
    s.p(0x17328,H)
    m.mem_write(H,pack('<HHI',4,0x1700,0)+uuid.UUID('7ff396a1-ee7d-431e-ba53-8fca127c44c0').bytes_le)
    m.mem_write(H+0x1700,pack('<HHI',4,0x100,0)+fw[0x2a0:0x2b0])
    s.p(H+0x1800,0xffff,2)
    s.p(H+0x16d2,early,1)
    s.nv["IntelSetup"]=bytes(b)
    s.p(H+0x175e,0x13,1)
    s.p(H+0x10d6,1,1)
    s.p(H+0x10d6+3,0xff,1)
    s.p(H+0x10d6-17,E)
    s.p(H+0x10d6+0x5c5,0x406f if kind==2 else 0x306f,4)
    s.p(H+0x10d6+0x5c3,kind,1)
    s.p(H+0x10d6+0x5c9,1,1)
    m.mem_map(E,0x1000000)
    m.mem_map(0xeff00000,0x100000)
    s.p(0xefff308c,mask,2)
    for j in range(0x9d0,0xa28,8):s.p(E+(fw[j]<<15)+(fw[j+1]<<12),0x8086,2)
    for offset,size,v in pei:s.p(E+offset,v&7,size)
    for j in range(1,11):
        at=E+(fw[0x9d0+8*j]<<15)+(fw[0x9d1+8*j]<<12)
        s.p(at+8,0x06040000,4)
        if links:
            s.p(at+0xa2,0x2043,2)
            s.p(at+0xaa,0x40,2)
    def gpio(m,port,size,ud):
        if port!=0x50c:return 0xffffffff
        return g21<<21|g6<<6
    m.hook_add(UC_HOOK_INSN,gpio,None,1,0,UC_X86_INS_IN)
    s.mock(0x616c,lambda *args:s.set(UC_X86_REG_RAX,0))
    steps=[]
    def record(*args):steps.append(tuple(s.r(C+o,1) for o in (0x249,0x24d,0x251)))
    for a in [0x6449,0x6517]:m.hook_add(UC_HOOK_CODE,record,None,a,a)
    writes={}
    def log(m,t,a,n,v,ud):
        if a&4095==0x9c:caps[hex(a-E)]=(v>>4)&63
        if a-E in ids:writes[a-E]=v
    m.hook_add(UC_HOOK_MEM_WRITE,log,None,E,E+0xfffff)
    seen=set(); raw=[]; caps={}
    checks=set()
    def track(m,a,n,u):
        k=s.get(UC_X86_REG_R12)
        if a==0xc656:checks.add(k)
        else:seen.add(k)
    for addr in (0xc656,0xc665):m.hook_add(UC_HOOK_CODE,track,None,addr,addr)
    s.call(0x635c)
    record()
    assert s.r(C+0xf0b,1)==early

    s.set(UC_X86_REG_RBX,C)
    s.p(0x18430,C)
    s.p(0x17330,0x211000)
    s.p(C+0x112e,0x212000)
    for i in range(8):s.p(0x212000+i*8,0x221000)
    s.p(0x211000,0x221000)
    s.mock(0x221000,lambda *args:s.set(UC_X86_REG_RAX,0))
    s.mock(0x15528,lambda *args:None)
    s.set(UC_X86_REG_RBP,4)
    s.set(UC_X86_REG_RSP,0x380000)
    try:m.emu_start(0x5de2,0x5f62,count=1000000)
    finally:assert s.get(UC_X86_REG_RIP)==0x5f62,hex(s.get(UC_X86_REG_RIP))
    assert len(s.saves)==2 and all(x[0]==opts for x in s.saves)
    if captured is not None:captured.append(s.nv["IntelSetup"])
    widths=tuple(m.mem_read(C+0xfcf,10))
    s.p(0x17310,0x213000)
    for i in (0x50,0xa8,0x68):s.p(0x213000+i,0x221000)
    s.p(0x2130f8,0x221000)
    s.p(0x213140,0x221010)
    s.mock(0x221010,lambda *args:s.set(UC_X86_REG_RAX,0x800000000000000e))
    raw=[list(m.mem_read(C+o,11)) for o in [0xfa2,0x8d6,0x449]]
    s.call(0xc488)
    s.call(0xcd30)
    s.call(0xe49c)
    hide=tuple(s.r(0xeff870b0+4*i,4) for i in range(4))
    assert hide==tuple(s.r(0xefff3040+4*i,4) for i in range(4))
    after=tuple(m.mem_read(C+0xfcf,10))
    return steps,writes,widths,after,sorted(checks-{0}),sorted(seen-{0}),raw[1],caps,hide
