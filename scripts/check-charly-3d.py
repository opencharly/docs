#!/usr/bin/env python3
"""Checks Charly's 3D model: every limb is one closed solid, and no part runs through another in any drawing.

    python3 scripts/check-charly-3d.py [animation ...]     # needs what build-charly-3d.py needs
    python3 scripts/check-charly-3d.py --self-test         # proves that the check can fail

It poses the model with the generator's own functions, on every held drawing of every animation, and measures each
pair of parts: hands, forearms, feet, legs, wings, antennae, head, body, props and the floor. Two parts may share
space only at the joint where they are attached: a wing by its root, a limb by its first bone. Exit code 1 on a
finding."""
import importlib.util, sys
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
spec = importlib.util.spec_from_file_location('build', Path(__file__).with_name('build-charly-3d.py')); build = importlib.util.module_from_spec(spec); spec.loader.exec_module(build)
globals().update({k: v for k, v in vars(build).items() if not k.startswith('__') and k != 'main'})

AM = mesh(arm, V(.12, AY-.18, -.1), V(1.22, AY+.27, .1), .015); LM = mesh(leg, V(.04, -.03, -.12), V(.36, .52, .24), .02); AW, LW = arm_w(AM[0]), leg_w(LM[0])
names = ['Arm', 'Forearm', 'Hand', 'Thumb1', 'Thumb2', 'FingerA1', 'FingerA2', 'FingerB1', 'FingerB2', 'FingerC1', 'FingerC2']; LN = ['Leg', 'Shin', 'Foot', 'Toe']; AJ = ['Antenna', 'AntennaMid', 'AntennaTip']
wv = {s: np.vstack([q[0] for q in wing(m)]) for s, m in (('R', -1), ('L', 1))}; ANTM = {s: antenna(ANT[s]) for s in 'RL'}
BODY = body(); bv, bn = np.vstack([b[0] for b in BODY]), np.vstack([b[1] for b in BODY]); bT = cKDTree(bv)
hm, fm = AW[:, 2:].sum(1) > .5, AW[:, 1] > .5
LOOSE = {'Marks', 'MarksViolet', 'Speed', 'Steam', 'Bubbles', 'Hearts', 'Notes', 'Tears', 'Sunglasses', 'CapeA'}      # drawn in the air or worn on a surface

def fk(P):
    W={}
    for n,p,x in J:
        R=P.get(n,I); t=x-(POS[p] if p else 0)+P.get(n+'T',0)
        W[n]=(R,t) if p is None else (W[p][0]*R, W[p][0].apply(t)+W[p][1])
    return W
def volume(parts,h=.014):                      # true signed distance of a prop, from a voxel fill of its closed parts
    P_=[p for p in parts if not p[4] and len(p[2])>60 or p[4]=='x']; allv=np.vstack([p[0] for p in P_]); lo=allv.min(0)-.12; n=np.ceil((allv.max(0)+.12-lo)/h).astype(int)
    occ=np.zeros(n,bool); gx=lo[0]+(np.arange(n[0])+.5037)*h; gy=lo[1]+(np.arange(n[1])+.4961)*h; gz=lo[2]+np.arange(n[2])*h
    for p in P_:
        tr=p[0][p[2]]; cnt=np.zeros((n[0],n[1],n[2]+1),np.int16)
        for a,b,c in tr:
            d=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
            if abs(d)<1e-12: continue
            x0,x1=np.searchsorted(gx,[min(a[0],b[0],c[0]),max(a[0],b[0],c[0])]);y0,y1=np.searchsorted(gy,[min(a[1],b[1],c[1]),max(a[1],b[1],c[1])])
            if x0>=x1 or y0>=y1: continue
            X,Y=np.meshgrid(gx[x0:x1],gy[y0:y1],indexing='ij'); u=((X-a[0])*(c[1]-a[1])-(c[0]-a[0])*(Y-a[1]))/d; w=((b[0]-a[0])*(Y-a[1])-(X-a[0])*(b[1]-a[1]))/d; m=(u>=0)&(w>=0)&(u+w<=1)
            if m.any(): i,j=np.nonzero(m); z=(a[2]+u*(b[2]-a[2])+w*(c[2]-a[2]))[m]; k=np.clip(np.ceil((z-lo[2])/h).astype(int),0,n[2]); np.add.at(cnt,(i+x0,j+y0,k),1 if d<0 else -1)
        occ|=np.cumsum(cnt,2)[:,:,:-1]!=0
    sd=distance_transform_edt(~occ)*h-distance_transform_edt(occ)*h; return lambda p: map_coordinates(sd,((p-lo)/h).T,order=1,mode='nearest')
