"""Animates the reel, posing the scene frame by frame. 12 poses/s ("on twos"); post.py adds captions, flashes and shake at 24 fps.
usage: python animate.py outdir scale samples start_s end_s   |   python animate.py outdir scale samples list t1,t2,..."""
import sys,os,math,random
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy, nox as N
from mathutils import Vector as Vec
S=bpy.context.scene; g=N.G_; mat,ball,lathe,tube,grp=N.mat,N.ball,N.lathe,N.tube,N.grp
FPS=12; rnd=random.Random(11)
out,scale,smp=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); os.makedirs(out,exist_ok=True)
cl=lambda x,a=0.,b=1.:max(a,min(b,x))
def ramp(t,a,b): return cl((t-a)/(b-a))
def ease(t,a,b): u=ramp(t,a,b); return u*u*(3-2*u)
def pop(t,a,d=.3): u=ramp(t,a,a+d); return 1+2.2*(u-1)**3+1.2*(u-1)**2       # overshoot
mix=lambda a,b,u:tuple(x+(y-x)*u for x,y in zip(a,b))
N._done.update(o.name for o in S.objects)
def hide(o,h):
    o.hide_render=h
    for c in o.children: c.hide_render=h
def gone():                                   # shots without Nox
    for k in("legs","coat","head","cup","satchel","steam"): hide(g[k],True)
    for o in(N.SL_R,N.SL_L,N.POCKET): o.hide_render=True
# extra mouths for Nox
SM=N.MO
def child(o,parent): o.location=Vec(o.location)-Vec(parent["rest"]); o.parent=parent; N._done.add(o.name); return o
HZ=N.HZ
M_O=child(ball((.005,-.385,HZ-.172),(.030,.018,.034),SM),g["head"]); M_T=child(ball((.01,-.376,HZ-.175),(.062,.022,.034),SM),g["head"])
# left hand + teapot
ball((.385,-.47,.72),(.085,.08,.085),N.SK); TP=(.37,-.62,.72)
lathe([(.0,0),(.09,.0),(.15,.06),(.165,.13),(.13,.21),(.07,.245),(.0,.255)],N.WH,TP); ball((TP[0],TP[1],TP[2]+.275),(.028,.028,.028),N.BLUE)
lathe([(.166,.115),(.167,.135)],N.BLUE,TP,solid=.004)
tube([(TP[0]+.13,TP[1],TP[2]+.08),(TP[0]+.23,TP[1],TP[2]+.13),(TP[0]+.29,TP[1],TP[2]+.24)],.03,N.WH,[1.3,1,.7]); grp("pot",TP)
# second tiny cup and the tiny cloud
CC=(1.02,-.62,.92); lathe([(.0,.0),(.045,.0),(.05,.012),(.085,.05),(.112,.11),(.12,.165)],N.WH,CC,solid=.010); lathe([(.001,.135),(.108,.135)],N.TEA,CC,sub=0); lathe([(.1195,.140),(.1215,.150)],N.BLUE,CC,solid=.004); grp("cup2",CC)
tube([(.99,-.62,1.17),(1.02,-.62,1.12),(1.03,-.62,1.04)],.012,N.TEA); grp("stream",(1.02,-.62,1.1))
PC=mat("puff",(.55,.58,.80),.9,sss=.3); KP=(.98,-.25,1.62)
for x,y,z,r in((0,0,0,.21),(-.19,.02,-.04,.15),(.19,.02,-.04,.15),(-.10,.03,.13,.15),(.10,.03,.12,.16),(-.29,.03,-.09,.09),(.29,.03,-.09,.09)): ball((KP[0]+x,KP[1]+y,KP[2]+z),(r,r*.85,r*.9),PC,seg=32)
for s in(-1,1): ball((KP[0]+s*.085,KP[1]-.165,KP[2]+.02),(.045,.03,.058),N.PU); ball((KP[0]+s*.085+.014,KP[1]-.192,KP[2]+.045),(.015,.008,.017),bpy.data.materials["glint"]); ball((KP[0]+s*.155,KP[1]-.135,KP[2]-.045),(.035,.012,.02),mat("blush",(.9,.30,.45),.6))
grp("puff",KP)
PM=ball((KP[0],KP[1]-.185,KP[2]-.055),(.022,.012,.016),SM); child(PM,g["puff"])
# the town: hands go to mouths when the Storm walks
PEOPLE=[]
COL=[(.55,.07,.10),(.08,.30,.42),(.42,.16,.42),(.70,.24,.06),(.12,.32,.16),(.20,.18,.50),(.60,.36,.40),(.30,.32,.36)]; SKN=[(.62,.33,.20),(.30,.14,.08),(.80,.52,.38),(.45,.23,.13)]
SPOT=[(-1.55,1.6),(1.60,1.9),(-2.05,2.9),(2.05,3.1),(-1.45,4.2),(1.50,4.4),(-2.0,5.6),(1.95,5.8),(-.75,5.2),(.75,5.6)]
for i,(x,y) in enumerate(SPOT):
    c=mat(f"cloth{i}",COL[i%8],.6); sk=mat(f"sk{i}",SKN[i%4],.5,sss=.1); k=.95+.22*rnd.random()
    lathe([(.36,.02),(.36,.08),(.31,.45),(.21,.82),(.12,.92)],c,(0,0,0),n=32); ball((0,0,1.14),(.29,.27,.27),sk,seg=32)
    if i%3==0: lathe([(.31,1.20),(.30,1.34),(.17,1.44),(.0,1.47)],c,n=32); ball((0,0,1.50),(.06,.06,.06),N.EY,seg=16)
    elif i%3==1: lathe([(.44,1.27),(.43,1.29),(.24,1.31),(.20,1.52),(.0,1.55)],c,n=32)
    else: ball((0,.05,1.24),(.31,.28,.24),N.HR,seg=32); ball((0,.12,1.50),(.12,.12,.11),N.HR,seg=24)
    for s in(-1,1): ball((s*.105,-.235,1.17),(.070,.045,.078),N.EY,seg=24); ball((s*.10,-.278,1.17),(.026,.012,.030),N.PU,seg=16)
    e=grp(f"p{i}"); e.location=(x,y,0); e.scale=(k,k,k); e["rest"]=(0,0,0)
    m=child(ball((0,-.255,1.02),(.055,.03,.05),SM,seg=20),e); hs=[child(ball((s*.36,-.10,.68),(.085,.08,.085),sk,seg=20),e) for s in(-1,1)]
    PEOPLE.append((e,m,hs,rnd.random()*6))
