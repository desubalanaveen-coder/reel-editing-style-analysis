"""Nox, the hero, plus anime power-up effects, dropped into the street/Storm scene from nox.py"""
import bpy, os, math, random, nox as N
from mathutils import Vector as Vec, Quaternion as Quat
S=bpy.context.scene; mat,tube,fin=N.mat,N.tube,N.fin; rnd=random.Random(5)
STYLE=os.environ.get("HERO_STYLE","A")          # A: royal blue coat, red scarf.  B: white coat, red scarf
COAT,SHIRT,TROU,BOOT,HAIR,IRIS={"A":((.018,.095,.42),(.78,.80,.84),(.025,.035,.09),(.20,.075,.03),(.16,.060,.020),(.03,.30,.95)),"B":((.80,.81,.84),(.03,.10,.38),(.03,.045,.12),(.20,.075,.03),(.60,.30,.055),(.02,.42,.75))}[STYLE]
for k in("legs","coat","head","satchel"):
    for o in list(N.G_[k].children): bpy.data.objects.remove(o,do_unlink=True)
for o in(N.SL_R,N.SL_L,N.POCKET): bpy.data.objects.remove(o,do_unlink=True)
for o in list(N.G_["cup"].children):          # keep the teacup, lose the toy hand
    if o.data.materials and o.data.materials[0]==N.SK: bpy.data.objects.remove(o,do_unlink=True)
SK=N.SK; BK=mat("coat",COAT,.48,coat=.15); N.bump(BK,40,.12); LN=mat("gold_trim",(.95,.52,.06),.32,metal=.6); SF=mat("scarf",(.62,.018,.025),.7); N.bump(SF,70,.25); SH=mat("shirt",SHIRT,.7); N.bump(SH,60,.2)
TR=mat("trouser",TROU,.8); BT=mat("boot",BOOT,.42,coat=.4); GD=N.GD; HR=mat("hero_hair",HAIR,.45,coat=.15)
HG=mat("hair_glow",(1,.62,.14),.4); EW=mat("eye_white",(.93,.93,.95),.3); EI=mat("eye_iris",IRIS,.25,.5); PB=mat("line",(.01,.008,.012),.5)
def empty(n,p,parent=None):
    e=bpy.data.objects.new(n,None); S.collection.objects.link(e); e.location=p; e.parent=parent; return e
def box(p,s,m,parent,top=1.,bev=.035,rot=(0,0,0),topy=None):
    x,y,z=[v/2 for v in s]; ty=topy or 1.; me=bpy.data.meshes.new("b")
    v=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x*top,-y*ty,z),(x*top,-y*ty,z),(x*top,y*ty,z),(-x*top,y*ty,z)]
    me.from_pydata(v,[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]); o=bpy.data.objects.new("b",me); S.collection.objects.link(o); o.location=p; o.rotation_euler=rot; o.parent=parent
    b=o.modifiers.new("b","BEVEL"); b.width=bev; b.segments=4; return fin(o,m)
def plate(pts,y,m,parent,th=.012):
    me=bpy.data.meshes.new("p"); me.from_pydata([(x,y,z) for x,z in pts],[],[tuple(range(len(pts)))]); o=bpy.data.objects.new("p",me); S.collection.objects.link(o); o.parent=parent
    s=o.modifiers.new("s","SOLIDIFY"); s.thickness=th; s.offset=0; o.data.materials.append(m); return o
def curve(pts,r,m,parent,taper): o=tube(pts,r,m,taper); o.parent=parent; return o
def se(a,e):          # soft-square cross-section: e=2 is round, higher is squarer
    c,q=math.cos(a),math.sin(a); return math.copysign(abs(c)**(2/e),c),math.copysign(abs(q)**(2/e),q)
