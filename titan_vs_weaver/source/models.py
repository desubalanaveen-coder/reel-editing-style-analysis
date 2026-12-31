"""Sculpts the two original fighters as signed-distance fields, then meshes and skins them."""
import numpy as np, os
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
V=lambda *a:np.array(a,float)

def cone(P,a,b,r1,r2):
    a,b=np.asarray(a,float),np.asarray(b,float); ab=b-a; t=np.clip(((P-a)@ab)/(ab@ab),0,1)
    return np.linalg.norm(P-(a+t[:,None]*ab),axis=1)-(r1+(r2-r1)*t)
def ell(P,c,r):
    r=np.asarray(r,float); q=(P-np.asarray(c))/r; k=np.linalg.norm(q,axis=1); k2=np.linalg.norm(q/r,axis=1)+1e-9
    return k*(k-1)/k2
def box(P,c,h,r=.04,R=None):
    q=P-np.asarray(c)
    if R is not None:q=q@R
    q=np.abs(q)-np.asarray(h)+r
    return np.linalg.norm(np.maximum(q,0),axis=1)+np.minimum(q.max(1),0)-r
def smin(a,b,k):
    h=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*k*.25
def rx(a):c,s=np.cos(a),np.sin(a);return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def ry(a):c,s=np.cos(a),np.sin(a);return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rz(a):c,s=np.cos(a),np.sin(a);return np.array([[c,-s,0],[s,c,0],[0,0,1]])

BONES=['pelvis','chest','head','jaw','uaL','faL','uaR','faR','thL','shL','ftL','thR','shR','ftR']
def skeleton(kind):
    if kind=='titan':
        j=dict(pel=V(0,1.5,0),wai=V(0,1.95,0),nek=V(0,2.95,.22),hed=V(0,3.5,.5),jaw=V(0,2.98,.42),chin=V(0,2.8,.85),
          sh=V(1.0,2.72,.02),el=V(1.72,2.0,-.02),ha=V(2.42,1.25,.12),hp=V(.42,1.45,0),kn=V(.55,.82,.12),an=V(.6,.2,-.05),to=V(.66,.1,.5))
    else:
        j=dict(pel=V(0,1.0,0),wai=V(0,1.12,0),nek=V(0,1.56,0),hed=V(0,1.86,.02),jaw=V(0,1.6,.05),chin=V(0,1.57,.12),
          sh=V(.19,1.47,0),el=V(.42,1.24,-.01),ha=V(.66,1.0,.03),hp=V(.1,.96,0),kn=V(.12,.52,.02),an=V(.12,.09,-.02),to=V(.13,.03,.16))
    m=lambda p:p*V(-1,1,1)
    b={'pelvis':(j['pel'],j['wai']),'chest':(j['wai'],j['nek']),'head':(j['nek'],j['hed']),'jaw':(j['jaw'],j['chin'])}
    for s,f in (('L',lambda p:p),('R',m)):
        b['ua'+s]=(f(j['sh']),f(j['el']));b['fa'+s]=(f(j['el']),f(j['ha']))
        b['th'+s]=(f(j['hp']),f(j['kn']));b['sh'+s]=(f(j['kn']),f(j['an']));b['ft'+s]=(f(j['an']),f(j['to']))
    return b

rng=np.random.default_rng(5)
def mesh(f,lo,hi,h,bones,sk,mat,cloth=None,plates=None,sharp=6):
    lo,hi=V(*lo),V(*hi); n=np.ceil((hi-lo)/h).astype(int)+1
    g=np.stack(np.meshgrid(*[lo[i]+h*np.arange(n[i]) for i in range(3)],indexing='ij'),-1).reshape(-1,3)
    d=np.concatenate([f(g[i:i+400000]) for i in range(0,len(g),400000)])
    if plates:
        cell,depth=plates; near=np.abs(d)<.16
        vol=np.prod(hi-lo); pts=rng.uniform(lo-.2,hi+.2,(int(vol/cell**3),3)); T=cKDTree(pts)
        w=g[near]+.05*np.sin(g[near][:,[1,2,0]]*9)
        q,_=T.query(w,3); e=q[:,1]-q[:,0]; tilt=(q[:,0]/cell-.45)*.10
        d[near]+=depth*np.exp(-(e/.055)**2)+tilt*depth*6*.35
    v,fc,nr,_=marching_cubes(d.reshape(n),0,spacing=(h,)*3); v=v+lo; nr=-nr if False else nr
    crack=np.zeros(len(v))
    if plates:
        w=v+.05*np.sin(v[:,[1,2,0]]*9); q,_=T.query(w,2); crack=np.exp(-((q[:,1]-q[:,0])/.05)**2)
    W=np.zeros((len(v),len(BONES)))
    for b in bones:
        a,c=sk[b]; W[:,BONES.index(b)]=1/(np.maximum(cone(v,a,c,0,0),.01)**sharp)
    W/=W.sum(1,keepdims=True); idx=np.argsort(-W,1)[:,:4]; w4=np.take_along_axis(W,idx,1); w4/=w4.sum(1,keepdims=True)
    M=mat(v) if callable(mat) else np.full(len(v),float(mat)); C=cloth(v) if cloth else np.zeros(len(v))
    vb=np.concatenate([v,nr,idx,w4,M[:,None],crack[:,None],C[:,None]],1).astype('f4')
    # outward normals
    e=1e-3; k=rng.integers(0,len(v),200); s=np.sign(np.mean(f(v[k]+nr[k]*.05)-f(v[k]-nr[k]*.05))); vb[:,3:6]*=s
    return vb,fc.astype('i4')
