"""Episode 2 "It Eats the Light": 16 s aura edit. usage: python aura.py outdir width samples start end | list t1,t2
Instanced rain/sparks/shards/lamps (geometry nodes), generated PBR maps, image-based lighting, rippled mirror water,
alpha-textured flames and railings, volumetric shafts, shutter motion blur and HDR bloom before tone mapping."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,math,random,numpy as np,hero as H,nox as N
from mathutils import Vector as Vec, noise as mn
S=bpy.context.scene; FPS=24; g=N.G_; mat,loft,blob,empty,tube=N.mat,H.loft,H.blob,H.empty,N.tube
cl=lambda x:max(0.,min(1.,x)); ramp=lambda t,a,b:cl((t-a)/(b-a))
def ease(t,a,b): u=ramp(t,a,b); return u*u*(3-2*u)
mix=lambda a,b,u:tuple(x+(y-x)*u for x,y in zip(a,b))
rng=np.random.default_rng(3); rnd=random.Random(3)
for k in("street","clouds","eyeL","eyeR","maw","bolts","rain"):
    for o in list(g[k].children): bpy.data.objects.remove(o,do_unlink=True)
# ---------------------------------------------------------------- generated texture maps
def image(name,a,data=True,flt=False):
    h,w=a.shape[:2]; im=bpy.data.images.new(name,w,h,alpha=True,float_buffer=flt)
    if data: im.colorspace_settings.name="Non-Color"
    b=np.ones((h,w,4),np.float32); b[...,:a.shape[2]]=a; im.pixels.foreach_set(b.ravel()); im.update(); im.pack(); return im
def tnoise(n,cells,seed,octs=4):                      # tileable value noise
    r=np.random.default_rng(seed); out=np.zeros((n,n)); amp=1; tot=0
    for o in range(octs):
        c=cells*2**o; q=r.random((c,c)); x=np.arange(n)*c/n; i=x.astype(int); f=x-i; f=f*f*(3-2*f); j=(i+1)%c
        a=q[np.ix_(i,i)]*(1-f)+q[np.ix_(i,j)]*f; b=q[np.ix_(j,i)]*(1-f)+q[np.ix_(j,j)]*f; out+=amp*(a*(1-f[:,None])+b*f[:,None]); tot+=amp; amp*=.5
    return out/tot
def normals(h,k):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*k; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*k; z=np.ones_like(h); l=np.sqrt(dx*dx+dy*dy+1); return np.stack([-dx/l,-dy/l,z/l],-1)*.5+.5
def bricks(n=1024,rows=16,cols=8):
    y,x=np.mgrid[0:n,0:n]/n; r=np.floor(y*rows); xx=(x*cols+.5*(r%2))%cols; c=np.floor(xx); fx,fy=xx-c,(y*rows)%1
    d=np.minimum(np.minimum(fx,1-fx)*2.0,np.minimum(fy,1-fy)); e=np.clip((d-.05)/.10,0,1); tone=np.random.default_rng(1).random((rows,cols))[r.astype(int),c.astype(int)]; f=tnoise(n,16,2)
    h=e*(.75+.25*tone)+.22*f; col=np.array([.075,.060,.085])*(.55+.9*tone[...,None])*(.6+.8*f[...,None]); col=np.where(e[...,None]>.5,col,np.array([.03,.03,.04])); return col,h,np.clip(.42+.35*f+.2*(1-e),0,1)
def cobbles(n=1024,k=14):
    r=np.random.default_rng(6); p=(np.stack(np.meshgrid(np.arange(k),np.arange(k)),-1).reshape(-1,2)+.5+.32*(r.random((k*k,2))*2-1))/k; y,x=np.mgrid[0:n,0:n]/n
    from scipy.spatial import cKDTree
    q=np.concatenate([p+[a,b] for a in(-1,0,1) for b in(-1,0,1)]); d,_=cKDTree(q).query(np.stack([x,y],-1).reshape(-1,2),k=2); e=((d[:,1]-d[:,0])*k).reshape(n,n); return np.clip(e/.45,0,1)**.6+.12*tnoise(n,24,8)
def pbr(name,col,nrm,rgh,scale,nst=1.):
    m=mat(name,(1,1,1)); t=m.node_tree; nn,L=t.nodes.new,t.links.new; P=t.nodes["Principled BSDF"].inputs; co=nn("ShaderNodeNewGeometry"); mp=nn("ShaderNodeMapping"); mp.inputs["Scale"].default_value=(scale,)*3; L(co.outputs["Position"],mp.inputs[0])
    def tx(im): q=nn("ShaderNodeTexImage"); q.image=im; q.projection='BOX'; q.projection_blend=.1; L(mp.outputs[0],q.inputs[0]); return q.outputs[0]
    L(tx(col),P["Base Color"]); L(tx(rgh),P["Roughness"]); q=nn("ShaderNodeNormalMap"); q.space='TANGENT'; q.inputs[0].default_value=nst
    # box-projected maps have no tangent frame, so relief goes in as height
    b=nn("ShaderNodeBump"); b.inputs["Strength"].default_value=nst; b.inputs["Distance"].default_value=.04; L(tx(nrm),b.inputs["Height"]); t.nodes.remove(q); L(b.outputs[0],P["Normal"]); return m
bc,bh,br=bricks(); g3=lambda a:np.repeat(a[...,None],3,2)
BRICK=pbr("brick",image("brick_col",bc),image("brick_h",g3(bh)),image("brick_r",g3(br)),.42,.9)
# street: true normal map on UVs, standing water in the low parts, animated raindrop rings on the water
ch=cobbles(); COB=image("cobble_n",normals(ch,5)); COBH=image("cobble_h",g3(ch)); RP=512; RIP=image("ripples",np.full((RP,RP,3),.5))
def floor():
    m=mat("wet_street",(.02,.024,.04),.3); t=m.node_tree; nn,L=t.nodes.new,t.links.new; B=t.nodes["Principled BSDF"]; P=B.inputs; uv=nn("ShaderNodeTexCoord")
    def tx(im,s): mp=nn("ShaderNodeMapping"); mp.inputs["Scale"].default_value=(s,s,1); L(uv.outputs["UV"],mp.inputs[0]); q=nn("ShaderNodeTexImage"); q.image=im; L(mp.outputs[0],q.inputs[0]); return q.outputs[0]
    def nm(im,s,k): q=nn("ShaderNodeNormalMap"); q.inputs[0].default_value=k; L(tx(im,s),q.inputs[1]); return q.outputs[0]
    no=nn("ShaderNodeTexNoise"); no.inputs["Scale"].default_value=26; no.inputs["Detail"].default_value=2; L(uv.outputs["UV"],no.inputs["Vector"]); ad=nn("ShaderNodeMath"); ad.operation="MULTIPLY_ADD"; ad.inputs[1].default_value=-.16; L(tx(COBH,22),ad.inputs[0]); L(no.outputs[0],ad.inputs[2])
    mr=nn("ShaderNodeMapRange"); mr.inputs[1].default_value=.30; mr.inputs[2].default_value=.40; L(ad.outputs[0],mr.inputs[0]); w=mr.outputs[0]      # 1 = under water
    a=nn("ShaderNodeMix"); a.data_type="VECTOR"; L(w,a.inputs[0]); L(nm(COB,22,.9),a.inputs[4]); L(nm(RIP,20,.55),a.inputs[5]); L(a.outputs[1],P["Normal"])
    r=nn("ShaderNodeMapRange"); r.inputs[3].default_value=.30; r.inputs[4].default_value=.015; L(w,r.inputs[0]); L(r.outputs[0],P["Roughness"])
    c=nn("ShaderNodeMix"); c.data_type="RGBA"; L(w,c.inputs[0]); c.inputs[6].default_value=(.030,.034,.055,1); c.inputs[7].default_value=(.004,.006,.012,1); L(c.outputs[2],P["Base Color"]); P["IOR"].default_value=1.9; return m
bpy.ops.mesh.primitive_plane_add(size=60,location=(0,15,0)); N.fin(bpy.context.object,floor())
_drops=np.random.default_rng(11).random((70,3)); _yy,_xx=np.mgrid[0:RP,0:RP]/RP
def ripples(ph,amt):
    h=np.zeros((RP,RP),np.float32)
    for k,(x,y,o) in enumerate(_drops):
        a=(ph*1.9+o)%1; n=int(ph*1.9+o); x=(x+n*.618)%1; y=(y+n*.382)%1; R=.012+.085*a
        dx=np.abs(_xx[0]-x); dx=np.minimum(dx,1-dx); dy=np.abs(_yy[:,0]-y); dy=np.minimum(dy,1-dy); I,J=np.where(dy<R+.02)[0],np.where(dx<R+.02)[0]; d=np.sqrt(dx[J][None]**2+dy[I][:,None]**2)-R
        h[np.ix_(I,J)]+=np.sin(d*620)*np.exp(-(d/.0075)**2)*(1-a)**1.5
    b=np.ones((RP,RP,4),np.float32); b[...,:3]=normals(h*amt,.55); RIP.pixels.foreach_set(b.ravel()); RIP.update()
# image-based lighting: a painted HDR sky (cold zenith, magenta horizon, bright panels that streak across the coat)
def hdri(w=1024,h=512):
    v,u=np.mgrid[0:h,0:w]; el=(v/h-.5)*math.pi; az=u/w*2*math.pi; a=np.zeros((h,w,3)); hz=np.exp(-(el/.30)**2)[...,None]
    a+=np.array([.010,.018,.055])*(.5+np.clip(el,0,2))[...,None]+hz*np.array([.16,.030,.17])*(.55+.45*np.cos(az-math.pi/2))[...,None]+hz*np.array([.0,.05,.12])*(.5-.5*np.cos(az-math.pi/2))[...,None]
    for A,E,sa,se,c in((.6,.55,.16,.5,(1.2,5,9)),(2.5,.55,.16,.5,(9,1.6,6)),(4.7,.9,.5,.10,(3,3.4,5)),(3.9,.2,.05,.4,(6,3,1))):
        d=np.abs((az-A+math.pi)%(2*math.pi)-math.pi); k=1/(1+np.exp((d-sa)*60))/(1+np.exp((np.abs(el-E)-se)*40)); a+=k[...,None]*np.array(c)*.55
    return a*(el>-.05)[...,None]+a*.15*(el<=-.05)[...,None]
W=S.world.node_tree; BG=W.nodes["Background"]; env=W.nodes.new("ShaderNodeTexEnvironment"); env.image=image("sky_hdr",hdri(),True,True); lp=W.nodes.new("ShaderNodeLightPath"); sk=W.nodes.new("ShaderNodeBackground"); mxs=W.nodes.new("ShaderNodeMixShader"); W.links.new(env.outputs[0],BG.inputs[0])
# what the camera sees directly: a smooth vertical colour gradient
tc=W.nodes.new("ShaderNodeTexCoord"); sp=W.nodes.new("ShaderNodeSeparateXYZ"); SKY=W.nodes.new("ShaderNodeValToRGB"); W.links.new(tc.outputs["Generated"],sp.inputs[0]); W.links.new(sp.outputs[2],SKY.inputs[0]); W.links.new(SKY.outputs[0],sk.inputs[0])
SKY.color_ramp.elements.new(.18); SKY.color_ramp.elements[2].position=.65
W.links.new(lp.outputs["Is Camera Ray"],mxs.inputs[0]); W.links.new(BG.outputs[0],mxs.inputs[1]); W.links.new(sk.outputs[0],mxs.inputs[2]); W.links.new(mxs.outputs[0],[n for n in W.nodes if n.type=="OUTPUT_WORLD"][0].inputs[0])
def sky(u):
    for e,a,b in zip(SKY.color_ramp.elements,((.10,.016,.13),(.030,.014,.10),(.004,.007,.035)),((.95,.34,.10),(.42,.06,.30),(.05,.02,.20))): e.color=(*mix(a,b,u),1)
# ---------------------------------------------------------------- instancing
bpy.ops.mesh.primitive_uv_sphere_add(segments=6,ring_count=4,radius=1,location=(0,0,-50)); _b=bpy.context.object.data; bpy.data.objects.remove(bpy.context.object)
def scatter(name,me,m,n,shadow=False):
    src=bpy.data.objects.new(name+"_i",me.copy()); S.collection.objects.link(src); src.data.materials.clear(); src.data.materials.append(m); src.hide_render=True; src.location=(0,0,-50)
    pm=bpy.data.meshes.new(name); pm.from_pydata([(0,0,-40)]*n,[],[]); [pm.attributes.new(a,k,"POINT") for a,k in(("s","FLOAT_VECTOR"),("r","FLOAT_VECTOR"),("c","FLOAT"))]; o=bpy.data.objects.new(name,pm); S.collection.objects.link(o); o.visible_shadow=shadow
    t=bpy.data.node_groups.new(name,"GeometryNodeTree"); t.interface.new_socket("Geometry",in_out="INPUT",socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry"); nn,L=t.nodes.new,t.links.new
    gi,go,ip,oi=nn("NodeGroupInput"),nn("NodeGroupOutput"),nn("GeometryNodeInstanceOnPoints"),nn("GeometryNodeObjectInfo"); oi.inputs[0].default_value=src
    def at(k): q=nn("GeometryNodeInputNamedAttribute"); q.data_type="FLOAT_VECTOR"; q.inputs[0].default_value=k; return q.outputs[0]
    L(gi.outputs[0],ip.inputs["Points"]); L(oi.outputs["Geometry"],ip.inputs["Instance"]); L(at("s"),ip.inputs["Scale"]); L(at("r"),ip.inputs["Rotation"]); L(ip.outputs[0],go.inputs[0]); q=o.modifiers.new("i","NODES"); q.node_group=t; return o
def setp(o,p,s,r=None,c=None):
    m=o.data; m.vertices.foreach_set("co",np.asarray(p,np.float32).ravel()); m.attributes["s"].data.foreach_set("vector",np.asarray(s,np.float32).ravel())
    if r is not None: m.attributes["r"].data.foreach_set("vector",np.asarray(r,np.float32).ravel())
    if c is not None: m.attributes["c"].data.foreach_set("value",np.asarray(c,np.float32).ravel())
    m.update()
def along(v): return np.stack([np.zeros(len(v)),np.arccos(np.clip(v[:,2]/(np.linalg.norm(v,axis=1)+1e-9),-1,1)),np.arctan2(v[:,1],v[:,0])],1)
def glow(name,ramp_,st,alpha=1.):
    """emission coloured by a gradient over the per-instance attribute c"""
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); nn,L=t.nodes.new,t.links.new; a=nn("ShaderNodeAttribute"); a.attribute_type='INSTANCER'; a.attribute_name="c"; r=nn("ShaderNodeValToRGB")
    for k,(p,c) in enumerate(ramp_): e=r.color_ramp.elements[k] if k<2 else r.color_ramp.elements.new(p); e.position=p; e.color=(*c,1)
    e=nn("ShaderNodeEmission"); e.inputs[1].default_value=st; tr=nn("ShaderNodeBsdfTransparent"); mx=nn("ShaderNodeMixShader"); mx.inputs[0].default_value=alpha; o=nn("ShaderNodeOutputMaterial"); L(a.outputs["Fac"],r.inputs[0]); L(r.outputs[0],e.inputs[0]); L(tr.outputs[0],mx.inputs[1]); L(e.outputs[0],mx.inputs[2]); L(mx.outputs[0],o.inputs[0]); return m
GRAD=[(0,(1,.62,.16)),(1,(.16,.05,1)),(.45,(1,.10,.42))]
NR=2600; RAIN=scatter("rain",_b,glow("rain_shader",[(0,(.35,.55,1)),(1,(.95,.45,1))],1.5,.38),NR); rp=np.stack([rng.uniform(-7,7,NR),rng.uniform(-5.2,18,NR),rng.uniform(0,9,NR)],1); rc=rng.random(NR); rp[(np.abs(rp[:,0])<.7)&(np.abs(rp[:,1])<.55),1]+=2
def fallen(t): return 9.5*t if t<8 else 76+9.5*(.32*(1-math.exp(-(t-8)/.32)))-.9*max(0,t-8.6) if t<10 else 77.78+9.5*(t-10)
def rain(t,on=1.):
    v=(fallen(t+.02)-fallen(t))/.02; p=rp.copy(); p[:,2]=(p[:,2]-fallen(t))%9; l=.016+.018*abs(v); s=np.stack([np.full(NR,.0036+.006*(abs(v)<3)),np.full(NR,.0036+.006*(abs(v)<3)),l*(.7+.6*rc)],1)*on*np.where(np.linalg.norm(p-np.array(CP),axis=1)<1.9,0,1)[:,None]; setp(RAIN,p,s,None,rc)
NS=1500; SPARK=scatter("sparks",_b,glow("spark",[(0,(1,.42,.05)),(1,(.13,.03,1)),(.45,(1,.04,.28))],3.4),NS); q0=rng.random((NS,6))
CP=[0,-9,1]
def clearview(p):
    """no particle may sit between the lens and his face, or right on the lens"""
    c=np.array(CP); a=np.array([0,-.1,1.35])-c; L=np.linalg.norm(a); u=(p-c)@a/L; off=np.linalg.norm((p-c)-u[:,None]*a/L,axis=1); return np.where((u<L-.1)&(off<.30+.85*np.clip(u/L,0,1)),0.,1.)*np.where(np.linalg.norm(p-c,axis=1)<1.7,0.,1.)
def sparks(t,w,burst=None):
    """rising vortex round the hero; at the drop the same points are thrown outward"""
    life=(q0[:,0]+t*(.35+.5*q0[:,1]))%1; a=q0[:,2]*6.283+t*(1.4+2.2*q0[:,3])+life*3; r=(.65+2.4*q0[:,4]**1.6)*(1-.45*life); z=.05+5.2*life**1.2; p=np.stack([r*np.cos(a),r*np.sin(a)*.9,z],1); v=np.stack([-np.sin(a)*1.6,np.cos(a)*1.6,np.full(NS,2.6)],1); k=(q0[:,5]<w)*np.sin(np.pi*life)**.5; c=life; ln=.030
    if burst is not None:
        d=q0[:,:3]*2-1; d[:,2]=np.abs(d[:,2])*.9; d/=np.linalg.norm(d,axis=1)[:,None]; sp=5+17*q0[:,3]; u=(1-math.exp(-2.6*burst))/2.6; p=np.array([0,0,1.2])+d*(sp*u)[:,None]; p[:,2]=np.maximum(.03,p[:,2]-1.6*burst**2); v=d*(sp*math.exp(-2.6*burst))[:,None]+[0,0,-3.2*burst]; k=np.clip(1.25-burst/(.5+1.2*q0[:,4]),0,1); c=np.clip(burst*.6+.3*q0[:,5],0,1); ln=.022
    sz=(.004+.0085*q0[:,4]**2)*k*(1.5 if burst is not None else 1)*clearview(p); k=k*(sz>0); setp(SPARK,p,np.stack([sz,sz,sz+k*ln*np.linalg.norm(v,axis=1)*.5],1),along(v),c)
# alpha-textured flame cards
def flame_tex(h=512,w=256):
    y,x=np.mgrid[0:h,0:w]; y=y/h; x=x/w*2-1; n=tnoise(512,4,5)[:h,:w]; n2=tnoise(512,9,9)[:h,:w]; xx=x+(n-.5)*1.3*y; wd=.62*(1-y)**.75*(np.clip(y/.10,0,1)**.5); a=np.clip(1-np.abs(xx)/(wd+1e-4),0,1); a=np.clip(a*1.7-(1-n2)*.95*y,0,1)**1.3; return np.stack([a,y,a*a,a],-1)
def flame_mat():
    m=bpy.data.materials.new("flame"); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); nn,L=t.nodes.new,t.links.new; q=nn("ShaderNodeTexImage"); q.image=image("flame_rgba",flame_tex()); se=nn("ShaderNodeSeparateColor"); L(q.outputs[0],se.inputs[0]); r=nn("ShaderNodeValToRGB"); L(se.outputs[1],r.inputs[0])
    for k,(p,c) in enumerate(((0,(1,.55,.13)),(1,(.10,.03,.9)),(.38,(1,.09,.30)))): e=r.color_ramp.elements[k] if k<2 else r.color_ramp.elements.new(p); e.position=p; e.color=(*c,1)
    e=nn("ShaderNodeEmission"); e.inputs[1].default_value=2.6; L(r.outputs[0],e.inputs[0]); a=nn("ShaderNodeAttribute"); a.attribute_type='INSTANCER'; a.attribute_name="c"; mu=nn("ShaderNodeMath"); mu.operation="MULTIPLY"; L(q.outputs[1],mu.inputs[0]); L(a.outputs["Fac"],mu.inputs[1]); tr=nn("ShaderNodeBsdfTransparent"); mx=nn("ShaderNodeMixShader"); L(mu.outputs[0],mx.inputs[0]); L(tr.outputs[0],mx.inputs[1]); L(e.outputs[0],mx.inputs[2]); o=nn("ShaderNodeOutputMaterial"); L(mx.outputs[0],o.inputs[0]); return m
me=bpy.data.meshes.new("card"); me.from_pydata([(-.5,0,0),(.5,0,0),(.5,0,1),(-.5,0,1)],[],[(0,1,2,3)]); u_=me.uv_layers.new(name="UV"); u_.data.foreach_set("uv",[0,0,1,0,1,1,0,1]); NF=64; FLAME=scatter("flames",me,flame_mat(),NF); f0=rng.random((NF,5))
def flames(t,w,cam):
    a=np.arange(NF)/NF*6.283+f0[:,0]*.3; life=(f0[:,1]+t*(1.3+.9*f0[:,2]))%1; r=.78+.40*f0[:,3]; p=np.stack([r*np.cos(a),r*np.sin(a)*.8,.02+1.5*life*w],1); back=p[:,1]>-.1; yaw=math.atan2(cam[1],cam[0])+math.pi/2; hgt=(1.1+1.9*f0[:,4])*w*(.55+.45*np.sin(np.pi*life)); s=np.stack([(.55+.35*f0[:,3])*np.where(f0[:,0]>.5,1,-1)*w,np.ones(NF),hgt],1); c=np.sin(np.pi*life)*np.where(back,.62,0)*min(1,w*1.4); setp(FLAME,p if w>.02 else p*0-40,s,np.stack([np.zeros(NF),.10*np.sin(t*7+f0[:,1]*9),np.full(NF,yaw)],1),c)
# ---------------------------------------------------------------- street furniture
def level(m,base=1.):     # emission scaled by object colour, so linked copies switch on and off one by one
    t=m.node_tree; oi=t.nodes.new("ShaderNodeObjectInfo"); mu=t.nodes.new("ShaderNodeMath"); mu.operation="MULTIPLY"; mu.inputs[1].default_value=base; se=t.nodes.new("ShaderNodeSeparateColor"); t.links.new(oi.outputs["Color"],se.inputs[0]); t.links.new(se.outputs[0],mu.inputs[0]); return mu.outputs[0],t
def lit(name,c,e): m=mat(name,c,.3,1); o,t=level(m,e); t.links.new(o,t.nodes["Principled BSDF"].inputs["Emission Strength"]); m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.02,.02,.03,1); return m
IRON=mat("iron",(.012,.013,.02),.32,metal=.9); N.bump(IRON,60,.15); BULB=lit("bulb",(1,.60,.25),26); WINL=lit("window",(1,.50,.17),3.2); NEON=[lit("neon_m",(1,.05,.42),13),lit("neon_c",(.04,.65,1),13)]
def shaft_mat():
    m=bpy.data.materials.new("shaft"); m.use_nodes=True; o,t=level(m,.62); t.nodes.remove(t.nodes["Principled BSDF"]); nn,L=t.nodes.new,t.links.new; lw=nn("ShaderNodeLayerWeight"); lw.inputs[0].default_value=.5; iv=nn("ShaderNodeMath"); iv.operation="SUBTRACT"; iv.inputs[0].default_value=1; L(lw.outputs["Facing"],iv.inputs[1]); pw=nn("ShaderNodeMath"); pw.operation="POWER"; pw.inputs[1].default_value=2.2; L(iv.outputs[0],pw.inputs[0])
    co=nn("ShaderNodeTexCoord"); sx=nn("ShaderNodeSeparateXYZ"); L(co.outputs["Generated"],sx.inputs[0]); hp=nn("ShaderNodeMath"); hp.operation="POWER"; hp.inputs[1].default_value=2.0; L(sx.outputs[2],hp.inputs[0]); a=nn("ShaderNodeMath"); a.operation="MULTIPLY"; L(pw.outputs[0],a.inputs[0]); L(hp.outputs[0],a.inputs[1]); b=nn("ShaderNodeMath"); b.operation="MULTIPLY"; L(a.outputs[0],b.inputs[0]); L(o,b.inputs[1])
    ci=nn("ShaderNodeObjectInfo"); sc=nn("ShaderNodeSeparateColor"); L(ci.outputs["Color"],sc.inputs[0]); mc=nn("ShaderNodeMix"); mc.data_type="RGBA"; mc.inputs[6].default_value=(1,.52,.20,1); mc.inputs[7].default_value=(1,.30,.55,1); L(sc.outputs[1],mc.inputs[0]); e=nn("ShaderNodeEmission"); L(mc.outputs[2],e.inputs[0]); L(b.outputs[0],e.inputs[1]); tr=nn("ShaderNodeBsdfTransparent"); ad=nn("ShaderNodeAddShader"); L(e.outputs[0],ad.inputs[0]); L(tr.outputs[0],ad.inputs[1]); L(ad.outputs[0],[x for x in t.nodes if x.type=="OUTPUT_MATERIAL"][0].inputs[0]); return m
SHAFT=shaft_mat()
def cone(p,r,h,rt=.08): o=N.lathe([(r,0),(rt,h)],SHAFT,p,sub=0); o.visible_shadow=False; o.visible_diffuse=False; return o
post=[N.lathe([(.16,0),(.15,.10),(.07,.18),(.045,.4),(.04,2.9),(.07,2.95),(.03,3.02)],IRON,sub=1),N.lathe([(.05,3.0),(.13,3.05),(.17,3.42),(.19,3.44)],IRON,n=6,sub=0),N.lathe([(.20,3.44),(.03,3.66),(.02,3.76)],IRON,n=6,sub=0),N.lathe([(.02,3.08),(.10,3.12),(.13,3.38),(.02,3.41)],BULB,n=12,sub=0)]
bpy.data.objects.remove(post.pop(1)); LAMP=[]
for k in range(12):
    s=-1 if k%2 else 1; x,y=s*2.05,-1.2+2.7*(k//2)+(.5 if s>0 else 0); objs=[]
    for o in post: c=bpy.data.objects.new("lamp",o.data); S.collection.objects.link(c); c.location=(x,y,0); [c.modifiers.new("s","SUBSURF") for q in o.modifiers]; objs.append(c)
    sh=cone((x,y,.02),1.25,3.2,.12); l=bpy.data.lights.new("lamp",'POINT'); l.color=(1,.55,.22); l.shadow_soft_size=.12; lo=bpy.data.objects.new("lamp",l); S.collection.objects.link(lo); lo.location=(x-s*.02,y,3.02); LAMP.append((objs[-1],sh,lo,k//2,s))
for o in post: bpy.data.objects.remove(o)
WINS=[]; bw=random.Random(8)
for s in(-1,1):
    y=-3.
    for k in range(9):
        w=bw.uniform(2.2,3.0); h=bw.uniform(4.6,8.4); x=s*(3.1+bw.uniform(0,.35)+1.3); bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y+w/2,h/2)); o=bpy.context.object; o.scale=(2.6,w*.97,h); N.fin(o,BRICK); [setattr(p,"use_smooth",False) for p in o.data.polygons]
        for zz in np.arange(1.5,h-.8,1.55):
            for dy in(-.26,.26):
                bpy.ops.mesh.primitive_cube_add(size=1,location=(x-s*1.3,y+w*(.5+dy),zz)); q=bpy.context.object; q.scale=(.05,.62,.92); N.fin(q,WINL); q["on"]=bw.random()<.42; q["k"]=min(5,max(0,int((y+2)/2.7))); WINS.append(q)
        y+=w
def neon(P,r,m,p,k): o=tube(P,r,m); o.location=p; o["on"]=True; o["k"]=k; WINS.append(o); return o
for (x,y,z,k) in((-2.98,3.6,4.1,1),(2.98,7.2,4.8,3)):        # a neon teacup sign over the street
    s=1 if x>0 else -1; o=empty("sign",(x-s*.62,y,z)); m=NEON[0 if s<0 else 1]
    for P in([(-.42,0,.3),(-.36,0,-.12),(-.12,0,-.34),(.12,0,-.34),(.36,0,-.12),(.42,0,.3),(-.42,0,.3)],[(.42,0,.18),(.66,0,.10),(.58,0,-.14),(.34,0,-.14)],[(-.12,0,.46),(-.02,0,.62),(-.14,0,.78),(-.04,0,.94)],[(.14,0,.46),(.24,0,.62),(.12,0,.78),(.22,0,.94)]): neon(P,.028,m,(0,0,0),k).parent=o
for i,(x,y,z,h) in enumerate(((-3.0,.4,2.6,1.7),(3.0,2.6,2.9,2.0),(-3.0,9,3.0,2.2),(3.0,12,3.2,2.2))): neon([(0,0,0),(0,0,h/2),(0,0,h)],.03,NEON[(i+1)%2],(x,y,z),min(5,int((y+1)/2.7)))
# railings: one plane each, holes cut by an alpha map, real cast shadows
def rail_tex(n=512):
    y,x=np.mgrid[0:n,0:n]/n; bar=np.abs((x*8)%1-.5)<.075; top=(np.abs(y-.80)<.025)|(np.abs(y-.12)<.025); tip=(np.abs((x*8)%1-.5)<.20*(1-(y-.86)/.12))&(y>.86)&(y<.98); a=((bar&(y<.88))|top|tip).astype(float); return np.stack([a*0+.012,a*0+.013,a*0+.02,a],-1)
RAIL=mat("rail",(.012,.013,.02),.4,metal=.8); t=RAIL.node_tree; q=t.nodes.new("ShaderNodeTexImage"); q.image=image("rail_rgba",rail_tex()); q.interpolation='Closest'; t.links.new(q.outputs[1],t.nodes["Principled BSDF"].inputs["Alpha"])
rm=bpy.data.meshes.new("rail"); rm.from_pydata([(0,0,0),(0,1.3,0),(0,1.3,1),(0,0,1)],[],[(0,1,2,3)]); rm.uv_layers.new(name="UV").data.foreach_set("uv",[0,0,1,0,1,1,0,1]); rm.materials.append(RAIL)
for s in(-1,1):
    for k in range(13): o=bpy.data.objects.new("rail",rm); S.collection.objects.link(o); o.location=(s*2.45,-2.4+1.3*k,.0)
# ---------------------------------------------------------------- the Dark
DK=mat("the_dark",(.004,.003,.010),.85); t=DK.node_tree; lw=t.nodes.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value=.32; pw=t.nodes.new("ShaderNodeMath"); pw.operation="POWER"; pw.inputs[1].default_value=2.4; t.links.new(lw.outputs["Facing"],pw.inputs[0]); mu=t.nodes.new("ShaderNodeMath"); mu.operation="MULTIPLY"; mu.inputs[1].default_value=.55; t.links.new(pw.outputs[0],mu.inputs[0]); t.links.new(mu.outputs[0],t.nodes["Principled BSDF"].inputs["Emission Strength"]); t.nodes["Principled BSDF"].inputs["Emission Color"].default_value=(.30,.06,1,1)
DE=mat("dark_eye",(.62,.22,1),.3,20); DARK=empty("dark",(0,17,0)); DP=[]
def wisp(o,a,f):
    for v in o.data.vertices: q=mn.noise_vector(Vec((v.co.x*f,v.co.y*f,v.co.z*f*.45))); v.co+=q*a
cloak=loft([(4.6,2.2,-.5),(4.2,2.1,1.5),(3.5,1.9,3.5),(3.1,1.7,5.2),(3.3,1.6,6.6),(2.9,1.45,7.6),(1.6,1.1,8.3)],DK,DARK,e=2,n=90,sub=2); wisp(cloak,.55,.9)
hood=loft([(1.3,1.1,7.4),(2.0,1.5,8.2),(2.35,1.65,9.4),(2.15,1.55,10.8),(1.4,1.2,12.0),(.5,.6,13.0,.5),(.08,.1,13.9,1.2)],DK,DARK,e=2.1,n=64,sub=2); wisp(hood,.20,.8)
for s in(-1,1):
    for k in range(4): a=.35+.33*k; o=H.curve([(0,0,0),(s*1.4*math.sin(a),.2,1.0*math.cos(a)+.2),(s*3.0*math.sin(a+.15),.4,2.5*math.cos(a)+.6)],.42,DK,DARK,[1,.7,.02]); o.location=(s*(1.2+.45*k),.3,9.8-.9*k)
    ar=H.curve([(s*2.9,-.3,6.7),(s*4.3,-1.8,5.6),(s*3.5,-4.4,4.6)],.62,DK,DARK,[1,.8,.75]); blob((s*3.4,-4.7,4.5),(.80,.75,.55),DK,DARK)
    for k in range(4): x=s*(2.75+.42*k); H.curve([(x,-4.9,4.6),(x-s*.05,-5.9,4.65),(x-s*.10,-6.3,3.5)],.22,DK,DARK,[1.05,.95,.04])
def almond(s): return [(s*x,-1.78,z) for x,z in((.28,9.35),(.70,9.62),(1.25,10.05),(1.72,10.45),(1.55,9.85),(1.10,9.38),(.65,9.20))]
DEY=[]
for s in(-1,1): me=bpy.data.meshes.new("e"); me.from_pydata(almond(s),[],[tuple(range(7))]); o=bpy.data.objects.new("e",me); S.collection.objects.link(o); o.parent=DARK; me.materials.append(DE); DEY.append(o)
top=[(x,8.62+.13*x*x) for x in np.linspace(-1.55,1.55,15)]; low=[(x,8.62+.13*x*x-(.16 if i%2 else .55)*(1-(x/1.65)**2)) for i,x in enumerate(np.linspace(1.45,-1.45,17))]
me=bpy.data.meshes.new("grin"); me.from_pydata([(x,-1.80,z) for x,z in top+low],[],[tuple(range(32))]); GRIN=bpy.data.objects.new("grin",me); S.collection.objects.link(GRIN); GRIN.parent=DARK; me.materials.append(DE); DOBJ=[o for o in DARK.children]
dl=bpy.data.lights.new("dark_rim",'AREA'); dl.size=9; dl.color=(.55,.12,1); DL=bpy.data.objects.new("dark_rim",dl); S.collection.objects.link(DL); DL.location=(0,24,15); DL.rotation_euler=(Vec((0,17,6))-DL.location).to_track_quat('-Z','Y').to_euler()
NK=3000; SHARD=scatter("shards",_b,glow("shard",[(0,(.05,.01,.30)),(1,(1,.40,.06)),(.5,(.85,.03,.40))],2.4),NK); k0=rng.random((NK,6)); kp=np.stack([(k0[:,0]*2-1)*3.4,(k0[:,1]*2-1)*1.2+16,k0[:,2]*12.5],1)
def shards(b):
    if b is None: setp(SHARD,kp*0-40,kp*0,None); return
    d=kp-np.array([0,13,4.5]); d/=np.linalg.norm(d,axis=1)[:,None]; sp=5+24*k0[:,3]**1.4; u=(1-math.exp(-1.5*b))/1.5; p=kp+d*(sp*u)[:,None]+np.stack([np.sin(k0[:,4]*9+b*3),np.zeros(NK),np.cos(k0[:,5]*9+b*3)],1)*.5*b; v=d*(sp*math.exp(-1.5*b))[:,None]+.01; k=np.clip(1.3-b/(.9+1.6*k0[:,4]),0,1); sz=(.025+.085*k0[:,5]**2)*k; setp(SHARD,p,np.stack([sz,sz,sz+.05*np.linalg.norm(v,axis=1)*k],1),along(v),np.clip(b*.8+.35*k0[:,4]-.1,0,1))
# shock ring, sky beam
RG=[]
for k in range(2): o=N.lathe([(1,0),(1.06+.05*k,.035+.02*k),(1.0,.07+.05*k)],glow("ring%d"%k,[(0,(1,.40,.12)),(1,(1,.40,.12))],4-2*k,.55-.2*k),n=128,sub=0); o.visible_shadow=False; RG.append(o)
BEAM=[cone((0,0,0),r,16,r*.8) for r in(.55,1.25)]
AR=[a[0] for a in H.AREA]; AE=[150,34,380,380,0]
for o,c in zip(AR,((1,.62,.36),(.35,.55,1),(.15,.62,1),(1,.16,.62),(1,1,1))): o.data.color=c
cam=S.camera; cam.data.dof.aperture_blades=6
def camera(p,q,lens,f=2.8,focus=(0,-.3,2.2),roll=0.):
    CP[:]=p; cam.rotation_mode='QUATERNION'; cam.location=p; d=Vec(q)-Vec(p); from_=d.to_track_quat('-Z','Y'); from mathutils import Quaternion as Q; cam.rotation_quaternion=from_@Q((0,0,1),roll); cam.data.lens=lens; cam.data.dof.focus_distance=(Vec(focus)-Vec(p)).length; cam.data.dof.aperture_fstop=f
def lamps(t,force=None):
    """row 5 is far, row 0 near. They die far to near, and come back near to far."""
    def lv(k):
        if t<2: d=.45+(5-k)*.27; return 1. if t<d-.12 else (0. if t>=d or int(t*24)%2 else .8)
        if t<10.0: return 0.
        d=10.25+k*.22; u=t-d; v=0 if u<0 else 1+1.6*math.exp(-u*7)
        return v*(.25 if k==5 and t>15.45 and int(t*24)%3==0 else 1)
    for b,sh,l,k,s in LAMP: v=lv(k); b.color=(v,0,0,1); sh.color=(v,0,0,1); sh.hide_render=v<=0; l.data.energy=55*v; l.hide_render=v<=0
    for q in WINS: v=lv(q["k"]) if q["on"] else 0; q.color=(v,0,0,1)
def pose(t):
    _pose(t); _pose(t)        # second pass places particles with this shot's camera known
def _pose(t):
    clear=t>=12.6; gold=ease(t,10,11.2)*(1-.55*ease(t,14,15)); lamps(t); rain(t,1 if t<10 else 1); shards(None); sparks(t,0); flames(t,0,(0,-1)); ripples(fallen(t)/9.5,1. if not 8.2<t<10 else .35); sky(gold*.55)
    for o in RG+BEAM: o.hide_render=True
    dark=t<10.17; [setattr(o,"hide_render",not dark) for o in DOBJ]; dl.energy=2600 if dark else 0; DARK.location=(.12*math.sin(t*1.1),17,0); e_=max(0,(t-10)/.17) if dark else 0; DARK.scale=(1+.35*e_,1,1+.25*e_); DARK.rotation_euler=(0,.015*math.sin(t*1.4),0); DE.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=16
    BG.inputs[1].default_value=.8; sk.inputs[1].default_value=1; amb=1.; H.arcs(t,0); hero=True
    if t<2:                                              # lamps die toward us, eyes open behind
        hero=False; H.pose(t); amb=0; u=ease(t,0,2); DARK.location.z=-7+7*ease(t,.5,1.9); DARK.location.y=20; [setattr(o,"hide_render",t<1.25) for o in DEY]; GRIN.hide_render=t<1.75; BG.inputs[1].default_value=.8-.35*u; camera((0,-5.0+.9*u,.42),(0,8,3.9),25,5,(0,6,2))
    elif t<3.5:                                          # the Dark leans in
        hero=False; H.pose(t); amb=0; k=.06*math.exp(-((t-2)%.5)*7); GRIN.scale=(1,1,1); DARK.scale=(1+k,)*3; DARK.location.z=-12*k; u=ramp(t,2,3.5); camera((0,3.2+1.6*u,6.6),(0,15,9.0),40,8,(0,15,9),.05*math.sin(t*3))
    elif t<5.5:                                          # he walks out of the black, mirrored in the flood
        u=ramp(t,3.5,5.5); y=3.0-3.0*u; H.pose(t,0,.05,walk=(t-3.5)/.5,y=y,eye=.18,hot=.35); amb=.34; camera((.45,y-4.6+.5*u,.20),(0,y,1.35),29,4,(0,y-.2,1.6))
    elif t<7:                                            # "You missed one."
        u=ramp(t,5.5,7); H.pose(t,0,.12,hot=.55+.15*math.sin(t*5),talk=5.80<=t<6.75,tilt=.03,blink=1 if 6.82<t<6.92 else 0); amb=.42; camera(mix((-.70,-3.5,1.85),(-.45,-2.9,1.95),u),(-.02,-.1,2.17),56,2.6)
    elif t<8: e=ease(t,7.25,7.5); H.pose(t,.03*e,0,eye=.9*e,hot=.5); amb=.5; sparks(t,.25*e); camera(mix((0,-2.25,2.41),(0,-1.75,2.42),ramp(t,7,8)),(0,-.3,2.42),80,3)
    elif t<10:                                           # charge: rain stops in the air and climbs
        w=.18+.82*ramp(t,8,9.8); H.pose(t,w,0,lift=w,hot=w); H.arcs(t,int(2+6*w)); sparks(t,w); a=-.75+1.0*ease(t,8,10); c=(5.3*math.sin(a),-5.3*math.cos(a),.22+.15*w); flames(t,w,c); amb=.8; camera(c,(0,0,2.0),29,3.4,roll=.10*(1-w))
        for k,o in enumerate(BEAM): o.hide_render=False; v=(.5 if k else .9)*w; o.color=(v,1 if k else 0,0,1)
    elif t<12:                                           # THE DROP
        b=t-10; H.pose(t,1,0,hot=1); H.arcs(t,8 if b<1 else 4); sparks(t,1,b) if b<1.1 else sparks(t,.8); shards(b-.17 if b>.17 else None); c=(.2*math.sin(b*2),-7.6+1.4*ease(b,0,2),.30); flames(t,1,c); camera(c,(0,0,3.0),30,4.5)
        for k,o in enumerate(RG): o.hide_render=b>.9; r=.8+2.9*(1-math.exp(-5*b))*(1-.25*k); o.scale=(r,r,max(.02,.8*(1-b/.9))); o.location.z=.05
        for k,o in enumerate(BEAM): o.hide_render=b>.8; v=(1.6-.7*k)*(1-b/.8); o.color=(max(0,v),k,0,1); f=1+1.5*b; o.scale=(f,f,1)
        BG.inputs[1].default_value=.8+.8*gold
    elif t<14:                                           # aura farming: one slow orbit
        a=.62-1.0*ramp(t,12,14); w=1-.12*ease(t,13.2,14); H.pose(t,w,.35*ease(t,12.6,13.4),hot=.7); H.arcs(t,2); sparks(t,.7); shards(t-10.17); c=(4.1*math.sin(a),-4.1*math.cos(a),.62); flames(t,.92*w,c); camera(c,(0,0,1.98),37,2.6,roll=-.05); BG.inputs[1].default_value=1.5
    else:                                                # lights on, one sip, and the far lamp flickers again
        u=ramp(t,14,16); w=.8*(1-ease(t,14,14.7)); s=ease(t,14.5,14.85)*(1-ease(t,15.55,15.85)); H.pose(t,w,.12+.85*s,blink=1 if s>.8 else 0,tilt=-.04*s,hot=.4); sparks(t,.5*(1-u)); c=mix((.50,-3.9,1.45),(.30,-5.0,1.05),u); flames(t,w,c); camera(c,(0,0,1.95),42,2.8); BG.inputs[1].default_value=1.4
    for o,e in zip(AR,AE): o.data.energy=e*amb
    if 3.5<=t<5.5: AR[0].data.energy=0; AR[2].data.energy=AR[3].data.energy=330
    for o in HERO:
        if not hero: o.hide_render=True
    if not hero: [setattr(x,"hide_render",True) for x in [a[0] for a in H.AURA]+[r[0] for r in H.RB]]; H.PWR.data.energy=0
    H.PWR.data.energy*=.30; H.PWR.location=(0,.9,.9); H.CUPL.hide_render=not hero; aura_dim(); [setattr(a[0],"visible_diffuse",False) for a in H.AURA]
AEM=[(n.inputs["Strength"],n.inputs["Strength"].default_value) for a in H.AURA for n in a[0].data.materials[0].node_tree.nodes if n.type=="EMISSION"]
def aura_dim():
    for i,v in AEM: i.default_value=v*.55
HERO=[o for o in H.root.children_recursive if o.type!='EMPTY']+[o for k in("cup","steam") for o in g[k].children]
MOVE=[cam,H.root,H.body,H.head,g["cup"],g["steam"],DARK]+[x for a in H.ARM.values() for x in a]+[l[0] for l in H.LEGS]
def shutter(t,f):
    """pose just before and after the frame, key both, so Cycles sweeps camera and body through an open shutter"""
    for o in HERO: o.hide_render=False
    for o in MOVE: o.animation_data_clear()
    st=[]
    cuts=(0,2,3.5,5.5,7,8,10,12,14,16); lo=max(c for c in cuts if c<=t+1e-6)
    for dt,fr in((.5/FPS,f+.25),(0,f-.25)):
        for o in HERO: o.hide_render=False
        pose(max(lo+1e-4,t+dt)); st.append((fr,[(o.location.copy(),(o.rotation_quaternion if o.rotation_mode=='QUATERNION' else o.rotation_euler).copy(),o.scale.copy()) for o in MOVE]))
    for fr,q in st:
        for o,(l,r,s) in zip(MOVE,q):
            rp_="rotation_quaternion" if o.rotation_mode=='QUATERNION' else "rotation_euler"; o.location=l; setattr(o,rp_,r); o.scale=s
            for p in("location",rp_,"scale"): o.keyframe_insert(p,frame=fr)
    S.frame_set(f)
def setup(w,smp):
    R=S.render; R.resolution_x=w; R.resolution_y=w*16//9; R.resolution_percentage=100; C=S.cycles; C.samples=smp; C.max_bounces=5; C.diffuse_bounces=2; C.glossy_bounces=3; C.transparent_max_bounces=48; C.sample_clamp_indirect=4; C.sample_clamp_direct=0; C.use_adaptive_sampling=True; C.adaptive_threshold=.04; R.use_persistent_data=True
    R.use_motion_blur=True; R.motion_blur_shutter=.5; R.motion_blur_position='CENTER' if hasattr(R,"motion_blur_position") else None; R.image_settings.file_format='JPEG'; R.image_settings.quality=96
    # HDR bloom in the compositor, on scene-linear light, before tone mapping
    t=bpy.data.node_groups.new("grade","CompositorNodeTree"); t.interface.new_socket("Image",in_out="OUTPUT",socket_type="NodeSocketColor"); rl=t.nodes.new("CompositorNodeRLayers"); gl=t.nodes.new("CompositorNodeGlare"); go=t.nodes.new("NodeGroupOutput")
    for k,v in(("Type","Bloom"),("Threshold",1.6),("Smoothness",.4),("Strength",.34),("Size",.62),("Saturation",1.0)):
        try: gl.inputs[k].default_value=v
        except Exception as e: print("glare",k,e,[i.name for i in gl.inputs])
    t.links.new(rl.outputs["Image"],gl.inputs["Image"]); t.links.new(gl.outputs[0],go.inputs[0]); S.compositing_node_group=t; R.use_compositing=True; R.compositor_device='CPU'
def run(A):
    out,w,smp=A[1],int(A[2]),int(A[3]); setup(w,smp); os.makedirs(out,exist_ok=True)
    fr=[round(float(x)*FPS) for x in A[5].split(",")] if A[4]=="list" else range(round(float(A[4])*FPS),round(float(A[5])*FPS))
    for f in fr:
        p=f"{out}/{f:04d}.jpg"
        if os.path.exists(p) and A[4]!="list": continue
        q=f"{out}/_{f:04d}.jpg"; shutter(f/FPS+1e-4,f); S.render.filepath=q; bpy.ops.render.render(write_still=True); os.replace(q,p)
if __name__=="__main__": run(sys.argv)
