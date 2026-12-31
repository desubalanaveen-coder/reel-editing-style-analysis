import numpy as np
from engine import V
Z=dict(pos=V(0,0,0),yaw=0.,pitch=0.,roll=0.,hx=0.,hy=0.,hz=0.,tw=0.,lean=0.,side=0.,hdy=0.,hdx=0.,hdz=0.,jaw=0.,scale=1.,fpL=0.,fpR=0.,fL=V(0,0,0),fR=V(0,0,0),eL=V(.6,-.3,-.7),eR=V(.6,-.3,-.7))
def P(b,**k):
    d=dict(b);
    for a,v in k.items():d[a]=np.array(v,float) if isinstance(v,(tuple,list)) else v
    return d
# hand targets: (out, up from waist, forward)
T0=P(Z,hL=(1.55,-.55,.45),hR=(1.55,-.55,.45),lean=.22,hy=-.08,fL=(.15,0,.15),fR=(.15,0,-.2))
T=dict(idle=T0,
 kneel=P(T0,hy=-.78,lean=.62,hdx=.35,hL=(.75,-.55,1.05),hR=(1.0,-.95,.75),fL=(.1,0,.55),fR=(.1,.05,-.75),fpR=.7),
 roar=P(T0,lean=-.18,hdx=-.35,jaw=.5,hL=(2.0,.1,.35),hR=(2.0,.1,.35),hy=-.2,fL=(.35,0,.2),fR=(.35,0,-.1),eL=(.3,-1,-.4),eR=(.3,-1,-.4)),
 wind=P(T0,tw=-.75,lean=.3,hR=(1.55,.75,-1.1),hL=(.9,.35,1.0),hdy=.6,fL=(.1,0,.75),fR=(.2,0,-.65),hy=-.28,fpR=.3),
 punch=P(T0,tw=.65,lean=.45,hR=(.35,.75,2.2),hL=(1.3,.1,-.6),hdy=-.5,fL=(.1,0,.95),fR=(.1,0,-.8),hy=-.33,hz=.25,fpR=.5,jaw=.3,eR=(1,.1,-.2)),
 slam0=P(T0,lean=-.3,hL=(.45,2.0,.2),hR=(.45,2.0,.2),hdx=-.1,hy=.05,jaw=.4,eL=(1,.3,.2),eR=(1,.3,.2)),
 slam1=P(T0,lean=.95,hL=(.35,-.25,1.75),hR=(.35,-.25,1.75),hy=-.62,hdx=-.5,fL=(.3,0,.4),fR=(.3,0,-.35),jaw=.35,eL=(1,.2,0),eR=(1,.2,0)),
 guard=P(T0,lean=.4,hL=(.25,1.0,1.15),hR=(.3,.75,1.25),hdx=.25,hy=-.28,fL=(.15,0,.5),fR=(.15,0,-.45),eL=(1,-.5,.2),eR=(1,-.5,.2)),
 upper=P(T0,tw=.7,lean=-.15,hR=(.35,2.0,.95),hL=(1.3,-.2,-.5),hdx=-.45,hy=.05,fL=(.1,.25,.3),fR=(.1,.1,-.6),fpL=.5,fpR=.8,jaw=.35,eR=(1,-.2,.2)),
 leap=P(T0,lean=.55,hL=(1.7,.6,-.4),hR=(1.5,1.4,-.5),fL=(.1,.75,.35),fR=(.1,.35,-.7),fpL=.4,fpR=1.,hdx=-.35,jaw=.3),
 fly=P(T0,lean=.15,hL=(1.2,-.75,-.4),hR=(.5,1.7,1.1),fL=(0,.15,-.35),fR=(0,.35,-.6),fpL=1.,fpR=1.1,hdx=-.3),
 limp=P(T0,lean=.5,hdx=.5,hL=(1.6,.5,1.0),hR=(1.7,.3,1.1),fL=(.1,.3,.7),fR=(.1,.15,.55),fpL=.6,fpR=.6,jaw=.25),
 curl=P(T0,lean=1.15,hdx=.7,hL=(.4,.0,1.2),hR=(.4,.15,1.2),fL=(0,.95,.95),fR=(0,.9,.9),fpL=.5,fpR=.5),
 push=P(T0,lean=.5,hL=(.55,.95,1.75),hR=(.55,.95,1.75),fL=(.1,0,.55),fR=(.2,0,-1.0),fpR=.5,hy=-.32,hdx=-.15,jaw=.4,eL=(1,-.2,0),eR=(1,-.2,0)))
W0=P(Z,hL=(.34,-.12,.1),hR=(.34,-.12,.1),eL=(.8,-.2,-.6),eR=(.8,-.2,-.6),fL=(0,0,.03),fR=(0,0,-.03))
fl=dict(fL=(-.05,.02,-.06),fR=(-.06,.16,-.12),fpL=.8,fpR=1.)
W=dict(idle=W0,
 hover=P(W0,**fl,hL=(.42,-.02,.12),hR=(.42,-.02,.12)),
 wide=P(W0,**fl,hL=(.62,.42,.08),hR=(.62,.42,.08),lean=-.12,hdx=-.12,eL=(.3,-1,-.3),eR=(.3,-1,-.3)),
 palm=P(W0,hR=(.12,.36,.58),hL=(.4,.0,-.1),tw=.25,hdy=-.2,fL=(.02,0,-.18),fR=(.02,0,.2),eR=(.7,-.7,0)),
 palmf=P(W0,**fl,hR=(.12,.36,.58),hL=(.4,.0,-.1),tw=.25,hdy=-.2,eR=(.7,-.7,0)),
 two=P(W0,**fl,hR=(.09,.36,.54),hL=(.09,.36,.54),lean=.1,eL=(1,-.5,0),eR=(1,-.5,0)),
 raise_=P(W0,**fl,hL=(.22,.86,.12),hR=(.22,.86,.12),lean=-.15,hdx=-.35,eL=(1,0,-.1),eR=(1,0,-.1)),
 cast=P(W0,**fl,hL=(.2,.12,.55),hR=(.2,.12,.55),lean=.35,hdx=.1,eL=(1,-.2,0),eR=(1,-.2,0)),
 hit=P(W0,lean=-.55,hdx=.4,hL=(.4,.45,.45),hR=(.42,.35,.5),fL=(0,.15,.45),fR=(0,.05,.35),fpL=.7,fpR=.6),
 kneel=P(W0,hy=-.42,lean=.35,hdx=.3,hL=(.3,-.25,.3),hR=(.18,-.2,.38),fL=(0,0,.28),fR=(0,.05,-.35),fpR=.9),
 look=P(W0,hdx=-.5,lean=-.08))
def ez(t):t=min(max(t,0.),1.);return t*t*(3-2*t)
def mix(a,b,t):
    return {k:a[k]*(1-t)+b[k]*t for k in a}
def track(keys,t,e=ez):
    """[(time,pose),...]"""
    if t<=keys[0][0]:return keys[0][1]
    for (a,p),(b,q) in zip(keys,keys[1:]):
        if t<b:return mix(p,q,e((t-a)/(b-a)))
    return keys[-1][1]
