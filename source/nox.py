"""Nox hero model + key art. usage: python nox.py out.png scale samples [blendfile]"""
import bpy, sys, math, random
from mathutils import Vector
MAIN=__name__=="__main__"
out,scale,samples=(sys.argv[1],int(sys.argv[2]),int(sys.argv[3])) if MAIN else ("",40,8)
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
_done=set(); G_={}; LID=[]; LASH=[]; IRIS=[]; BROW=[]
def grp(name,pivot=(0,0,0)):
    """parent everything created since the last call to an empty, so animate.py can pose it"""
    e=bpy.data.objects.new(name,None); S.collection.objects.link(e); e.location=pivot; e["rest"]=pivot
    for o in list(S.objects):
        if o.name not in _done and o is not e and o.parent is None: o.parent=e; o.matrix_parent_inverse.identity(); o.location=Vector(o.location)-Vector(pivot)
        _done.add(o.name)
    G_[name]=e; return e
def mat(n,c,r=.5,e=0,coat=0,metal=0,sss=0,alpha=1):
    m=bpy.data.materials.new(n); m.use_nodes=True; p=m.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1); p["Roughness"].default_value=r; p["Metallic"].default_value=metal
    p["Coat Weight"].default_value=coat; p["Subsurface Weight"].default_value=sss; p["Alpha"].default_value=alpha
    if e: p["Emission Color"].default_value=(*c,1); p["Emission Strength"].default_value=e
    return m
def bump(m,scale,st,kind="ShaderNodeTexNoise"):
    t=m.node_tree; n=t.nodes.new(kind); n.inputs["Scale"].default_value=scale; b=t.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value=st; b.inputs["Distance"].default_value=.02
    t.links.new(n.outputs[0],b.inputs["Height"]); t.links.new(b.outputs[0],t.nodes["Principled BSDF"].inputs["Normal"])
Y=mat("raincoat",(.95,.50,.02),.28,coat=.6); bump(Y,5,.25)
YD=mat("lining",(.30,.10,.02),.7); SK=mat("skin",(.62,.33,.20),.5,sss=.15); HR=mat("hair",(.025,.02,.05),.45)
TE=mat("boots",(.01,.20,.22),.25,coat=.8); DK=mat("trousers",(.03,.035,.07),.8); WH=mat("china",(.9,.88,.82),.15,coat=1)
GD=mat("brass",(.9,.55,.15),.25,metal=1); LE=mat("leather",(.16,.06,.03),.55); EY=mat("eye",(.93,.92,.88),.2,coat=1)
IR=mat("iris",(.95,.42,.03),.2,.6); PU=mat("pupil",(.005,.005,.01),.1,coat=1); MO=mat("mouth",(.10,.02,.02),.6)
TEA=mat("tea",(1,.35,.05),.1,2.5); BLUE=mat("china_blue",(.03,.12,.5),.2,coat=1)
def fin(o,m,sub=0,parent=True):
    o.data.materials.append(m)
    if o.type=='MESH':
        for p in o.data.polygons: p.use_smooth=True
    if sub: a=o.modifiers.new("s","SUBSURF"); a.levels=a.render_levels=sub
    return o
def ball(p,s,m,rot=(0,0,0),seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,location=p,rotation=rot); o=bpy.context.object; o.scale=s; return fin(o,m)
def lathe(prof,m,p=(0,0,0),n=48,sub=1,solid=0,fold=0):
    v=[];f=[]
    for r,z in prof:
        for i in range(n):
            a=2*math.pi*i/n; q=r*(1+fold*max(0,(prof[-1][1]-z))*math.sin(a*7+.6)); v.append((q*math.cos(a),q*math.sin(a),z))
    for j in range(len(prof)-1):
        for i in range(n): f.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    me=bpy.data.meshes.new("l"); me.from_pydata(v,[],f); o=bpy.data.objects.new("l",me); S.collection.objects.link(o); o.location=p
    if solid: a=o.modifiers.new("t","SOLIDIFY"); a.thickness=solid
    return fin(o,m,sub)
def tube(pts,r,m,taper=None,cyc=False):
    c=bpy.data.curves.new("c",'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=8; c.resolution_u=16; c.use_fill_caps=True
    s=c.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1); s.use_cyclic_u=cyc
    for i,(b,p) in enumerate(zip(s.bezier_points,pts)):
        b.co=p; b.handle_left_type=b.handle_right_type='AUTO'; b.radius=taper[i] if taper else 1
    o=bpy.data.objects.new("c",c); S.collection.objects.link(o); c.materials.append(m); return o
def cut(o,test):
    import bmesh; b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b,geom=[f for f in b.faces if test(f.calc_center_median())],context='FACES'); b.to_mesh(o.data); b.free()
