from model import *
platform=image('Platform','0ac68d87c04b273c9168288a5c2f1d30a867a38315f3b6209ba9cd98e0ba0591' if '4001M' in sys.argv else '019b300e013a9b587bfbbefebb00ad830f4ffe2e730a99f610dc87b39677d4cc')
hii=image('HiiDatabase','9a186f6c4b4fcf740f22d7f6f3ec65044c010e498d36fa82adf3ebe70c5e76fc')
def route(offset,value,badname=False,bundle=None,base_nv=None):
    s=Model(platform,0xd5a0,'platform')
    m=s.m
    m.mem_map(E,0x100000)
    base=0x120000
    m.mem_write(base,hii)
    s.p(0xd530,base+0x480)
    s.p(base+0x4a0,base+0x57c4)
    s.p(0xd598,0x211000)
    s.p(base+0x12180,0x211000)
    s.p(0x211040,0x221000)
    s.p(0x211048,0x221010)
    heap=0x240000
    def alloc(m,at,sz,ud):
        nonlocal heap
        s.p(s.get(UC_X86_REG_R8),heap)
        heap+=(s.get(UC_X86_REG_RDX)+15)&~15
        assert heap<0x300000
        s.set(UC_X86_REG_RAX,0)
    s.mock(0x221000,alloc)
    s.mock(0x221010,lambda *args:s.set(UC_X86_REG_RAX,0))
    name='IntelSetup' if not badname else 'Setup'
    hdr='GUID='+platform[0x2ca8:0x2cb8].hex()+'&NAME='+name.encode('utf-16be').hex()+'&PATH=7fff0400'
    pairs=[(offset,value)] if bundle is None else bundle
    config=hdr+''.join(f'&OFFSET={o:04x}&WIDTH=0001&VALUE={v:02x}' for o,v in pairs)
    m.mem_write(0x200000,(config+chr(0)).encode('utf-16le'))
    s.set(UC_X86_REG_R8,0x205000)
    parsed=[]
    m.hook_add(UC_HOOK_CODE,lambda *args:parsed.append(s.get(UC_X86_REG_RAX)),None,0x4822,0x4822)
    before=bytearray(default if base_nv is None else base_nv)
    if base_nv is None:
        for o,v in pairs:before[o]=255 if v!=255 else 0
    s.nv['IntelSetup']=bytes(before)
    rc=s.call(0x476c,C,0x200000)
    after=s.nv['IntelSetup']
    if badname:
        assert rc==0x800000000000000e and not parsed and not s.saves
    else:
        assert not rc and parsed==[0] and s.saves==[(values(after),3)],(rc,parsed,s.saves)
        expected=bytearray(before)
        for o,v in pairs:expected[o]=v
        assert after==expected
        if bundle is not None:return bytes(after)
    return [name,hex(offset),hex(value),show(values(before)),show(values(after)),str(parsed),hex(rc),len(s.saves)]