def loft(prof,m,parent,p=(0,0,0),e=2.6,n=48,gap=0.,solid=0,sub=1):
    """stack of (rx,ry,z[,yshift]) rings; gap opens the front, in radians"""
    v=[];f=[]; k=n if not gap else n+1
    for r in prof:
        for i in range(k):
            a=(2*math.pi*i/n) if not gap else -math.pi/2+gap/2+(2*math.pi-gap)*i/n
            x,y=se(a,e); v.append((x*r[0],y*r[1]+(r[3] if len(r)>3 else 0),r[2]))
    for h in range(len(prof)-1):
        for i in range(n): a,b=h*k+i,h*k+(i+1)%k; f.append((a,b,b+k,a+k))
    if not gap: f.append(tuple(reversed(range(k)))); f.append(tuple(range((len(prof)-1)*k,len(prof)*k)))
    me=bpy.data.meshes.new("loft"); me.from_pydata(v,[],f); o=bpy.data.objects.new("loft",me); S.collection.objects.link(o); o.parent=parent; o.location=p
    if solid: q=o.modifiers.new("t","SOLIDIFY"); q.thickness=solid; q.offset=1
    return fin(o,m,sub)
def blob(p,s,m,parent,rot=(0,0,0)): o=N.ball(p,s,m,rot,seg=32); o.parent=parent; return o
root=empty("hero",(0,0,0)); body=empty("body",(0,0,1.02),root); head=empty("h_head",(0,0,.98),body)
# legs: rounded, athletic, planted wide
LEGS=[]
for s in(-1,1):
    l=empty("leg",(s*.20,.02,1.05),root); l.rotation_euler=(0,-s*.10,0); LEGS.append((l,s))
    loft([(.10,.10,.02),(.185,.19,-.04),(.205,.215,-.20),(.185,.20,-.38),(.155,.17,-.52),(.165,.18,-.64),(.15,.16,-.76)],TR,l,e=2.3)
    loft([(.165,.18,-.60),(.185,.20,-.63),(.17,.185,-.72),(.155,.17,-.86),(.17,.20,-.96)],BT,l,e=2.4); loft([(.178,.195,-.635),(.188,.205,-.65),(.178,.195,-.675)],GD,l,e=2.4)
    blob((s*.02,-.09,-.945),(.175,.27,.105),BT,l); loft([(.185,.285,-1.045,-.08),(.19,.29,-1.02,-.08),(.18,.28,-.985,-.08)],PB,l,e=2.4)
# torso: narrow waist, broad chest
loft([(.27,.20,-.08),(.285,.205,.04),(.275,.195,.18),(.33,.225,.38),(.405,.262,.58),(.43,.265,.70),(.36,.225,.84),(.20,.16,.93),(.12,.12,.97)],SH,body,e=2.5)
for s in(-1,1): blob((s*.150,-.165,.615),(.20,.105,.155),SH,body,(0,0,s*.12))       # chest
loft([(.292,.215,-.05),(.30,.222,.0),(.292,.215,.05)],BT,body,e=2.5); box((0,-.225,0),(.13,.03,.10),GD,body,bev=.02)
# open coat
loft([(.315,.245,.0),(.315,.24,.14),(.365,.265,.36),(.455,.300,.58),(.485,.305,.72),(.40,.262,.86),(.22,.20,.95)],BK,body,e=2.5,gap=.95,solid=.03)
PIPE=[]
for s in(-1,1):
    pts=[(s*.135,-.238,.0),(s*.135,-.235,.14),(s*.16,-.262,.36),(s*.20,-.297,.58),(s*.215,-.302,.72),(s*.195,-.262,.83)]; curve(pts,.020,LN,body,None)
for z,k in((.0,1.),(.075,.93)): loft([(.15*k,.15*k,.865+z),(.235*k,.225*k,.875+z),(.272*k,.258*k,.925+z),(.235*k,.225*k,.975+z),(.15*k,.15*k,.985+z)],SF,body,e=2.1)
blob((.17,-.205,.90),(.075,.055,.070),SF,body)
TAIL=[]
for q in range(2):
    me=bpy.data.meshes.new("tail"); me.from_pydata([(0,0,0)]*30,[],[(2*k,2*k+1,2*k+3,2*k+2) for k in range(14)]); o=bpy.data.objects.new("tail",me); S.collection.objects.link(o); o.parent=body; m=o.modifiers.new("t","SOLIDIFY"); m.thickness=.018; m.offset=0; fin(o,SF,1); TAIL.append(o)