def crowd(t,face,cover=0.,mouth=0.,panic=0.,look=0.):
    for i,(e,m,hs,ph) in enumerate(PEOPLE):
        c=cl(cover*1.5-.05*i) if cover<1 else 1
        j=panic*abs(math.sin(t*15+ph)); e.location=(SPOT[i][0]+panic*.12*math.sin(t*9+ph),SPOT[i][1],.13*j)
        e.rotation_euler=(-.16*look,panic*.14*math.sin(t*13+ph),math.pi*(1-face)+(.25 if SPOT[i][0]<0 else -.25)*face+panic*.4*math.sin(t*7+ph))
        for s,h in zip((-1,1),hs): h.location=mix((s*.38,-.10,.68),(s*.075,-.315,1.02),c) if not panic else (s*.36,-.15,1.38+.1*math.sin(t*20+ph+s))
        m.scale=(.055,.03,max(.012,.10*mouth))
# strike bolt into the cup, shock ring, stars
C=N.C
def zig(p,q,r,n,seed):
    q0=random.Random(seed); p,q=Vec(p),Vec(q); c=bpy.data.curves.new("z",'CURVE'); c.dimensions='3D'; c.bevel_depth=r; s=c.splines.new('POLY'); s.points.add(n)
    for i in range(n+1): v=p.lerp(q,i/n)+(Vec((q0.uniform(-.45,.45),0,q0.uniform(-.1,.1))) if 0<i<n else Vec()); s.points[i].co=(*v,1)
    o=bpy.data.objects.new("z",c); S.collection.objects.link(o); c.materials.append(N.EL)
