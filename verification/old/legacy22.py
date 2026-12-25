"""Pre-upgrade staging on the OLD BASE20, not migration code in the image."""
from route import *
from multiprocessing import Pool
if not __debug__:raise RuntimeError('asserts required')
def stage(s):
 a,b,c=s
 target=(255 if a==4 else a,255 if b==4 else b,255 if c==1 else c)
 nv=route(None,None,bundle=list(zip(ofs,s)),base_nv=default)
 edits=[(o,v) for o,k,v in zip(ofs,s,target) if k!=v]
 updated=route(None,None,bundle=edits,base_nv=nv) if edits else nv
 assert values(updated)==target
 for g,h in itertools.product(range(2),repeat=2):
  old=dxe(s,g,h,0,kind=0,nv=nv)
  staged=dxe(target,g,h,0,kind=0,nv=updated)
  assert old[1:]==staged[1:] and old[0][-1]==staged[0][-1]
 return (show(s),show(target),len(edits),'pass')
if __name__=='__main__':
 with Pool(4) as p:
  rows=p.map(stage,itertools.product([0,1,2,3,4,255],[0,1,2,3,4,255],[0,1,255]))
 with Path(sys.argv[2]).open('w',newline='') as f:
  c=csv.writer(f);c.writerow(['v20_hex','stage_on_v20_hex','edits','same_policy_all_4_GPIO']);c.writerows(rows)
 print('v2.0 migration options',len(rows),'manual edit needed',sum(x[2]>0 for x in rows))