def scarf(t,w):
    """two tails stream behind his shoulder; more power, more wind"""
    for q,o in enumerate(TAIL):
        for k in range(15):
            u=k/14; a=t*(3.2+4*w)-u*4.2+q*1.3; x=.17+(1.00+.22*q+.30*w)*u+.03*math.sin(a*.8); y=.14+.42*u-.30*(1-u)**6; z=.92-(.16-.50*w+.24*q)*u**1.3+(.05+.07*w)*u*math.sin(a); h=(.070+.075*u)*(1-.55*max(0,u-.8)/.2)
            o.data.vertices[2*k].co=(x,y,z-h); o.data.vertices[2*k+1].co=(x+.02*math.sin(a),y,z+h)
        o.data.update()
# sun crest on the chest
blob((0,-.272,.60),(.048,.014,.048),LN,body)
for q in range(8): a=q*math.pi/4; box((.078*math.cos(a),-.268,.60+.078*math.sin(a)),(.034,.012,.016),LN,body,bev=.004,rot=(0,-a,0))
# coat skirt: real cloth surface, re-posed every frame
SKN,SKM=44,12; SKIRT=[]
for m,off,th in((BK,0,.02),(LN,-.014,.004)):
    o=loft([(.32,.25,-.95*k/SKM) for k in range(SKM+1)],m,body,p=(0,0,.05),e=2.5,n=SKN,gap=1.15,solid=th); SKIRT.append((o,off))
def skirt(t,w):
    for o,off in SKIRT:
        vs=o.data.vertices; q=0
        for k in range(SKM+1):
            u=k/SKM
            for i in range(SKN+1):
                a=-math.pi/2+.575+(2*math.pi-1.15)*i/SKN; x,y=se(a,2.5); fold=.035*u*math.sin(a*9)+u*u*(.02+.10*w)*math.sin(t*(3+9*w)-u*4+a*3)
                fl=.16*u+w*(.62*u**1.3); r=1+off/.3
                vs[q].co=((.32*r+fl+fold)*x,(.25*r+fl*(1.0 if y>0 else .55)+fold)*y+.05*u,-.95*u*(1-.36*w*u)+w*.10*u*math.sin(t*8+a*2)); q+=1
        o.data.update()
# arms: big shoulders, forearms, mitten hands with thumbs
ARM={}
for n,s in(("R",-1),("L",1)):
    sh=empty("sh"+n,(s*.50,.01,.74),body); el=empty("el"+n,(0,0,-.40),sh)
    blob((-s*.01,0,-.01),(.205,.205,.20),BK,sh); loft([(.10,.10,.10),(.175,.18,.04),(.185,.19,-.10),(.165,.17,-.26),(.15,.155,-.42)],BK,sh,e=2.2); blob((0,0,0),(.152,.157,.14),BK,el)
    loft([(.14,.145,.03),(.165,.17,-.10),(.155,.16,-.22),(.135,.14,-.34),(.145,.15,-.38)],BK,el,e=2.2); loft([(.148,.153,-.33),(.158,.163,-.355),(.148,.153,-.385)],LN,el,e=2.2)
    blob((0,0,-.47),(.105,.115,.115),SK,el); blob((-s*.075,-.055,-.445),(.04,.045,.065),SK,el,(.4,0,0))
    for q in range(4):
        y=-.075+.05*q; curve([(s*.035,y,-.52),(s*.030,y*1.02,-.605),(-s*.045,y,-.625),(-s*.085,y,-.575)],.031,SK,el,[1,1,.95,.75])
    ARM[n]=(sh,el)
# head: soft-square skull tapering to a sharp jaw
loft([(.135,.135,-.10),(.128,.13,.05),(.13,.13,.16)],SK,head,e=2.1)
loft([(.050,.075,.078,-.06),(.105,.155,.092,-.03),(.168,.215,.145,-.01),(.216,.248,.225),(.243,.258,.32),(.254,.262,.42),(.256,.262,.55),(.232,.235,.655),(.15,.15,.70)],SK,head,e=3.0)
for q in(-1,1): blob((q*.258,.03,.355),(.024,.045,.062),SK,head)
def FYx(x,z):          # front surface of the face, so features hug it
    rx,ry,sh=.256,.262,0.
    if z<.32: u=max(0,(z-.145)/.175); rx,ry,sh=.168+.075*u,.215+.043*u,-.01*(1-u)
    return sh-ry*(1-min(.97,abs(x)/rx)**3)**(1/3)