for k in(1,2): zig((.5*k,-.3,7),(C[0],C[1],C[2]+.14),.05/k,9,k)
grp("strike")
bpy.ops.mesh.primitive_torus_add(major_radius=1,minor_radius=.035,major_segments=96,location=(0,0,.12)); N.fin(bpy.context.object,mat("ring",(1,.62,.20),.4,2.2)); grp("ring",(0,0,.12))
SR_=mat("star",(1,.93,.78),.5,14)
for k in range(150):
    x,z=rnd.uniform(-13,13),rnd.uniform(1,27); r=rnd.choice((.03,.04,.05,.09)); ball((x,30,z),(r,r,r),SR_,seg=8)
ball((3.4,29,14.2),(1.5,.4,1.5),mat("moon",(1,.86,.60),.6,2.2)); grp("stars")
WARM=mat("lit_window",(1,.55,.16),.4,4.5); LITS=rnd.sample(N.WIN,len(N.WIN)); CLUNK=(3,4,4.5,5,5.25,5.5)
CLD=[(o,Vec(o.location),Vec(o.scale),Vec((rnd.uniform(-1,1),rnd.uniform(-1,.2),rnd.uniform(-.2,1)))) for o in g["clouds"].children]
RN=[(o,o.location.z) for o in g["rain"].children]; LIDR=[tuple(o.rotation_euler) for o in N.LID]
rest_eye={k:[(o,Vec(o.scale)) for o in g[k].children] for k in("eyeL","eyeR")}
BZ={k:[Vec(p.co) for p in c.data.splines[0].bezier_points] for k,c in(("R",N.SL_R),("L",N.SL_L))}
def sleeve(k,c,d):
    for p,b,w in zip(c.data.splines[0].bezier_points,BZ[k],(0,.12,.62,1)): p.co=b+Vec(d)*w
def nox(t,sip=0.,look=0.,nod=0.,blink=0.,iris=(0,0),mouth="smirk",brow=0.,pour=0.,hot=0.,steam=1.):
    h=g["head"]; h.rotation_euler=(nod,.03*math.sin(t*1.7),look); h.location=(0,0,1.3+.006*math.sin(t*3))
    g["coat"].scale=(1,1,1+.006*math.sin(t*3))
    for o,r0 in zip(N.LID,LIDR): o.rotation_euler=(1.15*blink,r0[1],r0[2])
    for o in N.IRIS[2::3]: o.hide_render=blink>.3
    for o in N.LASH: o.location=(0,.0+.0*blink,-1.3-.085*blink)
    for o,b in zip(N.IRIS,IR0): o.location=b+Vec((iris[0],0,iris[1]))
    for s,o in zip((-1,1),N.BROW): o.location=(0,-.012*brow,-1.3+(.05*brow if s>0 else .012*brow))
    N.MOUTH.hide_render=mouth!="smirk"; M_O.hide_render=mouth!="o"; M_T.hide_render=mouth!="talk"
    if mouth=="talk": M_T.scale=(.058,.022,.014+.026*abs(math.sin(t*11)))
    d=Vec((.135,.235,.205))*sip+Vec((0,0,.008*math.sin(t*3))); c=g["cup"]; c.location=Vec(C)+d; c.rotation_euler=(-.42*sip,0,0); sleeve("R",N.SL_R,d)
    st=g["steam"]; st.location=Vec(C)+d+Vec((0,0,.15)); st.rotation_euler=(0,.18*math.sin(t*2.3),t*.0); st.scale=(1+.15*math.sin(t*3.1),1,(1+.12*math.sin(t*2.1))*max(.01,steam)*(1+.8*hot)); hide(st,steam<.05)
    N.TEA.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=2.5+22*hot
    L=bpy.data.objects["cup"] if bpy.data.objects["cup"].type=='LIGHT' else CUPL; CUPL.location=c.location+Vec((0,0,.28)); CUPL.data.energy=5+30*hot
    p=g["pot"]; hide(p,pour<=0); hide(g["cup2"],pour<=0); g["cup2"].location=Vec(CC)+Vec((-.17,0,0)); g["stream"].location=(.83,-.63,1.10)
    dl=Vec((.06,-.02,.40))*pour; sleeve("L",N.SL_L,dl); p.location=Vec(TP)+dl; p.rotation_euler=(0,.55*ramp(pour,.6,1),0)