# legs, boots
for x in(-.21,.21):
    tube([(x,0,.25),(x,0,.62)],.13,DK)
    lathe([(.17,.03),(.18,.12),(.165,.3),(.175,.40),(.185,.42)],TE,(x,0,0),solid=.02); ball((x,-.10,.11),(.175,.25,.12),TE)
    lathe([(.20,0),(.205,.05)],PU,(x,-.0,0),solid=.02); ball((x,-.10,.035),(.19,.27,.045),PU)
grp("legs")
# coat
lathe([(.63,.44),(.625,.47),(.56,.70),(.47,.98),(.38,1.18),(.27,1.30),(.15,1.35)],Y,solid=.025,sub=2,fold=.10)
tube([(0,-.60,.50),(0,-.55,.72),(0,-.465,.98),(0,-.37,1.19)],.014,YD)
for z,y in((.66,-.575),(.86,-.515),(1.05,-.45)): ball((.075,y,z),(.035,.018,.035),GD)
grp("coat")
# head
HZ=1.60
h=ball((0,0,HZ),(.43,.39,.385),SK); ball((0,-.385,HZ-.065),(.035,.035,.028),SK)
for s in(-1,1):
    e=(s*.165,-.315,HZ+.005); ball(e,(.105,.062,.105),EY); ball((s*.158,-.365,HZ-.022),(.060,.024,.066),IR); IRIS.append(bpy.context.object); ball((s*.156,-.383,HZ-.024),(.031,.014,.037),PU); IRIS.append(bpy.context.object)
    ball((s*.156+.02,-.397,HZ-.008),(.010,.005,.010),mat("glint",(1,1,1),.2,4)); IRIS.append(bpy.context.object)
    lid=ball((e[0],e[1]-.004,e[2]),(.113,.078,.113),SK,rot=(math.radians(0),s*math.radians(7),0)); cut(lid,lambda c:c.z<.10); LID.append(lid)
    LASH.append(tube([(s*.255,-.355,HZ+.012-.012),(s*.165,-.402,HZ+.010),(s*.07,-.378,HZ+.012+.012)],.0085,HR))
    BROW.append(tube([(s*.27,-.315,HZ+.150),(s*.17,-.365,HZ+.172),(s*.08,-.385,HZ+.150)],.017,HR,[.5,1,.7]))
MOUTH=tube([(-.055,-.372,HZ-.172),(.01,-.375,HZ-.180),(.075,-.362,HZ-.155)],.009,MO,[.5,1,.6])
# hood: open sphere, pulled to a soft point behind
hd=ball((0,.05,HZ+.03),(1,1,1),Y,seg=64)
for v in hd.data.vertices:
    c=v.co; k=max(0,c.z)*max(0,c.y+.35); c.x*=.535; c.y*=.50; c.z*=.52; c.z+=.20*k*k; c.y+=.22*k*k
cut(hd,lambda c:c.y<-.12 and (c.x/.40)**2+((c.z+.02)/.40)**2<1)
a=hd.modifiers.new("t","SOLIDIFY"); a.thickness=.035; a=hd.modifiers.new("s","SUBSURF"); a.levels=a.render_levels=1
rim=[]
for i in range(20):
    t=2*math.pi*i/20; x=.405*math.cos(t); z=.405*math.sin(t)-.02
    q=1-(x/.535)**2-(z/.52)**2; rim.append((x,.05-.50*math.sqrt(max(q,.02)),HZ+.03+z))
tube(rim,.030,Y,cyc=True)
# fringe
for x0,x1,l,w in((-.30,-.33,.15,.05),(-.21,-.25,.17,.06),(-.11,-.12,.16,.065),(.0,.03,.19,.07),(.10,.14,.15,.065),(.20,.25,.18,.06),(.30,.34,.14,.05)):
    tube([(x0*.8,-.27,HZ+.385),(x0*1.0,-.385,HZ+.29),(x1,-.385+abs(x1)*.22,HZ+.36-l)],w,HR,[.75,1,.02])
