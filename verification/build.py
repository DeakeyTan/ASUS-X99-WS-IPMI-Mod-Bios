"""X99-WS/IPMI 4001 offline research builder. Does not access firmware devices or sign anything."""
from pathlib import Path
from hashlib import sha256
from struct import pack,unpack_from,pack_into
import uuid,sys,lzma,json
CAP='69807432f9fb1f77a9ee4cae5accdca465382a2a941035458afe7a8a0693f6e5'
EXPECTED='1be067d5f80b15de30a4598b10f634c5cbfa93eda9375f55f0a76b4ff38331ca'
PATCH=bytes.fromhex('66f7808c30ff0ff81f488d8b49020000ba0c050000ed4189c0ed7518807908017604c64108018039037615a840740ec60104eb0cc6410800c60103eb09c6010380790403760b410fbae0157204c6410403909090909090')
GUID=uuid.UUID('EC87D643-EBA4-4BB5-A1E5-3F3E36B20DA9').bytes_le
RANGES={'IioInit':(0x2b3bb0,0x2b3c28,0x2bcd00,66),'Setup':(0x2ccdd8,0x2cce60,0x2ec428,64),'AMITSE':(0x6173b0,0x6173c8,0x6ae92f,64)}
def sha(b):return sha256(b).hexdigest()
def req(cond,msg='Unexpected structure'):
    if not cond:raise ValueError(msg)
def u(b,o,n=4):return int.from_bytes(b[o:o+n],'little')
def put(b,o,x,n=4):b[o:o+n]=x.to_bytes(n,'little')
def subst(b,o,old,new):
    req(b[o:o+len(old)]==old and len(old)==len(new),hex(o))
    b[o:o+len(old)]=new
def edit(name,raw):
    b=bytearray(raw)
    if name=='IioInit':
        req(sha(b[4:4+103008])==EXPECTED and len(PATCH)==0x57)
        b[4+0x64c0:4+0x6517]=PATCH
    if name=='Setup':
        # Two permanently suppressed references become an empty subtitle and a REF3.
        # Keep the executable, IFR package size, and all subsequent byte offsets fixed.
        old=bytes.fromhex('0a8246020f0f1601170151020000ffff00a32729020a8246020f0fd501db0152020000ffff00ac272902')
        new=bytes.fromhex('0287020000000029020f21d501db0152020000ffff0076000000')+GUID
        subst(b,4+0x2f5d3,old,new)
        for offset,x,y in [(0x3bcd4,'PCI Subsystem Settings','PCIe Bifurcation (CPU)'),(0x3bdce,'PCI, PCI-X and PCI Express Settings.','Port 1: Slot 5. P2: 3/4. P3: 1/2.')]:
            subst(b,4+offset,x.encode('utf-16le'),y.ljust(len(x)).encode('utf-16le'))
    if name=='AMITSE':
        d=b[0x17ac58:]
        req(sha(d)=='fda9bc128a6d291bdd6c0e72b68b737dd025dea1641d28923d9eff1806f7bbe9')
        page=lambda i:u(d,0x64+4*i)
        control=lambda p,i:0x9f6c+u(d,page(p)+32+4*i)
        req(page(131)==0x40a4 and u(d,page(131)+10,2)==0x76)
        blank,ref=control(17,16),control(17,17)
        req(blank==0x9f6c+0x10208 and ref==blank+64)
        req(u(d,ref+12)==0x252 and u(d,ref+24,2)==54)
        put(d,blank+12,0)
        put(d,blank+20,8,2)
        put(d,blank+24,0xffff,2)
        put(d,blank+32,0)
        put(d,blank+40,0x91ff,8)
        put(d,blank+48,0,8)
        put(d,blank+60,2)
        put(d,ref+24,131,2)
        put(d,ref+40,0x9208,8)
        put(d,ref+48,0,8)
        # Original IIO0 OneOf controls, original VarStore and conditions.
        q=[control(131,i) for i in [2,3,1]]
        req([u(d,i+12) for i in q]==[0x240,0x241,0x23f])
        put(d,page(131)+18,17,2)
        put(d,page(131)+28,3)
        for i,k in enumerate(q):put(d,page(131)+32+i*4,k-0x9f6c)
        req(d[page(6):page(7)]==raw[0x17ac58+page(6):0x17ac58+page(7)])
        b[0x17ac58:]=d
    req(len(b)==len(raw))
    return bytes(b)
def header(h,size):
    h=bytearray(h)
    req(len(h)==24 and h[17]==0xaa and h[19]==0 and h[23]==0xf8)
    put(h,20,size,3)
    h[16]=0
    h[16]=(-sum(h[:16]+h[18:23]))&255
    return h
def build(src,out):
    data=src.read_bytes()
    req(sha(data)==CAP,'Exact stock X99-WS/IPMI 4001 .CAP required')
    req(out.resolve()!=src.resolve())
    out.mkdir(parents=True,exist_ok=False)
    buf=bytearray(data); notes={}
    for name,(start,section,end,nice) in RANGES.items():
        req(u(data,start+20,3)==end-start and u(data,section,3)==end-section)
        req(data[section+3]==2 and u(data,section+20,2)==24)
        old=lzma.decompress(data[section+24:end])
        new=edit(name,old)
        limit=(end+7)&~7
        for n in [nice,56,48,60,72,32,96,128,273,80]:
            comp=lzma.compress(new,format=lzma.FORMAT_ALONE,filters=[dict(id=lzma.FILTER_LZMA1,dict_size=1<<24,nice_len=n,mf=lzma.MF_BT4,mode=lzma.MODE_NORMAL)])
            comp=comp[:5]+pack('<Q',len(new))+comp[13:]
            stop=section+24+len(comp)
            pad=(stop+7)&~7
            gap=limit-pad
            if gap==0 or gap>=24:break
        else:raise ValueError('No in-place fit. No output image produced.')
        req(lzma.decompress(comp)==new)
        req(data[end:limit]==b'\xff'*(limit-end))
        buf[start:start+24]=header(data[start:start+24],stop-start)
        put(buf,section,stop-section,3)
        buf[section+24:stop]=comp
        buf[stop:limit]=b'\xff'*(limit-stop)
        if gap:buf[pad:pad+24]=header(bytes.fromhex('ff'*16+'08aaf000180000f8'),gap)
        req(lzma.decompress(buf[section+24:stop])==new and len(buf)==len(data))
        notes[name]=dict(start=hex(start),end=hex(stop),pad=gap,nice=n,payload_old=sha(old),payload_new=sha(new),changed=sum(a!=b for a,b in zip(old,new)))
    req(buf[:0x280800]==data[:0x280800] and buf[0xc00800:]==data[0xc00800:])
    # Keep a local analysis copy. The vendor signature does not authenticate the modified data.
    notes.update(stock_sha256=sha(data),offline_sha256=sha(buf))
    (out/'candidate.offline').write_bytes(buf)
    (out/'manifest.json').write_text(json.dumps(notes,indent=2)+'\n')
    print(json.dumps(notes,indent=2))
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('python build.py path/to/stock.CAP fresh-output-directory')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