PM = {n: (np.vstack([p[0] for p in parts if not p[4]]), None) for n, (_, _, parts) in PROP.items() if parts and n not in LOOSE}
VOL = {n: volume(PROP[n][2]) for n in PM}
def plane(T,vv,nn,p):
    d,i=T.query(p); s=((p-vv[i])*nn[i]).sum(-1); return np.where(s<0,-d,d)
def fkp(P):
    W=fk(P)
    for n in PROP:
        if '@'+n in P:
            c,R,sc=P['@'+n]; j=PAR['Prop'+n]; A,o=W[j][:2]; W['Prop'+n]=(A*R,A.apply(c-POS[j])+o,sc)
    return W
def skin(W,s,M,WW,nm): X=M[0]*([1,1,1] if s=='L' else [-1,1,1]); return sum(WW[:,[k]]*(W[j+s][0].apply(X-POS[j+s])+W[j+s][1]) for k,j in enumerate(nm))
def solid_test(name,v,t):
    _,i=np.unique(np.round(v,5),axis=0,return_inverse=True); i=i.ravel(); t=i[t]; t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])]
    e=np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); k=e[:,0]*10**7+e[:,1]; kr=e[:,1]*10**7+e[:,0]; open_=np.setdiff1d(k,kr).size; dup=k.size-np.unique(k).size
    n=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(i.max()+1,)*2))[0]-(i.max()+1-np.unique(t).size)
    vv=np.zeros((i.max()+1,3)); vv[i]=v; vol=np.einsum('ij,ij->i',vv[t[:,0]],np.cross(vv[t[:,1]],vv[t[:,2]])).sum()/6
    ok=bool(open_==0 and dup==0 and n==1 and vol>0); print(f'  {name:22} open edges {open_}  doubled edges {dup}  pieces {n}', 'ok' if ok else 'NOT ONE CLOSED SOLID'); return ok