grp("head",(0,0,1.3))
# arms: one hand lifts the tea, the other rests in a pocket
A=[(-.30,-.02,1.20),(-.55,-.10,.98),(-.42,-.46,.93),(-.25,-.60,1.06)]
SL_R=tube(A,.125,Y,[.9,1.05,1.05,1.15]); _done.add(SL_R.name); ball((-.215,-.635,1.10),(.085,.08,.085),SK)
SL_L=tube([(.30,0,1.20),(.56,.0,.98),(.60,-.16,.78),(.44,-.40,.70)],.125,Y,[.9,1.05,1.05,1.1]); _done.add(SL_L.name)
POCKET=tube([(.24,-.565,.735),(.36,-.525,.745),(.50,-.42,.755)],.022,YD); _done.add(POCKET.name)
C=(-.14,-.76,1.08)
lathe([(.0,.0),(.045,.0),(.05,.012),(.085,.05),(.112,.11),(.12,.165)],WH,C,solid=.010); lathe([(.1195,.140),(.1215,.150)],BLUE,C,solid=.004)
lathe([(.001,.135),(.108,.135)],TEA,C,sub=0); 
bpy.ops.mesh.primitive_torus_add(location=(C[0]+.135,C[1],C[2]+.09),rotation=(math.pi/2,0,0),major_radius=.045,minor_radius=.012); fin(bpy.context.object,WH)
for k in range(3): ball((C[0]-.105+.012*k,C[1]-.055+.035*0,C[2]+.05+.045*k),(.04,.03,.024),SK)
grp("cup",C)
ST=mat("steam",(1,.80,.62),1,.9,alpha=.13)
for k,(dx,hh) in enumerate(((-.10,.30),(-.05,.38),(-.01,.24))):
    tube([(C[0]+dx,C[1],C[2]+.15),(C[0]+dx-.07,C[1],C[2]+.15+hh*.3),(C[0]+dx-.04,C[1],C[2]+.15+hh*.65),(C[0]+dx-.15,C[1],C[2]+.15+hh)],.022,ST,[.4,1,1.2,.1])
grp("steam",(C[0],C[1],C[2]+.15))
# satchel
bpy.ops.mesh.primitive_cube_add(location=(.62,.06,.62)); o=bpy.context.object; o.scale=(.10,.22,.17); o.rotation_euler=(0,-.14,0); b=o.modifiers.new("b","BEVEL"); b.width=.05; b.segments=5; fin(o,LE)
tube([(.62,-.05,.78),(.44,-.33,1.03),(.12,-.375,1.20),(-.20,-.26,1.29)],.022,LE); ball((.725,-.02,.62),(.02,.04,.04),GD)
grp("satchel")
# --- world: blacked-out street, wet cobbles
G=mat("cobbles",(.018,.022,.045),.16); t=G.node_tree
vo=t.nodes.new("ShaderNodeTexVoronoi"); vo.feature='DISTANCE_TO_EDGE'; vo.inputs["Scale"].default_value=210
rp=t.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[1].position=.14; bp=t.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value=.35; bp.inputs["Distance"].default_value=.05
t.links.new(vo.outputs[0],rp.inputs[0]); t.links.new(rp.outputs[0],bp.inputs["Height"]); t.links.new(bp.outputs[0],t.nodes["Principled BSDF"].inputs["Normal"])
co=t.nodes.new("ShaderNodeTexCoord"); t.links.new(co.outputs["UV"],vo.inputs["Vector"])
bpy.ops.mesh.primitive_plane_add(size=60,location=(0,15,0)); fin(bpy.context.object,G)
BU=mat("wall",(.022,.026,.06),.7); RF=mat("roof",(.012,.013,.035),.5); WIN=[]; WD=mat("dead_window",(.004,.006,.02),.08,coat=1)
for s in(-1,1):
    y=2.5
    for k in range(5):
        w=random.uniform(2,2.8); hgt=random.uniform(3.2,5.2); x=s*(2.7+random.uniform(0,.5)+1.2)
        bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y+w/2,hgt/2)); o=bpy.context.object; o.scale=(2.4,w*.96,hgt); fin(o,BU)
        bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=1.95,depth=1.6,location=(x,y+w/2,hgt+.8),rotation=(0,0,math.pi/4)); fin(bpy.context.object,RF)
        for p in bpy.context.object.data.polygons: p.use_smooth=False
        for z in(1.2,2.5,3.7):
            if z<hgt-.6:
                bpy.ops.mesh.primitive_cube_add(size=1,location=(x-s*1.2,y+w/2,z)); o=bpy.context.object; o.scale=(.06,.7,.8); fin(o,WD); WIN.append(o)
        y+=w
grp("street")
# --- the Storm
CL=mat("storm",(.045,.04,.10),.95); bump(CL,3,.5); EL=mat("lightning",(.72,.80,1),.3,38); MT=mat("maw",(.35,.45,1),.5,5)
for k in range(95):
    a=random.uniform(0,2*math.pi); r=random.random()**.5; x=6.3*r*math.cos(a); z=9.6+4.1*r*math.sin(a); d=1.2+1.3*random.random()
    ball((x,20+random.uniform(-.5,1.5)-1.8*(1-r),z),(d,d,d*.9),CL,seg=24)
for s in(-1,1):       # brow + slanted eye
    if s<0: grp("clouds",(0,20,9.6))
    me=bpy.data.meshes.new("e"); P=[(.55,-.55),(2.7,.45),(2.35,-.75),(1.3,-1.05)]
    me.from_pydata([(s*x,0,z) for x,z in P],[],[(0,1,2,3)]); o=bpy.data.objects.new("e",me); S.collection.objects.link(o); o.location=(0,15.0,10.9); o.data.materials.append(EL)
    for k in range(5): u=k/4; ball((s*(.5+2.5*u),15.3,10.75+1.25*u),(.75,.6,.5),CL,seg=24)
    grp("eyeL" if s<0 else "eyeR",(s*1.8,15,10.4))