def face(P,m,lift,s=1):
    out=[]
    for k,(x,z) in enumerate(P):                       # subdivide edges so plates bend round the cheek
        x2,z2=P[(k+1)%len(P)]
        for h in range(4): out.append((s*(x+(x2-x)*h/4),z+(z2-z)*h/4))
    me=bpy.data.meshes.new("f"); me.from_pydata([(x,FYx(x,z)-lift,z) for x,z in out],[],[tuple(range(len(out)))]); o=bpy.data.objects.new("f",me); S.collection.objects.link(o); o.parent=head; q=o.modifiers.new("s","SOLIDIFY"); q.thickness=.006; q.offset=0; o.data.materials.append(m); return o
def lidz(x): return .362+.036*math.sin(math.pi*min(1,max(0,(x-.040)/.200)))**.7+.075*max(0,x-.05)
def oval(cx,cz,rx,ry): return [(cx+rx*math.cos(a),min(cz+ry*math.sin(a),lidz(cx+rx*math.cos(a)))) for a in [2*math.pi*k/22 for k in range(22)]]
EYE=[];LIDS=[]; GL=mat("eye_glint",(1,1,1),.2,3)
for s in(-1,1):
    top=[(x,lidz(x)) for x in(.050,.070,.095,.13,.165,.192,.217)]
    EYE.append(face(top+[(.210,.348),(.184,.324),(.140,.312),(.097,.317),(.064,.340)],EW,.004,s))
    EYE.append(face(oval(.136,.362,.045,.050),EI,.009,s)); EYE.append(face(oval(.136,.362,.021,.027),PB,.013,s))
    face([(.044,.366)]+[(x,z-.003) for x,z in top]+[(.240,.396),(.222,.412),(.192,.424),(.165,.427),(.13,.423),(.095,.411),(.064,.390)],PB,.016,s)
    face([(.108,.313),(.140,.308),(.182,.318),(.140,.304)],PB,.010,s)
    face([(.042,.440),(.046,.466),(.110,.492),(.175,.506),(.246,.486),(.175,.482),(.110,.468)],HR,.014,s)
    LIDS.append(face([(.050,.375)]+[(x,z+.012) for x,z in top]+[(.218,.344),(.187,.318),(.140,.306),(.093,.311),(.058,.336)],SK,.024,s)); LIDS.append(face([(.056,.352),(.095,.334),(.140,.328),(.185,.335),(.224,.356),(.185,.323),(.140,.314),(.095,.321)],PB,.031,s))
for s in(-1,1): EYE.append(face([(s*.136+.006,.388),(s*.136+.022,.388),(s*.136+.022,.371),(s*.136+.006,.371)],GL,.019))
blob((0,-.256,.290),(.017,.020,.019),SK,head); blob((0,-.246,.322),(.013,.017,.052),SK,head)
SMK=curve([(x,FYx(x,z)-.001,z) for x,z in((-.080,.214),(-.040,.196),(.0,.190),(.040,.196),(.080,.214))],.0065,PB,head,[.35,1,1,1,.35])
TALK=blob((.012,-.232,.200),(.040,.016,.022),PB,head)
# hair: layered strands swept to one side, a few falling over one eye
SPK=[]; hq=random.Random(9)
def spike(b,t,r,m=HR,bend=.06):
    b,t=Vec(b),Vec(t); mid=b.lerp(t,.52)+Vec((0,-.03,bend)); o=curve([(0,0,0),tuple(mid-b),tuple(t-b)],r,m,head,[1,.74,.02]); o.location=b; o.scale=(1,1,1); SPK.append((o,b,t)); return o