def join(ps):
    o=0;vs=[];fs=[]
    for v,f in ps:vs.append(v);fs.append(f+o);o+=len(v)
    return np.concatenate(vs),np.concatenate(fs)

def titan(h=.026):
    sk=skeleton('titan'); mir=lambda P:np.stack([np.abs(P[:,0]),P[:,1],P[:,2]],1)
    def body(P):
        Q=mir(P); g=lambda b,r1,r2:cone(Q,*sk[b],r1,r2)
        d=ell(P,(0,2.45,-.02),(.98,.66,.62))
        d=smin(d,ell(Q,(.42,2.6,.34),(.5,.36,.34)),.12)              # chest slabs
        d=smin(d,cone(P,(0,2.1,.05),(0,1.5,0),.56,.5),.3)
        d=smin(d,box(Q,(.2,2.02,.47),(.19,.12,.1),.05),.06); d=smin(d,box(Q,(.18,1.74,.44),(.17,.11,.1),.05),.06)
        d=smin(d,ell(Q,(1.02,2.85,-.02),(.5,.42,.46)),.12)           # shoulder boulders
        d=smin(d,g('uaL',.33,.27),.12)
        d=smin(d,cone(Q,sk['uaL'][1],(2.2,1.49,.09),.27,.44),.1)       # oversized forearms
        d=smin(d,box(Q,(2.44,1.22,.12),(.34,.3,.33),.13,rz(-.75)),.07) # fists
        for k in range(4):
            c=V(2.62,1.03,.12)+V(0,0,-.24+.16*k); d=smin(d,ell(Q,c+V(-.02,.02,0),(.13,.12,.085)),.03)
        d=smin(d,g('thL',.44,.33),.2); d=smin(d,g('shL',.31,.3),.1); d=smin(d,box(Q,(.64,.14,.16),(.29,.16,.44),.1),.1)
        d=smin(d,cone(P,(0,2.8,.05),(0,3.1,.3),.42,.3),.15)
        return d
    B=[b for b in BONES if b not in('jaw','head')]
    ps=[mesh(body,(-3,-.1,-1.1),(3,3.6,1.1),h,B,sk,0,plates=(.36,.055))]
    # hexagonal basalt columns growing out of the back and forearms
    def hexp(P,a,b,r):
        a,b=V(*a),V(*b); u=(b-a);L=np.linalg.norm(u);u/=L; x=np.cross(u,(0,0,1.) if abs(u[2])<.9 else (1.,0,0));x/=np.linalg.norm(x);y=np.cross(u,x)
        q=P-a; t=q@u; X=np.abs(q@x);Y=np.abs(q@y); hx=np.maximum(X*.866+Y*.5,Y)-r
        return np.maximum(hx,np.abs(t-L/2)-L/2-.12*(q@x))
    cols=[((.0,2.5,-.3),(.0,3.55,-1.0),.17),((.33,2.5,-.3),(.42,3.75,-.85),.15),((.66,2.6,-.25),(.85,3.6,-.72),.16),((.98,2.8,-.2),(1.3,3.6,-.52),.13),
          ((.2,2.2,-.35),(.25,2.9,-1.05),.14),((.55,2.2,-.35),(.72,2.95,-.98),.13),((1.2,2.9,.0),(1.55,3.42,-.1),.12)]
    fc=[((1.95,1.8,-.1),(2.0,2.12,-.7),.1),((2.12,1.62,-.1),(2.25,1.9,-.68),.11)]
    def back(P):
        Q=mir(P); return np.min([hexp(Q,*c) for c in cols],0)
    ps.append(mesh(back,(-1.9,2,-1.4),(1.9,4,.2),h,['chest'],sk,.5))
    ps.append(mesh(lambda P:np.min([hexp(mir(P),*c) for c in fc],0),(-2.6,1.4,-1),(2.6,2.4,.1),h,['faL','faR'],sk,.5))
    # head: wedge skull, heavy brow, split crown
    def head(P):
        Q=mir(P); d=ell(P,(0,3.2,.46),(.3,.32,.34)); d=smin(d,box(P,(0,3.27,.7),(.27,.06,.13),.03,rx(.25)),.04)
        d=smin(d,box(Q,(.19,3.07,.66),(.1,.1,.14),.03,rz(.3)),.05); d=smin(d,box(P,(0,3.1,.79),(.06,.12,.06),.02,rx(-.25)),.04)
        for a,b,r in(((.12,3.4,.4),(.2,3.85,.12),.1),((.24,3.3,.35),(.46,3.66,.0),.08),((0,3.42,.45),(0,3.78,.3),.08)):d=smin(d,cone(Q,a,b,r,.012),.03)
        eye=ell(Q,(.135,3.165,.8),(.085,.05,.1)); d=np.maximum(d,-eye)
        return np.maximum(d,-box(P,(0,2.9,.75),(.2,.075,.2),.02))
    ps.append(mesh(head,(-.8,2.6,-.2),(.8,4,1.15),.013,['head'],sk,lambda v:np.where(((np.abs(np.abs(v[:,0])-.135)<.095)&(np.abs(v[:,1]-3.165)<.052)&(v[:,2]>.6)&(v[:,2]<.8)),4.,np.where((v[:,1]<3.0)&(v[:,2]>.5)&(np.abs(v[:,0])<.19),4.5,.2)),plates=(.2,.018)))
    def jaw(P):
        Q=mir(P); d=box(P,(0,2.82,.66),(.25,.09,.2),.05); d=smin(d,box(P,(0,2.8,.86),(.13,.1,.06),.03),.05)
        for x in(.06,.17):d=smin(d,cone(Q,(x,2.88,.82-.3*x),(x,2.99,.84-.3*x),.035,.01),.02)
        return d
    ps.append(mesh(jaw,(-.5,2.5,.2),(.5,3.2,1.1),.013,['jaw'],sk,.2,plates=(.2,.015)))
    return join(ps)