def kd(p,v,n): return plane(cKDTree(v),v,n,p)
def every(clips):
    tot=0; found=0
    for nm,fn,d,keys in clips:
        D={}
        for f in range(keys):
            tot+=1; P=fn(f/keys); W=fkp(P); hR,ht=W['Head']; bR,bt=W['Chest']; pR,pt=W['Hips']; inB=lambda p:bR.inv().apply(p-bt)+POS['Chest']; inP=lambda p:pR.inv().apply(p-pt)+POS['Hips']; inH=lambda p:hR.inv().apply(p-ht)+POS['Head']
            def ad(k,v): D[k]=min(D.get(k,9),float(v))
            A={s:skin(W,s,AM,AW,names) for s in 'RL'}; L={s:skin(W,s,LM,LW,LN) for s in 'RL'}
            def nr(M,WW,nm_,s): X=M[1]*([1,1,1] if s=='L' else [-1,1,1]); return sum(WW[:,[k]]*W[j+s][0].apply(X) for k,j in enumerate(nm_))
            An={s:nr(AM,AW,names,s) for s in 'RL'}; Ln={s:nr(LM,LW,LN,s) for s in 'RL'}
            T={s:sum(ANTM[s][5][:,[k]]*(W[j+s][0].apply(ANTM[s][0]-POS[j+s])+W[j+s][1]) for k,j in enumerate(AJ)) for s in 'RL' if '-Antenna'+s not in P}
            G={s:W['Wing'+s][0].apply(wv[s]-POS['Wing'+s])+W['Wing'+s][1] for s in 'RL'}; wg=np.vstack(list(G.values())); ad('wings/head',head(inH(wg)).min()); ad('wings/body',plane(bT,bv,bn,inB(wg)).min()+.055)
            for s in 'RL':
                ad('hand/body',plane(bT,bv,bn,inB(A[s][hm])).min()); ad('forearm/body',plane(bT,bv,bn,inB(A[s][fm])).min()); ad('arm/head',head(inH(A[s])).min()); ad('foot/body',plane(bT,bv,bn,inP(L[s][LW[:,2:].sum(1)>.6])).min())
                ad('hand/wing',cKDTree(A[s][hm|fm]).query(wg)[0].min()-.0); ad('foot/floor',L[s][:,1].min()+.004)
                ad('hand/leg',min(kd(A[s][hm],L[q],Ln[q]).min() for q in 'RL'))
                if s in T:
                    ad('antenna/head',head(inH(T[s][ANTM[s][5][:,1:].sum(1)>.35])).min())
                    ad('antenna/arm',min(cKDTree(A[q]).query(T[s])[0].min() for q in 'RL')); ad('antenna/wing',cKDTree(wg).query(T[s])[0].min())
            if len(T)==2: ad('antenna/antenna',cKDTree(T['R']).query(T['L'])[0].min())
            near=lambda p,o: p[((p>o.min(0)-.05)&(p<o.max(0)+.05)).all(1)]
            q=near(A['R'][hm|fm],A['L']); 
            if len(q): ad('hand/hand',kd(q,A['L'],An['L']).min())
            ad('foot/foot',kd(L['R'],L['L'],Ln['L']).min())
            for n in PM:
                if '@'+n not in P: continue
                R,o,sc=W['Prop'+n]; into=lambda p: VOL[n](R.inv().apply(p-o)/max(sc,.01))*sc; v=R.apply(PM[n][0]*sc)+o
                for s in 'RL':
                    ad(n+'/hand',into(A[s][hm]).min()); ad(n+'/forearm',into(A[s][fm]).min())
                    if s in T: ad(n+'/antenna',into(T[s]).min())
                    if n!='Cushion': ad(n+'/leg',into(L[s]).min())
                ad(n+'/wing',into(wg).min())
                if PAR['Prop'+n]!='Head': ad(n+'/head',head(inH(v)).min())
                if n!='Cushion': ad(n+'/body',plane(bT,bv,bn,inB(v)).min()); ad(n+'/floor',v[:,1].min()+.012)
        bad={k:round(v,3) for k,v in D.items() if v<0}; found+=bool(bad); print(f'  {nm:14}',bad or 'clean')
    print('drawings checked:',tot); return found

def solids():
    h = mesh(head, V(-.6, 1.05, -.5), V(.6, 2, .55), .03); off = np.cumsum([0]+[len(x[0]) for x in BODY[:-1]])
    parts = [('arm, hand and fingers', AM[0], AM[2]), ('leg and foot', LM[0], LM[2])]+[('antenna '+s, ANTM[s][0], ANTM[s][4]) for s in 'RL']+[('head', h[0], h[2]), ('body', bv, np.vstack([x[2]+k for x, k in zip(BODY, off)]))]
    return sum(not solid_test(*p) for p in parts)
def self_test():
    """Each fault is one this check has to catch; a fault it calls clean fails the test."""
    idle_ = next(c for c in CLIPS if c[0] == 'idle'); read_ = next(c for c in CLIPS if c[0] == 'read')
    def bad(fn, change):
        def g(t): P = fn(t); change(P); return P
        return g
    faults = [('a wing tipped into the back', idle_, lambda P: P.update(WingR=eu(x=60))), ('a hand pushed into the belly', idle_, lambda P: P.update(ForearmL=eu(y=-60)*P['ForearmL'])),
              ('a foot through the floor', idle_, lambda P: P.update(RootT=V(0, -.05, 0))), ('a book inside the body', read_, lambda P: P.update({'@Book': (V(0, .72, .30), I, 1.)}))]
    missed = 0
    for what, (n, fn, d, k), change in faults: print(what); missed += not every([(n, bad(fn, change), d, 2)])
    print('a leg with a hole'); missed += solid_test('leg and foot', LM[0], LM[2][1:])
    print('self-test:', 'every fault is found' if not missed else f'{missed} faults were missed'); return missed
if __name__ == '__main__':
    if '--self-test' in sys.argv: sys.exit(bool(self_test()))
    wanted = sys.argv[1:]; clips = [c for c in CLIPS[:-1] if not wanted or c[0] in wanted]        # the last clip is the rest pose
    if wanted and len(clips) != len(set(wanted)): sys.exit(f'unknown animation in {wanted}')
    print('solids'); n = solids(); print('animations'); n += every(clips); print('findings:', n); sys.exit(bool(n))