blob((0,.035,.615),(.272,.268,.175),HR,head); blob((0,.12,.45),(.272,.20,.25),HR,head)
FR=[(-.23,-.15,-.30,-.30,.40,.055),(-.18,-.20,-.225,-.345,.375,.055),(-.12,-.23,-.165,-.365,.345,.058),(-.06,-.245,-.085,-.375,.42,.055),(.00,-.245,-.005,-.375,.475,.052),(.06,-.24,.085,-.365,.50,.052),(.12,-.225,.175,-.345,.50,.052),(.18,-.19,.255,-.30,.47,.052),(.23,-.13,.305,-.21,.42,.050)]
for x,y,tx,ty,tz,r in FR: spike((x,y,.69),(tx+.05,ty,.545+.035*math.sin(x*23)),r*1.08,bend=.12)
for s in(-1,1): spike((s*.245,-.06,.60),(s*.285,-.12,.27),.042,bend=.02); spike((s*.25,.06,.58),(s*.33,.08,.30),.05,bend=.03)
for ring,(z0,y0,n,rad,out,up) in enumerate(((.70,-.10,7,.20,.17,.23),(.735,.02,7,.15,.15,.32),(.74,.14,7,.20,.19,.23))):
    for k in range(n):
        u=-1+2*k/(n-1); q=hq.uniform(-.03,.03); spike((u*rad,y0,z0-.05*u*u),(u*(rad+out)+.07+q,y0+(ring-1)*.13+q,z0+up*(1-.55*u*u)+q),.075,bend=.05)
STREAK=curve([(0,0,0),(-.030,-.115,.02),(-.045,-.150,-.13)],.036,HG,head,[1,.85,.02]); STREAK.location=(-.045,-.235,.715)
# aura shells: streaks of light scrolling upward
AURA=[]
def aura(prof,c1,c2,strength,scale,seed):
    o=N.lathe(prof,mat("tmp"+str(seed),(1,1,1)),n=64,sub=1); m=bpy.data.materials.new("aura"); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); nn=t.nodes.new; L=t.links.new
    co=nn("ShaderNodeTexCoord"); mp=nn("ShaderNodeMapping"); mp.inputs["Scale"].default_value=(scale,scale,scale*.22); no=nn("ShaderNodeTexNoise"); no.inputs["Detail"].default_value=3; no.inputs["Distortion"].default_value=.6
    sx=nn("ShaderNodeSeparateXYZ"); mr=nn("ShaderNodeMapRange"); mr.inputs["From Min"].default_value=0; mr.inputs["From Max"].default_value=prof[-1][1]; mr.inputs["To Min"].default_value=.16; mr.inputs["To Max"].default_value=-.30
    ad=nn("ShaderNodeMath"); ad.operation="ADD"; rp=nn("ShaderNodeMapRange"); rp.inputs["From Min"].default_value=.50; rp.inputs["From Max"].default_value=.74
    mu=nn("ShaderNodeMath"); mu.operation="MULTIPLY"; mu.inputs[1].default_value=1; cr=nn("ShaderNodeMix"); cr.data_type="RGBA"; cr.inputs[6].default_value=(*c1,1); cr.inputs[7].default_value=(*c2,1)
    em=nn("ShaderNodeEmission"); em.inputs["Strength"].default_value=strength; tr=nn("ShaderNodeBsdfTransparent"); mx=nn("ShaderNodeMixShader"); ou=nn("ShaderNodeOutputMaterial")
    L(co.outputs["Object"],mp.inputs[0]); L(mp.outputs[0],no.inputs["Vector"]); L(co.outputs["Object"],sx.inputs[0]); L(sx.outputs[2],mr.inputs[0]); L(no.outputs[0],ad.inputs[0]); L(mr.outputs[0],ad.inputs[1]); L(ad.outputs[0],rp.inputs[0]); L(rp.outputs[0],mu.inputs[0])
    L(rp.outputs[0],cr.inputs[0]); L(cr.outputs[2],em.inputs[0]); L(mu.outputs[0],mx.inputs[0]); L(tr.outputs[0],mx.inputs[1]); L(em.outputs[0],mx.inputs[2]); L(mx.outputs[0],ou.inputs[0])
    N.cut(o,lambda c:c.y<(.12 if seed==1 else .30)); o.data.materials.clear(); o.data.materials.append(m); o.visible_shadow=False; AURA.append((o,mp,mu,seed))