J=[(-2.7,8.1),(-2.0,7.3),(-1.5,8.0),(-.9,7.0),(-.3,7.9),(.35,6.9),(.9,7.9),(1.5,7.2),(2.0,8.0),(2.7,8.2),(1.9,8.55),(1.2,8.2),(.6,8.75),(0,8.25),(-.7,8.8),(-1.2,8.3),(-1.9,8.6)]
me=bpy.data.meshes.new("maw"); me.from_pydata([(x,0,z) for x,z in J],[],[tuple(range(len(J)))]); o=bpy.data.objects.new("maw",me); S.collection.objects.link(o); o.location=(0,14.9,0); me.materials.append(MT); grp("maw",(0,14.9,7.9))
def bolt(p,q,r,n=9,br=True):
    p,q=Vector(p),Vector(q); c=bpy.data.curves.new("b",'CURVE'); c.dimensions='3D'; c.bevel_depth=r; s=c.splines.new('POLY'); s.points.add(n)
    for i in range(n+1):
        u=i/n; v=p.lerp(q,u)+Vector((random.uniform(-1,1),0,random.uniform(-.3,.3)))*(.5 if 0<i<n else 0); s.points[i].co=(*v,1); s.points[i].radius=1-.6*u
        if br and i in(3,5): bolt(v,v+Vector((random.choice((-1,1))*1.4,0,-1.6)),r*.5,4,False)
    o=bpy.data.objects.new("b",c); S.collection.objects.link(o); c.materials.append(EL)
bolt((-4.0,17,8.5),(-2.1,17,.6),.05); bolt((4.4,17,9),(2.0,17,1.2),.045)
grp("bolts")
# rain
RN=mat("rain",(.6,.7,1),.3,.7,alpha=.30)
for k in range(260):
    y=random.uniform(-3.5,9); w=.6+.28*(y+6.5); x=random.uniform(-w,w); z=random.uniform(0,6)
    if y<.6 and abs(x)<.75: continue
    l=random.uniform(.12,.3); c=tube([(x,y,z),(x+.03,y,z-l)],.0035,RN)
grp("rain")
# lights
def area(p,tg,size,e,c):
    l=bpy.data.lights.new("a",'AREA'); l.size=size; l.energy=e; l.color=c; o=bpy.data.objects.new("a",l); S.collection.objects.link(o); o.location=p; o.rotation_euler=(Vector(tg)-Vector(p)).to_track_quat('-Z','Y').to_euler()
area((-2.6,-4.2,3.0),(0,0,1.3),1.8,150,(1,.80,.60)); area((2.6,-3.2,1.6),(0,0,1.2),2.2,45,(.45,.55,1))
area((1.9,2.6,3.6),(0,0,1.3),1.2,420,(.50,.55,1)); area((-2.0,2.6,3.2),(0,0,1.3),1.2,330,(.62,.42,1)); area((0,9,3),(0,18,9.5),6,900,(.40,.36,1))
l=bpy.data.lights.new("cup",'POINT'); l.energy=5; l.color=(1,.5,.15); l.shadow_soft_size=.08; o=bpy.data.objects.new("cup",l); S.collection.objects.link(o); o.location=(C[0],C[1],C[2]+.28)
W=bpy.data.worlds.new("w"); S.world=W; W.use_nodes=True; W.node_tree.nodes["Background"].inputs[0].default_value=(.012,.014,.05,1); W.node_tree.nodes["Background"].inputs[1].default_value=1
# camera
cd=bpy.data.cameras.new("cam"); cam=bpy.data.objects.new("cam",cd); S.collection.objects.link(cam); S.camera=cam; cd.lens=48; cam.location=(.12,-6.0,.75)
cam.rotation_euler=(Vector((0,0,1.72))-cam.location).to_track_quat('-Z','Y').to_euler(); cd.dof.use_dof=True; cd.dof.focus_distance=5.55; cd.dof.aperture_fstop=1.6
R=S.render; R.engine='CYCLES'; S.cycles.device='CPU'; S.cycles.samples=samples; S.cycles.use_denoising=True; S.cycles.max_bounces=6; S.cycles.sample_clamp_indirect=4
R.resolution_x,R.resolution_y=1080,1920; R.resolution_percentage=scale; R.filepath=out
try: S.view_settings.look='AgX - Medium High Contrast'
except Exception as ex: print(ex)
if MAIN and len(sys.argv)>4: bpy.ops.wm.save_as_mainfile(filepath=sys.argv[4])
if MAIN: bpy.ops.render.render(write_still=True)