IR0=[Vec(o.location) for o in N.IRIS]; CUPL=[o for o in S.objects if o.type=='LIGHT' and o.data.type=='POINT'][0]
def storm(t,open_=1.,anger=0.,talk=0.,burst=0.,scared=0.,dx=0.,dy=0.,dz=0.,on=True):
    off=Vec((dx+.12*math.sin(t*1.3),dy,dz+.10*math.sin(t*1.9)))
    for k,(o,p,s,v) in enumerate(CLD):
        o.hide_render=not on or burst>=1; o.location=p*(1+.012*math.sin(t*2+k))+v*22*burst**1.4+Vec((p.x,0,p.z))*2.2*burst; o.scale=s*max(.01,1-burst)**.8
    g["clouds"].location=Vec((0,20,9.6))+off
    for k,s in(("eyeL",-1),("eyeR",1)):
        e=g[k]; e.location=Vec((s*1.8,15,10.4))+off+Vec((0,0,.5*scared)); e.rotation_euler=(0,-s*.62*scared+s*.10*anger,0)
        hide(e,not on or burst>.12)
        for o,sc in rest_eye[k]:
            if o.type=='MESH' and o.data.materials[0]==N.EL: o.scale=(1+.1*anger-.2*scared,1,max(.03,open_)*(1+.25*anger+.7*scared))
    m=g["maw"]; m.location=Vec((0,14.9,7.9))+off; hide(m,not on or burst>.12)
    m.scale=(1-.45*scared,1,.55+.25*anger+talk*(.35+.75*abs(math.sin(t*13)))+.5*scared)
    N.EL.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=14+26*anger
def windows(t):
    n=len(LITS); lit=n if t<3 else int(n*(1-sum(t>=c for c in CLUNK)/len(CLUNK)))
    if t>=30: lit=n
    for i,w in enumerate(LITS): w.data.materials[0]=WARM if i<lit else N.WD
