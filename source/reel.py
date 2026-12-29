"""Full reel with the adult hero. usage: python reel.py outdir scale samples start end | list t1,t2,..."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,math,random,powerup as U,hero as H,nox as N
from mathutils import Vector as Vec
S=bpy.context.scene; g=N.G_; mat,loft,blob,curve,empty,tube=N.mat,H.loft,H.blob,H.curve,H.empty,N.tube; ramp,ease,mix,hide,storm,camera=U.ramp,U.ease,U.mix,U.hide,U.storm,U.camera; rnd=random.Random(21)
def pop(t,a,d=.3): u=ramp(t,a,a+d); return 1+2.2*(u-1)**3+1.2*(u-1)**2
WARM=mat("lit_window",(1,.55,.16),.4,4.5); LITS=rnd.sample(N.WIN,len(N.WIN)); CLUNK=(3,4,4.5,5,5.25,5.5)
def windows(t):
    n=len(LITS); lit=n if t<3 or t>=30 else int(n*(1-sum(t>=c for c in CLUNK)/len(CLUNK)))
    for i,w in enumerate(LITS): w.data.materials[0]=WARM if i<lit else N.WD
# --- townsfolk, same soft-square build as the hero but smaller
COL=[(.34,.05,.07),(.05,.18,.26),(.24,.10,.26),(.40,.15,.05),(.07,.19,.10),(.12,.11,.32),(.36,.22,.24),(.18,.20,.23)]; SKN=[(.62,.33,.20),(.30,.14,.08),(.80,.52,.38),(.45,.23,.13)]; HRC=[(.03,.02,.02),(.16,.06,.03),(.02,.02,.05),(.35,.20,.08)]
SPOT=[(-1.75,1.5),(1.80,1.7),(-2.25,2.8),(2.25,3.0),(-1.6,4.1),(1.65,4.3),(-2.1,5.6),(2.1,5.8)]; PEOPLE=[]
for i,(x,y) in enumerate(SPOT):
    c=mat(f"cl{i}",COL[i],.75); N.bump(c,55,.2); d=mat(f"tr{i}",tuple(v*.35+.01 for v in COL[(i+3)%8]),.8); sk=mat(f"sk{i}",SKN[i%4],.5,sss=.1); hr=mat(f"hr{i}",HRC[(i*3+1)%4],.45); e=empty("person",(x,y,0)); k=.98+.14*rnd.random(); e.scale=(k,k,k); woman=i in(2,5,6)
    for s in(-1,1): loft([(.11,.12,.80),(.125,.135,.60),(.10,.11,.32),(.095,.105,.12)],d,e,p=(s*.12,0,0),e=2.4,n=20); blob((s*.12,-.05,.07),(.11,.17,.075),H.BT,e)
    loft([(.20,.15,.70),(.205,.155,.80),(.185,.14,.95),(.245,.17,1.18),(.25,.165,1.28),(.17,.13,1.38),(.09,.09,1.43)],c,e,e=2.5,n=24)
    if woman: loft([(.19,.145,.88),(.27,.23,.66),(.33,.29,.44)],c,e,e=2.2,n=24,solid=.012)
    else: loft([(.208,.160,.76),(.212,.164,.79),(.208,.160,.83)],H.LN if i%2 else H.BT,e,e=2.5,n=24)
    h=empty("ph",(0,0,1.44),e); loft([(.085,.09,-.05),(.085,.09,.07)],sk,h,e=2.1,n=20); loft([(.08,.10,.035,-.02),(.155,.165,.07),(.195,.195,.16),(.205,.20,.27),(.20,.20,.37),(.12,.12,.43)],sk,h,e=2.9,n=28)
    blob((0,.035,.35),(.222,.215,.135),hr,h); blob((0,.09,.24),(.218,.15,.19),hr,h)
    if woman: blob((0,.17,.44),(.09,.09,.09),hr,h); [blob((s*.205,.0,.17),(.045,.06,.16),hr,h) for s in(-1,1)]
    elif i%3==0: loft([(.222,.225,.33),(.228,.23,.37),(.20,.20,.47),(.08,.08,.51)],c,h,e=2.2,n=24); blob((0,-.17,.35),(.17,.13,.022),c,h)
    else: [blob((-.14+.07*q,-.15,.37+.02*(q%2)),(.05,.06,.07),hr,h,(.3,0,.2*q-.4)) for q in range(5)]
    for s in(-1,1): blob((s*.078,-.182,.225),(.050,.026,.056),N.EY,h); blob((s*.075,-.206,.225),(.019,.008,.023),N.PU,h); curve([(s*.03,-.203,.305),(s*.075,-.207,.322),(s*.125,-.185,.305)],.010,hr,h,[.5,1,.5]); blob((s*.205,.01,.215),(.02,.035,.045),sk,h)
    blob((0,-.205,.165),(.018,.018,.020),sk,h); m=blob((0,-.183,.095),(.04,.018,.03),H.PB,h); arms=[]
    for s in(-1,1):
        a=empty("a",(s*.285,0,1.29),e); b=empty("b",(0,0,-.27),a); blob((0,0,0),(.095,.095,.095),c,a); loft([(.09,.09,.02),(.092,.095,-.10),(.08,.08,-.28)],c,a,e=2.2,n=16); blob((0,0,0),(.082,.082,.08),c,b); loft([(.08,.08,.02),(.082,.085,-.10),(.07,.072,-.23)],c,b,e=2.2,n=16); blob((0,0,-.29),(.065,.072,.085),sk,b); arms.append((a,b,s))
    PEOPLE.append((e,h,m,arms,rnd.random()*6))
def crowd(t,face=1.,cover=0.,mouth=0.,panic=0.,awe=0.,look=0.,squeeze=1.):
    for i,(e,h,m,arms,ph) in enumerate(PEOPLE):
        c=max(0,min(1,cover*1.5-.05*i)) if cover<1 else 1; side=1 if SPOT[i][0]<0 else -1
        e.location=(SPOT[i][0]*squeeze+panic*.10*math.sin(t*9+ph),SPOT[i][1],.10*panic*abs(math.sin(t*15+ph))); e.rotation_euler=(0,panic*.10*math.sin(t*13+ph),math.pi*(1-face)+side*.28*face*(1 if panic==0 else 0)+panic*.35*math.sin(t*7+ph)); h.rotation_euler=(-.28*look,0,.05*math.sin(t*1.3+ph)); m.scale=(.040-.008*mouth,.018,max(.006,.050*mouth))
        for a,b,s in arms:
            rest=Vec((s*.36,-.06,.76)); T=rest.lerp(Vec((s*.055,-.27,1.50)),c)
            if panic: T=Vec((s*.27,-.10+.05*math.sin(t*18+ph),1.72+.05*math.sin(t*20+ph+s)))
            elif awe: T=rest.lerp(Vec((s*.25,-.27,1.62)),awe)
            H.aim(a,b,(s*.285,0,1.29),T,.27,.30,(s*.8,.35,-1))
# --- tiny cloud, teapot, second cup
KP=Vec((.90,-.30,2.30)); PC=mat("puff",(.55,.58,.80),.9,sss=.3); puff=empty("puff",KP); BL=mat("blush",(.9,.30,.45),.6)
for x,y,z,r in((0,0,0,.21),(-.19,.02,-.04,.15),(.19,.02,-.04,.15),(-.10,.03,.13,.15),(.10,.03,.12,.16),(-.29,.03,-.09,.09),(.29,.03,-.09,.09)): blob((x,y,z),(r,r*.85,r*.9),PC,puff)
for s in(-1,1): blob((s*.085,-.165,.02),(.045,.03,.058),N.PU,puff); blob((s*.085+.014,-.192,.045),(.015,.008,.017),H.GL,puff); blob((s*.155,-.135,-.045),(.035,.012,.02),BL,puff)
PM=blob((0,-.185,-.055),(.022,.012,.016),H.PB,puff); pot=empty("pot",(0,0,0)); cup2=empty("cup2",(0,0,0))
for o in(N.lathe([(.0,0),(.09,.0),(.15,.06),(.165,.13),(.13,.21),(.07,.245),(.0,.255)],N.WH),N.lathe([(.166,.115),(.167,.135)],N.BLUE,solid=.004),tube([(.13,0,.08),(.23,0,.13),(.29,0,.24)],.03,N.WH,[1.3,1,.7])): o.parent=pot
blob((0,0,.275),(.028,)*3,N.BLUE,pot)
for o in(N.lathe([(.0,.0),(.045,.0),(.05,.012),(.085,.05),(.112,.11),(.12,.165)],N.WH,solid=.010),N.lathe([(.001,.135),(.108,.135)],N.TEA,sub=0),N.lathe([(.1195,.140),(.1215,.150)],N.BLUE,solid=.004)): o.parent=cup2
stream=tube([(0,0,.09),(.012,0,.03),(.016,0,-.05)],.012,N.TEA); N.fin
_kept=[]
for o in list(U.stars):                                   # thin out stars that landed in clumps
    a=(o.location.x/o.location.y,o.location.z/o.location.y) if o.location.y else (9,9)
    if any((a[0]-b[0])**2+(a[1]-b[1])**2<.0009 for b in _kept): U.stars.remove(o); bpy.data.objects.remove(o)
    else: _kept.append(a)
MOON=N.ball((3.2,29,13.6),(1.5,.4,1.5),mat('moon',(1,.86,.60),.6,2.2)); U.stars.append(MOON)
HERO=[o for o in H.root.children_recursive if o.type!='EMPTY']+[o for k in("cup","steam") for o in g[k].children]; CLD=U.CLD
def hero_on(v):
    for o in HERO:
        if not v: o.hide_render=True
    if not v:
        for a in H.AURA: a[0].hide_render=True
        for q in H.RB: q[0].hide_render=True
def pose(t):
    for o in HERO: o.hide_render=False
    for o in(puff,pot,cup2): hide(o,True)
    stream.hide_render=True; windows(t); hide(g["bolts"],True); hide(g["steam"],False)
    if 18.5<=t<28.5:
        U.pose(t); crowd(t,1,1 if t<26 else 0,1 if t>=26 else 0,0,1 if t>=26 else 0,.3 if t>=26 else 0); hide(g["steam"],False); return
    U.pose(18.6 if t<18.5 else 28.4); H.pose(t); crowd(t,1,1); clear=t>=28.5; storm(t,burst=1 if clear else 0); hide(g["bolts"],True); H.arcs(t,0); hide(g["rain"],clear)
    for o,z in U.RN: o.location.z=(z-t*9)%6.2
    N.EL.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=18
    if t<2:
        u=ease(t,0,2); crowd(t,0,.0,0,0,0,1); storm(t,.4+.8*u,dy=-5-4.5*u,dz=-1.2*u); hide(g["bolts"],not(t<.17 or .5<=t<.67)); camera((0,-3.4,.55),(0,6,4.3),27,3,(0,3,1.2)); hero_on(False)
    elif t<4: crowd(t,1,ramp(t,2.5,3.4),.8*(1-ramp(t,2.6,3.1))); camera(mix((-1.05,-1.1,1.15),(-.8,-.7,1.2),ramp(t,2,4)),(-1.75,3,1.68),36,2.4,(-1.75,1.5,1.6)); hero_on(False)
    elif t<6: u=ramp(t,4,6); H.pose(t,0,0,walk=(t-4)/.5+.5,y=3.4*(1-u)); storm(t,.3); camera((0,-6.6,.55),(0,0,2.15),36,3.2,(0,3.4*(1-u)-.3,2.0))
    elif t<8: s=ease(t,6,6.42)*(1-ease(t,7.55,7.95)); H.pose(t,0,.15+.85*s,blink=1 if s>.7 else 0,tilt=-.04*s); storm(t); camera((-.75,-2.75,2.05),(0,-.2,2.20),62,2.4)
    elif t<8.5: storm(t,1); camera((0,3.5-1.5*ramp(t,8,8.5),7.5),(0,15,10.1),50,8,(0,15,10)); [hide(g[k],False) for k in("eyeL","eyeR")]
    elif t<9: hero_on(False); crowd(t,1,0,1,1,squeeze=.52); camera((.2,-1.6,1.15),(0,4,1.9),30,3,(0,2.5,1.4))
    elif t<9.5: storm(t,1.2); camera((-2.5,3,5.5),(0,15,9.2),44,8,(0,15,9))
    elif t<10: hero_on(False); crowd(t,1,0,1,1); camera((1.1,-1.0,1.25),(1.8,3,1.75),38,2.4,(1.8,1.7,1.6))
    elif t<11: storm(t,1.5); camera((0,6.5-3*ramp(t,10,11),6.2),(0,15,9.0),42,8,(0,15,9))
    elif t<11.5: H.pose(t,eye=.12); camera((0,-2.0,2.40),(0,-.3,2.405),88,3)
    elif t<13: H.pose(t,blink=1 if 11.95<t<12.3 else 0); storm(t,.6); camera(mix((.5,-4.0,1.75),(.35,-3.4,1.85),ramp(t,11.5,13)),(0,0,2.12),54,2.6)
    elif t<15: H.pose(t,0,.10,talk=13.45<=t<13.9,blink=1 if 14.35<t<14.55 else 0); storm(t,.5); camera(mix((-.5,-4.9,.85),(-.4,-4.5,.95),ramp(t,13,15)),(0,0,1.95),44,2.8)
    elif t<17: storm(t,1.3,dz=1.2*ease(t,15,16)); hide(g["bolts"],int(t*12)%7>1); camera((0,1.0,2.2),(0,15,9.4),34,8,(0,15,9)); hero_on(False)
    elif t<18.5: H.pose(t,.05*ramp(t,17.5,18.5),.05,lift=.12*ramp(t,17.5,18.5)); storm(t,1.4,dy=-2.5*ramp(t,17,18.5)); hide(g["bolts"],int(t*12)%5>1); camera(mix((-2.7,-4.4,.55),(-2.3,-4.0,.55),ramp(t,17,18.5)),(.35,1.5,2.75),32,3.5)
    elif t<29.5: hero_on(False); crowd(t,1,0,1,0,1,.6,.52); camera(mix((-.1,-1.5,1.15),(.1,-1.15,1.15),ramp(t,28.5,29.5)),(0,4,2.05),30,3,(0,2.6,1.4))
    elif t<31: p=1-ease(t,29.5,30.4); H.pose(t,.75*p,.1); crowd(t,1,0,.6,0,.5*p); camera(mix((0,-6.0,.45),(0,-8.6,.8),ease(t,29.5,31)),(0,0,2.6),36,4)
    elif t<35:
        crowd(t,1,squeeze=1.45); u=pop(t,31.5,.5); hide(puff,t<31.5); puff.location=Vec((.35,.5,1.9)).lerp(KP,max(0,min(1.1,u))) if t<32 else KP+Vec((0,0,.035*math.sin(t*3))); puff.rotation_euler=(0,.08*math.sin(t*2.6),-.30); PM.scale=(.022,.012,.010+.020*abs(math.sin(t*10))*(32.6<=t<33.9))
        w=ease(t,32.1,32.4); H.pose(t,0,0,turn=.45*w,blink=1 if 34.2<t<34.4 else 0); camera((.55,-4.6,1.95),(.48,0,2.02),45,2.8)
    elif t<36.9:
        crowd(t,1,squeeze=1.45); u=ease(t,35,35.35); hide(puff,False); puff.location=KP+Vec((.10,.1,.06+.05*abs(math.sin(t*8)))); puff.rotation_euler=(.25,0,-.2); PM.scale=(.03,.012,.024)
        L=Vec((.40,-.42,.42)).lerp(Vec((.44,-.50,.86)),u); H.pose(t,0,0,turn=.45,tilt=.05,left=L); hide(pot,False); hide(cup2,False); pot.location=Vec((L.x+.03,L.y-.15,L.z+1.02-.10)); a=.55*ease(t,35.2,35.4)*(1-ease(t,36.6,36.8)); pot.rotation_euler=(0,a,0)
        bpy.context.view_layer.update(); tip=pot.matrix_world@Vec((.29,0,.24)); cup2.location=(1.00,tip.y,1.44); stream.location=(1.00,tip.y,1.70)
        if a>.5: stream.location=(tip.x+.012,tip.y,tip.z-.085); stream.scale=(1,1,max(.6,(tip.z-1.58)/.14)); stream.location.z=1.58+.05*stream.scale.z; cup2.location=(tip.x+.03,tip.y,1.44)
        stream.hide_render=not(35.4<=t<36.6 and a>.5); camera((.60,-4.5,1.95),(.48,0,1.98),45,2.8,(.4,-.4,2.1))
    else: s=ease(t,36.9,37.05); H.pose(t,0,.15+.85*s,blink=1,tilt=-.04*s); camera((-.75,-2.75,2.05),(0,-.2,2.20),62,2.4)
if __name__=="__main__": U.run(pose,sys.argv)