aura([(.95,0),(1.05,.5),(1.00,1.3),(.85,2.2),(.55,3.2),(.15,4.4)],(1,.20,.01),(1,.55,.08),3.4,2.6,1)
aura([(1.35,0),(1.45,.6),(1.30,1.6),(1.05,2.8),(.6,4.2),(.1,5.6)],(.02,.22,1),(.20,.65,1),2.0,1.9,2)
# rubble that lifts off the street
RB=[]; RM=mat("rubble",(.05,.055,.09),.6)
for k in range(46):
    a=rnd.uniform(0,6.28); r=rnd.uniform(1.0,3.0)
    if math.sin(a)<0 and abs(math.cos(a)*r)<1.15: a=-a
    s=rnd.uniform(.04,.17); o=box((r*math.cos(a),r*math.sin(a)*.8,0),(s,s*.8,s*.7),RM,None,bev=.008); RB.append((o,Vec(o.location),rnd.uniform(.6,2.6),rnd.uniform(-3,3),rnd.random()))
gl=bpy.data.lights.new("power",'POINT'); gl.color=(1,.55,.15); gl.shadow_soft_size=.5; PWR=bpy.data.objects.new("power",gl); S.collection.objects.link(PWR); PWR.location=(0,-1.1,.35)
AREA=[(o,o.data.energy) for o in S.objects if o.type=='LIGHT' and o.data.type=='AREA']; CUPL=[o for o in S.objects if o.type=='LIGHT' and o.data.type=='POINT' and o is not PWR][0]
_arcs=[]
def arcs(t,n):
    while _arcs: o=_arcs.pop(); d=o.data; bpy.data.objects.remove(o); bpy.data.curves.remove(d)
    q=random.Random(int(t*12+.01))
    for _ in range(n):
        c=bpy.data.curves.new("arc",'CURVE'); c.dimensions='3D'; c.bevel_depth=.011; s=c.splines.new('POLY'); s.points.add(7); a=q.uniform(0,6.28); z=q.uniform(.15,1.0); r=q.uniform(.7,1.1)
        for i in range(8): s.points[i].co=((r+q.uniform(-.14,.14))*math.cos(a+i*.17),-abs((r+q.uniform(-.1,.1))*math.sin(a+i*.17))*.8,z+i*.10+q.uniform(-.09,.09),1); s.points[i].radius=math.sin((i+.5)/8*3.14)
        o=bpy.data.objects.new("arc",c); S.collection.objects.link(o); c.materials.append(N.EL); _arcs.append(o)
def aim(sh,el,S,T,L1,L2,pole):
    """two-bone arm: shoulder at S reaches T, elbow drifts toward pole. Rotations are in the parent's space"""
    S,T=Vec(S),Vec(T); d=T-S; D=min(d.length,(L1+L2)*.995); u=d.normalized(); a=(L1*L1-L2*L2+D*D)/(2*D); h=math.sqrt(max(0,L1*L1-a*a)); p=Vec(pole); p=(p-u*p.dot(u)).normalized(); E=S+u*a+p*h
    q1=Vec((0,0,-1)).rotation_difference(E-S); q2=Vec((0,0,-1)).rotation_difference(S+u*D-E)
    for o in(sh,el): o.rotation_mode='QUATERNION'
    sh.rotation_quaternion=q1; el.rotation_quaternion=q1.inverted()@q2
