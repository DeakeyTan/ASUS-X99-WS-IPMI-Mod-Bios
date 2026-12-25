"""Offline V2.2 resources only, takes the exact BASE20 CAP from build.py."""
from build import *
from tokens22 import entries
BASE20='21f06804f52f073f3398796fca5ee009d63ce65bb1373ec089d3c3b2b1cdbdbe'
regions={'Setup':(0x2ccdd8,0x2cce60,0x2ec428),'Platform':(0x325da8,0x325e68,0x33b638),'AMITSE':(0x6173b0,0x6173c8,0x6ae930)}
def patch(name,payload):
 b=bytearray(payload)
 if name=='AMITSE':
  # Reorder the two 4-byte handles only. The control records stay with the native questions.
  pos=0x17ac58+0x40a4+32
  subst(b,pos,bytes.fromhex('18e6020060e60200d0e50200'),bytes.fromhex('60e6020018e60200d0e50200'))
  return bytes(b)
 n=u(b,0,3)
 pe=bytearray(b[4:n])
 if name=='Setup':
  for off,s,t in [(0x3bcd4,'PCIe Bifurcation (CPU)','PCIe Bifurcation'),(0x3bdce,'Port 1: Slot 5. P2: 3/4. P3: 1/2.'.ljust(36),'4001 | V2.2 | 2026-12-22'),(0x6f460,'BIOS Information','BIOS 4001 | V2.2')]:
   subst(pe,off,s.encode('utf-16le'),t.ljust(len(s)).encode('utf-16le'))
 else:
  req(sha(pe)=='019b300e013a9b587bfbbefebb00ad830f4ffe2e730a99f610dc87b39677d4cc')
  a=0x438e3; tbl,last=entries(pe,a)
  req(last==0x170b)
  names={0x47b:'PCIe Slots',0x4bb:'SLOT 5',0x4bf:'SLOT 3 / SLOT 4',0x4c3:'SLOT 1 / SLOT 2',0x4c7:'Set Auto or split CPU PCIe lanes.'}
  options=['x8 / x8','x4x4 / x8','x8 / x4x4','x4x4 / x4x4']
  def enc(s):return s.encode('utf-16le')+b'\0\0'
  e=a+u(pe,a,3)
  temp=bytearray(pe[a:e-1])
  for k,s in reversed(list(names.items())):
   loc,old=tbl[k];loc-=a
   temp[loc:loc+len(enc(old))]=enc(s)
  temp.extend(b''.join(b'\x14'+enc(s) for s in options)+b'\0')
  req(0<=e-a-len(temp)<=4 and (e-a-len(temp))%2==0,str(e-a-len(temp)))
  temp[-3:-3]=b' \0'*((e-a-len(temp))//2)
  req(len(temp)==e-a)
  pe[a:e]=temp
  tt,kk=entries(pe,a)
  req(kk==last+4 and all(tt[k][1]==names.get(k,v) for k,(_,v) in tbl.items()))
  req([tt[last+i][1].rstrip(' ') for i in range(4)]==options)
  # Preserve question and condition offsets. Each removed 7-byte option
  # becomes a non-interactive, unscoped empty separator after the question.
  for pos,lst,skip in [(0x16e7c,[(0,0x4cc)],1),(0x16eaa,[(3,last),(2,last+1),(1,last+2),(0,last+3)],4),(0x16eed,[(3,last),(1,last+1),(2,last+2),(0,last+3)],4)]:
   start=pos+23
   req(pe[pos:pos+2]==b'\x05\x91' and pe[start-6:start]==bytes.fromhex('5b06000000ff'))
   stop=start+7*(len(lst)+2)+2
   req(pe[stop-9:stop]==bytes.fromhex('090776032000ff2902') and pe[stop-10]==skip)
   data=pe[stop-9:stop-2]+b''.join(pack('<BBHBBB',9,7,label,0,0,val) for val,label in lst)
   data+=bytes.fromhex('2902 0207f713000000')
   req(len(data)==stop-start)
   pe[start:stop]=data
 b[4:n]=pe
 req(len(payload)==len(b))
 return bytes(b)
def generate(src,dest):
 orig=src.read_bytes();req(sha(orig)==BASE20)
 dest.mkdir(exist_ok=False,parents=True)
 buf=bytearray(orig);notes={}
 for name,(base,sec,limit) in regions.items():
  end=base+u(orig,base+20,3)
  req(sec+u(orig,sec,3)==end and u(orig,sec+20,2)==24)
  raw=lzma.decompress(orig[sec+24:end])
  new=patch(name,raw)
  for pb,nice,depth in ([(1,32,512),(0,32,512)] if name=='Platform' else [(2,64,0),(2,32,0),(1,32,512)]):
   comp=lzma.compress(new,format=lzma.FORMAT_ALONE,filters=[dict(id=lzma.FILTER_LZMA1,dict_size=1<<24,nice_len=nice,mf=lzma.MF_BT4,mode=lzma.MODE_NORMAL,depth=depth,pb=pb)])
   comp=comp[:5]+pack('<Q',len(new))+comp[13:]
   stop=sec+24+len(comp); pad=(stop+7)&~7;gap=limit-pad
   if gap==0 or gap>=24:break
  else:raise RuntimeError('No fit '+name+' '+str(gap))
  req(lzma.decompress(comp)==new)
  buf[base:base+24]=header(orig[base:base+24],stop-base)
  put(buf,sec,stop-sec,3);buf[sec+24:stop]=comp
  buf[stop:limit]=b'\xff'*(limit-stop)
  if gap:buf[pad:pad+24]=header(bytes.fromhex('ff'*16+'08aaf000180000f8'),gap)
  notes[name]=[hex(base),hex(stop),gap,pb,nice,depth,sha(new)]
  print(name,notes[name])
 req(len(buf)==len(orig) and buf[:0x280800]==orig[:0x280800] and buf[0xc00800:]==orig[0xc00800:])
 notes.update(base=BASE20,candidate=sha(buf))
 print(sha(buf))
 (dest/'manifest.json').write_text(json.dumps(notes,indent=2)+'\n')
 (dest/'X99WSI.CAP').write_bytes(buf)
if __name__=='__main__':generate(Path(sys.argv[1]),Path(sys.argv[2]))
