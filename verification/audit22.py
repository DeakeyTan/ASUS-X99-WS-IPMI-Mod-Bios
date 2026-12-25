from make22 import *
if not __debug__:raise RuntimeError('asserts required')
base,candidate=map(Path,sys.argv[1:3])
old=base.read_bytes();new=candidate.read_bytes()
assert sha(old)==BASE20 and len(old)==len(new)==16779264
assert sha(new)=='ff97a31c808132d09dcdcdb55e2a40b4569ead9de03337342e735b0b3d1a0bdf'
def index(path):
 t={};pad={}
 for line in Path(str(path)+'.report.txt').read_text().splitlines():
  p=[x.strip() for x in line.split('|')]
  if p[0]!='File':continue
  k=int(p[2],16);n=int(p[3],16)
  if p[1]=='Pad':pad[k]=n;continue
  assert k not in t
  t[k]=(p[5],n)
 return t,pad
f,_=index(base);g,pads=index(candidate)
assert len(g)==606 and {a:b[0] for a,b in f.items()}=={a:b[0] for a,b in g.items()}
changed=[a for a in f if old[a:a+f[a][1]]!=new[a:a+g[a][1]]]
assert changed==[x[0] for x in regions.values()]
assert (base.parent/'log').read_bytes()==(candidate.parent/'log').read_bytes()
def peek(path,pat):
 c=list(Path(str(path)+'.dump').rglob(pat+'/body.bin'))
 assert len(c)==1
 return c[0].read_bytes()
def pe(path,name):return peek(path,'* '+name+'/*/* PE32 image section')
s=0
for name,(a,b,c) in regions.items():
 assert old[s:a]==new[s:a] and old[a+24:b]==new[a+24:b]
 end=a+g[a][1];pad=(end+7)&~7
 assert end==a+u(new,a+20,3)==b+u(new,b,3) and pads[pad]==c-pad
 assert new[end:pad]==b'\xff'*(pad-end) and new[pad+24:c]==b'\xff'*(c-pad-24)
 for loc in [a,pad]:
  h=new[loc:loc+24]
  assert sum(h[:17]+h[18:23])%256==0 and h[17]==0xaa and h[23]==0xf8
 assert u(new,pad+20,3)==c-pad
 raw=lzma.decompress(new[b+24:end])
 before=lzma.decompress(old[b+24:a+f[a][1]])
 assert len(raw)==len(before)
 if name=='AMITSE':
  assert [i for i,(x,y) in enumerate(zip(before,raw)) if x!=y]==[0x17ac58+0x40a4+32,0x17ac58+0x40a4+36]
 else:
  q=pe(candidate,name);prior=pe(base,name)
  assert raw[4:4+len(q)]==q and before[4:4+len(prior)]==prior and raw[4+len(q):]==before[4+len(q):]
  if name=='Setup':
   assert all(0x3bcd4<=i<0x3bcd4+44 or 0x3bdce<=i<0x3bdce+72 or 0x6f460<=i<0x6f480 for i,(x,y) in enumerate(zip(prior,q)) if x!=y)
   assert u(q,0x2f5dc+13,2)==0x76 and q[0x2f5ed:0x2f5fd]==GUID
  else:
   assert all(0x16e93<=i<0x16eaa or 0x16ec1<=i<0x16eed or 0x16f04<=i<0x16f30 or 0x438e3<=i<0x8a51e for i,(x,y) in enumerate(zip(prior,q)) if x!=y)
   strings,last=entries(q,0x438e3); prev,prevlast=entries(prior,0x438e3)
   assert last==prevlast+4
   assert [k for k in prev if prev[k][1]!=strings[k][1]]==[0x47b,0x4bb,0x4bf,0x4c3,0x4c7]
   p=0x112d8;depth=0
   while p<0x438e3:
    sz=q[p+1]&127;assert sz>=2
    depth+=(q[p+1]>>7)-(q[p]==0x29)
    p+=sz
    assert depth>0 or (depth==0 and p==0x438e3)
   assert depth==0
 s=c
assert old[s:]==new[s:] and pe(base,'IioInit')==pe(candidate,'IioInit')
for path in (base,candidate):
 c=list(Path(str(path)+'.dump').rglob('* IntelSetup/body.bin'))
 assert len(c)==2 and set(sha(j.read_bytes()) for j in c)=={'73de30cdf59929f810a72a6c8d9af186cf62bc4e04ec631337bfb33435f89118'}
r=dict(size=len(new),sha256=sha(new),baseline_sha256=sha(old),nonpad_files=len(g),unchanged_files=len(g)-len(changed),changes_vs_v20=list(regions),all_executable_code_unchanged_vs_v20=True,all_nonpad_addresses_unchanged=True,ifr_balanced=True,unchanged_setup_defaults=True,unchanged_capsule_header=True,same_uefiextract_messages=True,hardware_verified=False,new_vendor_signature=False)
print(json.dumps(r,indent=2))