def pose(t,power=0.,sip=0.,tilt=0.,turn=0.,blink=0.,dark=0.,eye=0.,hot=0.,lift=None,talk=False,walk=None,y=0.,left=None):
    """power 0-1 drives hair, coat, aura, rubble and light together"""
    w=power; br=.008*math.sin(t*3); body.scale=(1+br*.6,1,1+br); body.rotation_euler=(-.05*w,0,0); head.rotation_euler=(tilt,0,turn)
    for l in LIDS: l.hide_render=blink<.5
    for l in EYE: l.hide_render=blink>=.5
    for k,(o,b,tp) in enumerate(SPK): o.rotation_euler=((.30 if tp.z<.7 else .12)*w*(-1 if tp.y<0 else 1)*1.0+.10*w*math.sin(t*17+k),.08*w*math.sin(t*14+k*2),0); o.scale=(1,1,1+.35*w) if tp.z>.7 else (1,1,1-.28*w)
    STREAK.rotation_euler=(-.8*w,0,0)
    skirt(t,w); scarf(t,w)
    shR,elR=ARM["R"]; shL,elL=ARM["L"]
    TALK.hide_render=not talk; SMK.hide_render=talk; TALK.scale=(.034+.010*math.sin(t*9),.016,.010+.020*abs(math.sin(t*11)))
    root.location=(0,y,0); sw=0 if walk is None else math.sin(walk*math.pi)
    for l,sd in LEGS: l.rotation_euler=(.46*sw*sd,-sd*(.10 if walk is None else .03),0)
    if walk is not None: root.location.z=-.06*abs(sw)+.0; body.rotation_euler=(.02,0,.07*sw); body.scale=(1,1,1)
    c0=Vec((-.13,-.60,.80)).lerp(Vec((.0,-.435,.985)),sip)+Vec((0,0,.004*math.sin(t*3)))                       # cup, in body space
    aim(shR,elR,(-.50,.01,.74),c0+Vec((-.190,-.045,.075)),.40,.60,(-.55,.15,-1))      # fingertips go through the handle
    if left is None: shL.rotation_mode=elL.rotation_mode='XYZ'; shL.rotation_euler=(.06+.10*w-(.35*sw),-.20-.22*w,0); elL.rotation_euler=(-.30-.30*w,0,0)
    else: aim(shL,elL,(.50,.01,.74),left,.40,.58,(.6,.1,-1))
    bpy.context.view_layer.update(); c=N.G_["cup"]; c.location=body.matrix_world@c0; c.scale=(1.05,)*3; c.rotation_mode='QUATERNION'; c.rotation_quaternion=Quat((1,0,0),-.42*max(0,sip-.55)/.45)@Quat((0,0,1),math.pi+.32)      # handle faces the hand, rim tips toward his mouth
    st=N.G_["steam"]; st.location=c.location+Vec((0,0,.15)); st.scale=(1,1,1+.8*hot); CUPL.location=c.location+Vec((0,-.05,.3)); CUPL.data.energy=(4+26*hot)
    N.TEA.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=2.5+22*hot
    e=EI.node_tree.nodes["Principled BSDF"].inputs; g=max(eye,w); e["Emission Strength"].default_value=.5+5*g
    ew=EW.node_tree.nodes["Principled BSDF"].inputs; ew["Emission Color"].default_value=(.55,.80,1,1); ew["Emission Strength"].default_value=.55*g
    for o,mp,mu,sd in AURA: o.hide_render=w<.03; o.scale=(.75+.35*w,)*2+(.40+.95*w,); mp.inputs["Location"].default_value=(sd*3.1,0,-t*(1.6+.6*sd)); mu.inputs[1].default_value=min(1,w*1.25)*(.62 if sd==1 else .45)
    for o,p,h,sp,ph in RB: u=min(1,max(0,(lift if lift is not None else w)*1.5-ph*.5)); o.hide_render=u<=0; o.location=(p.x,p.y,.06+h*u*(1+.08*math.sin(t*4+ph*9))); o.rotation_euler=(sp*u*2+t*sp*.5*u,sp*u,t*sp*.3)
    PWR.data.energy=70*w; HR.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value=(1,.42,.04,1); h=max(0,min(1,(w-.35)/.5)); hi=HR.node_tree.nodes["Principled BSDF"].inputs; hi["Emission Strength"].default_value=.26*h; hi["Base Color"].default_value=(*[a+(b-a)*h for a,b in zip(HAIR,(.96,.55,.07))],1); 
    for o,en in AREA: o.data.energy=en*(1-.93*dark)