cam=S.camera
def camera(p,q,lens,focus,f=2.0):
    cam.location=p; cam.rotation_euler=(Vec(q)-Vec(p)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens; cam.data.dof.focus_distance=(Vec(focus)-Vec(p)).length; cam.data.dof.aperture_fstop=f
FACE=(0,-.35,1.55); MED=((.12,-6.0,.75),(0,0,1.72),48)
def pose(t):
    """everything on screen at time t; shot boundaries sit on the 120 BPM grid"""
    for k in("strike","ring","stars","puff","stream"): hide(g[k],True)
    night=t<26.6; hide(g["rain"],not night); hide(g["bolts"],True); windows(t)
    for o,z in RN: o.location.z=(z-t*9)%6.2
    bg=N.W.node_tree.nodes["Background"].inputs[0]; bg.default_value=(.012,.014,.05,1) if night else (.020,.045,.12,1)
    for k in("legs","coat","head","cup","satchel"): hide(g[k],False)
    N.SL_R.hide_render=N.SL_L.hide_render=N.POCKET.hide_render=False
    crowd(t,0,1); nox(t); storm(t)
    if t<2:                                   # hook: it leans over a frozen town
        u=ease(t,0,2); crowd(t,0,1,0,0,1); storm(t,1,.4+.6*u,0,0,0,0,-5-4.5*u,-1.2*u); camera((0,-3.4,.55),(0,6,4.3),27,(0,3,1.2),3)
        hide(g["bolts"],not(t<.17 or .5<=t<.67))
        gone()
    elif t<4:                                 # hands to mouths
        crowd(t,1,ramp(t,2.5,3.4),.5*(1-ramp(t,2.6,3.2))); camera(mix((-.9,-1.0,1.0),(-.6,-.6,1.0),ramp(t,2,4)),(-1.5,3,1.35),34,(-1.6,1.6,1.1),2.4)
        gone()
    elif t<6:                                 # lights out, one tiny yellow coat left
        storm(t,.45,.2); camera(mix((0,-9.5,2.6),(0,-8.0,2.2),ramp(t,4,6)),(0,4,3.0),34,(0,0,1),4)
    elif t<8:                                 # the slurp
        s=ease(t,6,6.42)*(1-ease(t,7.55,7.95)); nox(t,s,0,-.05*s,.85*s,(0,0),"o" if s>.6 else "smirk"); storm(t,.05); camera((-.55,-2.9,1.38),(-.02,-.4,1.42),62,(-.02,-.5,1.45),2.2)
    elif t<8.5: storm(t,pop(t,8,.25),1,0); camera((0,3.5-1.5*ramp(t,8,8.5),7.5),(0,15,10.1),50,(0,15,10),8)
    elif t<9: gone(); crowd(t,1,0,1,1); camera((.2,-1.4,1.0),(.0,4,1.5),30,(0,2.5,1.1),3)
    elif t<9.5: storm(t,1,1,1); camera((-2.5,3,5.5),(0,15,9.2),44,(0,15,9),8)
    elif t<10: gone(); crowd(t,1,0,1,1); camera((1.0,-.9,.9),(1.6,3,1.35),36,(1.6,1.9,1.1),2.4)
    elif t<11: storm(t,1.1,1,1); camera((0,6.5-3*ramp(t,10,11),6.2),(0,15,9.0),42,(0,15,9),8)
    elif t<11.5: camera((0,-2.1,1.60),(0,-.35,1.605),78,FACE,2.6)
    elif t<13: nox(t,blink=ease(t,11.9,12.1)*(1-ease(t,12.3,12.5))); camera(mix((0,-3.6,1.45),(0,-3.2,1.47),ramp(t,11.5,13)),(0,-.2,1.52),58,FACE,2)
    elif t<15:                                # "Tea."
        nox(t,.12*ease(t,13.1,13.4),0,0,ease(t,14.3,14.4)*(1-ease(t,14.5,14.7)),(0,0),"talk" if 13.45<=t<13.85 else "smirk",ease(t,13.9,14.1)); storm(t,1,.3); camera((.12,-5.1,1.05),(0,0,1.62),50,FACE,2)
    elif t<17: storm(t,1,1,1 if t<16.3 else .1,dz=1.2*ease(t,15,16)); hide(g["bolts"],int(t*12)%7>1); camera((0,1.0,2.2),(0,15,9.4),34,(0,15,9),8)
    elif t<19: storm(t,1.1,1,1 if t<18.2 else .1,0,0,0,-2.5*ramp(t,17,19)); hide(g["bolts"],int(t*12)%5>1); camera(mix((1.5,-5.4,.35),(1.0,-4.8,.35),ramp(t,17,19)),(0,2,2.55),32,(0,0,1.3),3.5)
    elif t<20: nox(t,0,0,0,.35*ease(t,19.4,19.7),(.018,.012)); camera((0,-2.1,1.60),(0,-.35,1.605),78,FACE,2.6)
    elif t<21: storm(t,1.2,1.6,.2,dy=-2*ramp(t,20,21)); hide(g["bolts"],int(t*12)%2>0); camera((0,2.5+2.5*ramp(t,20,21),5.5),(0,15,9.4),40,(0,15,9),8)
    elif t<21.5: hide(g["strike"],t>=21.34); storm(t,1.1,1); nox(t,hot=1,blink=0); camera((.12,-6.6,.7),(0,0,2.2),40,(0,0,1.3),3)
    elif t<23.5: nox(t,0,0,.12*ease(t,22.2,22.6),ease(t,22.8,22.9)*(1-ease(t,23.0,23.15)),(-.012,-.020*ease(t,22,22.3)),hot=1-.45*ramp(t,21.5,23.5)); storm(t,1.1,0,0,0,.35); camera((.12,-5.1,1.05),(0,0,1.62),50,FACE,2)
    elif t<25: nox(t,.1,0,0,0,(0,0),"talk" if 23.75<=t<24.7 else "smirk",.6,hot=.5); storm(t,1.1,0,0,0,.7); camera((-.35,-3.5,1.35),(-.03,-.3,1.47),55,FACE,2)
    elif t<26: u=ramp(t,25,26); nox(t,.45,0,.06,.55,(0,-.01),"o",0,hot=.5,steam=1-.7*u); g["steam"].rotation_euler=(1.1,0,0); storm(t,1.1,0,0,0,1); camera(mix((-.75,-2.9,1.4),(-.6,-2.5,1.4),u),(-.04,-.42,1.43),62,(0,-.5,1.45),2.2)
    elif t<26.5: storm(t,1.2,0,0,0,1.25,dy=1.5*ramp(t,26,26.5)); camera((0,3.8,6.5),(0,15,9.8),46,(0,15,10),8)
    elif t<28.5:                              # THE DROP
        b=ramp(t,26.5,28.1); storm(t,1.2,0,0,b**.7,1); crowd(t,1,0,1,0,.6); nox(t,.45,0,.06,.55,(0,0),"o",steam=.4)
        hide(g["stars"],False); r=1+16*b; hide(g["ring"],b>=.9); g["ring"].scale=(r,r,.7); camera((.1,-7.6,.6),(0,0,2.75),34,(0,0,1.3),4)
    elif t<29.5: storm(t,on=False); hide(g["stars"],False); crowd(t,1,0,1,0,1); camera(mix((-.1,-1.3,.95),(.1,-1.0,.95),ramp(t,28.5,29.5)),(0,4,1.65),30,(0,2.6,1.1),3); gone()
    elif t<31: storm(t,on=False); hide(g["stars"],False); crowd(t,1,0,.6,0,.8); camera(mix((0,-6.0,.5),(0,-9.0,.9),ease(t,29.5,31)),(0,0,2.4),36,(0,0,1.3),4)
    elif t<35:                                # tiny cloud
        storm(t,on=False); hide(g["stars"],False); crowd(t,1,0); u=pop(t,31.5,.5); p=g["puff"]; hide(p,t<31.5)
        p.location=mix((.35,.55,1.35),KP,cl(u,0,1.1)) if t<32 else (KP[0],KP[1],KP[2]+.035*math.sin(t*3)); p.rotation_euler=(0,.08*math.sin(t*2.6),-.30); PM.scale=(.022,.012,.010+.020*abs(math.sin(t*10))*(32.6<=t<33.9))
        w=ease(t,32.1,32.4); nox(t,0,.42*w,0,ease(t,34.2,34.3)*(1-ease(t,34.45,34.6)),(.022*w,.0),brow=ease(t,34.5,34.7)); camera((.55,-4.7,1.25),(.46,0,1.60),46,FACE,2.6)
    elif t<36.9:                              # pour
        storm(t,on=False); hide(g["stars"],False); crowd(t,1,0); u=ease(t,35,35.35); p=g["puff"]; hide(p,False); p.location=(KP[0]+.10,KP[1]+.1,KP[2]+.06+.05*abs(math.sin(t*8))); p.rotation_euler=(.25,0,-.2); PM.scale=(.03,.012,.024)
        nox(t,0,.42,.05,0,(.02,-.012),pour=max(.01,u)); hide(g["stream"],not 35.35<=t<36.6); camera((.55,-4.4,1.35),(.52,0,1.40),46,(.4,-.5,1.3),2.6)
    else:                                     # slurp; matches the first slurp so the loop closes
        storm(t,on=False); hide(g["stars"],False); s=ease(t,36.9,37.0); nox(t,s,0,-.05*s,.85*s,(0,0),"o"); camera((-.55,-2.9,1.38),(-.02,-.4,1.42),62,(-.02,-.5,1.45),2.2)
R=S.render; R.resolution_percentage=scale; S.cycles.samples=smp; R.use_persistent_data=True; S.cycles.max_bounces=4; S.cycles.use_adaptive_sampling=True; R.image_settings.file_format='JPEG'; R.image_settings.quality=95
if sys.argv[4]=="list": fr=[round(float(x)*FPS) for x in sys.argv[5].split(",")]
else: fr=range(round(float(sys.argv[4])*FPS),round(float(sys.argv[5])*FPS))
for f in fr:
    p=f"{out}/{f:04d}.jpg"
    if os.path.exists(p) and sys.argv[4]!="list": continue
    q=f"{out}/_{f:04d}.jpg"; pose(f/FPS+1e-4); R.filepath=q; bpy.ops.render.render(write_still=True); os.replace(q,p)   # rename last, so an interrupted frame is never kept