def weaver(h=.009):
    sk=skeleton('weaver'); mir=lambda P:np.stack([np.abs(P[:,0]),P[:,1],P[:,2]],1); ps=[]
    def torso(P):
        Q=mir(P); d=ell(P,(0,1.36,0),(.17,.2,.105)); d=smin(d,cone(P,(0,1.24,0),(0,1.02,0),.095,.12),.08)
        d=smin(d,cone(Q,*sk['uaL'],.062,.05),.05); d=smin(d,cone(P,(0,1.5,0),(0,1.62,.01),.05,.045),.04); return d
    ps.append(mesh(torso,(-.6,.85,-.25),(.6,1.7,.25),h,['pelvis','chest','uaL','uaR'],sk,1))
    legs=lambda P:np.minimum(cone(mir(P),*sk['thL'],.085,.055),np.minimum(cone(mir(P),*sk['shL'],.055,.04),cone(mir(P),*sk['ftL'],.04,.025)))
    ps.append(mesh(legs,(-.3,-.05,-.2),(.3,1.1,.25),h,['thL','shL','ftL','thR','shR','ftR'],sk,1.2))
    def skirt(r0,r1,y0,y1,fold,slit):
        def f(P):
            t=np.clip((y0-P[:,1])/(y0-y1),0,1); a=np.arctan2(P[:,0],P[:,2]); R=r0+(r1-r0)*t**1.25+fold*t*np.sin(a*11+2*t)+.012*t*np.sin(a*23)
            rr=np.hypot(P[:,0],P[:,2]*1.12); d=np.abs(rr-R)*.75-.007
            d=np.maximum(d,np.maximum(P[:,1]-y0,y1+.06*np.sin(a*3)-P[:,1]))
            return np.maximum(d,slit*t-np.abs(a)*rr) if slit else d
        return f
    hemm=lambda y1:lambda v:np.where(v[:,1]<y1+.05+.06*np.sin(np.arctan2(v[:,0],v[:,2])*3),3.,1.)
    B=['pelvis','thL','thR']
    ps.append(mesh(skirt(.115,.46,1.1,.1,.03,.16),(-.62,0,-.62),(.62,1.15,.62),h,B,sk,hemm(.1),cloth=lambda v:np.clip((1.05-v[:,1])/1,0,1),sharp=2))
    ps.append(mesh(skirt(.125,.27,1.14,.66,.018,.1),(-.4,.5,-.4),(.4,1.2,.4),h,B,sk,lambda v:np.where(v[:,1]<.74+.05*np.sin(np.arctan2(v[:,0],v[:,2])*3),3.,2.2),cloth=lambda v:np.clip((1.05-v[:,1])/1,0,1)*.8,sharp=2))
    # sleeves: long bells
    a,b=sk['faL']; u=(b-a)/np.linalg.norm(b-a)
    def slv(P):
        Q=mir(P)-a; t=np.clip((Q@u)/.4,-.2,1.15); ax=Q-(Q@u)[:,None]*u; ax=ax*V(1,1,1); rr=np.linalg.norm(ax+V(0,.05,0)*np.clip(t,0,1)[:,None],axis=1)
        d=np.abs(rr-(.055+.11*np.clip(t,0,1)**1.5))*.8-.006; return np.maximum(d,np.maximum(-(Q@u)-.03,(Q@u)-.36-.25*np.maximum(-ax[:,1],0)))
    ps.append(mesh(slv,(-.95,.65,-.3),(.95,1.4,.3),h,['faL','faR'],sk,lambda v:np.where((mir(v)-a)@u>.335,3.,1.),cloth=lambda v:np.clip(((mir(v)-a)@u)/.4,0,1)*.35))
    def hand(P):
        Q=mir(P); d=cone(Q,*sk['faL'],.04,.026); d=smin(d,ell(Q,b+u*.03,(.04,.04,.028)),.02)
        for k in range(4):d=smin(d,cone(Q,b+u*.05+V(0,0,-.03+.02*k),b+u*(.135-.008*abs(k-1.5))+V(0,0,-.045+.03*k),.0105,.007),.01)
        return smin(d,cone(Q,b+u*.01+V(0,0,.03),b+u*.06+V(0,.0,.08),.012,.008),.012)
    ps.append(mesh(hand,(-.85,.8,-.12),(.85,1.3,.18),.006,['faL','faR'],sk,2))
    # shoulder mantle and collar
    def mantle(P):
        Q=mir(P); d=np.abs(ell(Q,(.17,1.47,0),(.17,.1,.15)))-.008; d=np.maximum(d,1.44-.25*Q[:,0]-P[:,1]+.02)
        c=np.abs(np.hypot(P[:,0],P[:,2]+.01)-(.075+.35*(P[:,1]-1.5)))*.8-.006; c=np.maximum(c,np.maximum(1.5-P[:,1],P[:,1]-1.66-.35*np.maximum(-P[:,2],0))); c=np.maximum(c,P[:,2]-.03)
        return np.minimum(d,c)
    ps.append(mesh(mantle,(-.45,1.3,-.25),(.45,1.8,.25),.007,['chest'],sk,lambda v:np.where((v[:,1]<1.455-.25*np.abs(v[:,0])+.02)|(v[:,1]>1.65),3.,2.2)))
    # smooth oval mask (no eyes, one vertical seam of light), dark hood, split crescent crest
    def mask(P):
        d=ell(P,(0,1.735,.045),(.083,.135,.085)); d=smin(d,cone(P,(0,1.65,.085),(0,1.575,.085),.04,.008),.05); return np.maximum(d,.035-P[:,2])
    ps.append(mesh(mask,(-.13,1.5,0),(.13,1.92,.18),.0045,['head'],sk,2.5))
    ps.append(mesh(lambda P:smin(ell(P,(0,1.75,-.005),(.1,.145,.1)),cone(P,(0,1.8,-.06),(0,1.55,-.12),.08,.05),.06),(-.16,1.45,-.25),(.16,1.95,.14),.007,['head'],sk,1.1))
    def crest(P):
        Q=mir(P); q=Q-V(0,1.83,-.03); r=np.hypot(q[:,0],q[:,1]); a=np.arctan2(q[:,0],q[:,1]); th=.022*np.clip(1-np.abs(a-1.15)/.95,.05,1)
        return np.maximum(np.hypot(r-.2,q[:,2]*1.3)-th,np.abs(a-1.15)-.95)
    ps.append(mesh(crest,(-.3,1.6,-.15),(.3,2.15,.08),.006,['head'],sk,3))
    return join(ps)

def load(cache):
    p=os.path.join(cache,'models.npz')
    if not os.path.exists(p):
        tv,tf=titan(); wv,wf=weaver(); np.savez(p,tv=tv,tf=tf,wv=wv,wf=wf)
    return np.load(p)
if __name__=='__main__':
    import sys,time;t=time.time();z=load(sys.argv[1]);print({k:z[k].shape for k in z},time.time()-t)
