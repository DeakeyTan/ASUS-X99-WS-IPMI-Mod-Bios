"""Parse the released HII menu via SetupData, pass synthetic selections through real HII/Platform/DXE functions. No Setup renderer, hardware or NVRAM writes."""
from route import *
from tokens22 import entries
from build import u
from multiprocessing import Pool
if not __debug__: raise RuntimeError('Use assertions')
d=next(root.rglob('* FE612B72-*/body.bin')).read_bytes()
tbl,last=entries(platform,0x438e3)
p=u(d,0x64+4*131)
assert u(d,p+28)==3 and u(d,p+10,2)==0x76 and u(d,p+18,2)==17
labels=['SLOT 1 / SLOT 2','SLOT 3 / SLOT 4','SLOT 5']
fields=[]; options=[]
for j in range(3):
 k=0x9f6c+u(d,p+32+j*4)
 a=0x112d4+u(d,k+40,8)
 assert a+int.from_bytes(d[k+48:k+56],'little',signed=True)==0x16e74
 assert u(d,k+8)==0x3b and u(d,k+22,2)==131 and u(d,k+20,2)==6
 assert platform[a:a+2]==b'\x05\x91' and u(platform,a+6,2)==u(d,k+12) and u(platform,a+8,2)==1
 assert u(platform,a+2,2)==u(d,k+60,2) and tbl[u(d,k+60,2)][1]==labels[j]
 assert u(platform,a+4,2)==u(d,k+32,2)==0x4c7
 fields.append(u(platform,a+10,2))
 assert platform[a+17:a+23]==bytes.fromhex('5b06000000ff')
 i=a+23;opts={}
 while platform[i]==9:
  assert platform[i+1]==7 and platform[i+5]==0
  name=tbl[u(platform,i+2,2)][1]
  assert name not in opts
  opts[name]=platform[i+6]
  i+=7
 assert platform[i:i+2]==b'\x29\x02'
 assert list(opts)==(['Auto','x8 / x8','x4x4 / x8','x8 / x4x4','x4x4 / x4x4'] if j!=2 else ['Auto','x4x4'])
 assert opts['Auto']==255 and len(set(opts.values()))==len(opts)
 options.append(opts)
 print(labels[j],hex(fields[-1]),opts,flush=True)
assert fields==[0x537,0x533,0x53b] and values(default)==(255,)*3
def goal(name,sig,order):
 if name=='Auto':return (16,0,0,0) if sig else (8,0,8,0)
 parts=name.split(' / ')
 return sum(((8,0) if parts[idx]=='x8' else (4,4) for idx in order),())
def one(args):
 selections,kind,g,h,links=args
 bundle=[(fields[i],options[i][name]) for i,name in enumerate(selections)]
 nv=route(None,None,bundle=bundle,base_nv=default)
 v=values(nv)
 out=[]
 r=dxe(v,g,h,0,kind=kind,links=links,nv=nv,captured=out)
 assert values(out[0])==v
 rr=dxe(v,g,h,0,kind=kind,links=links,nv=out[0])
 w=((8,0) if selections[2]=='Auto' else (4,4))+goal(selections[1],h,[0,1])+goal(selections[0],g,[1,0])
 assert r==rr and r[2]==r[3]==w and sum(w)==40
 assert r[5]==[j+1 for j,x in enumerate(w) if x]
 assert [r[1][a]&7 for a in ids]==[r[0][-1][j] for j in (2,0,1)]
 return [*selections,'v3' if not kind else 'v4',g,h,links,show(v),show(r[0][-1]),'/'.join(map(str,w)),'pass']
if __name__=='__main__':
 with (root.parent/'matrix22.csv').open('w',newline='') as f,Pool(4) as workers:
  csvout=csv.writer(f)
  csvout.writerow(['SLOT1/2','SLOT3/4','SLOT5','cpu','GPIO21','GPIO6','synthetic_links','saved_IOU012','effective_IOU012','widths_P1_P2_P3','reload'])
  tests=itertools.product(itertools.product(*options),[0,2],[0,1],[0,1],[0,1])
  results=list(workers.imap(one,tests,chunksize=4))
  assert len(results)==800
  csvout.writerows(results)
 print('OK',len(results),flush=True)
