"""Power-up test shot. usage: python powerup.py outdir scale samples start end | list t1,t2"""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,math,hero as H,nox as N
from mathutils import Vector as Vec
S=bpy.context.scene; g=N.G_; FPS=12
cl=lambda x:max(0.,min(1.,x)); ramp=lambda t,a,b:cl((t-a)/(b-a))
def ease(t,a,b): u=ramp(t,a,b); return u*u*(3-2*u)
mix=lambda a,b,u:tuple(x+(y-x)*u for x,y in zip(a,b))
def hide(o,h):
    o.hide_render=h
    for c in o.children: c.hide_render=h
import random; rnd=random.Random(2)
STAR=N.mat("star",(1,.9,.75),.5,12); stars=[]
for k in range(130): r=rnd.choice((.03,.04,.06)); stars.append(N.ball((rnd.uniform(-13,13),30,rnd.uniform(1,27)),(r,r,r),STAR,seg=8))
bolt=[]
for sd in(1,2,3):
    q=random.Random(sd); c=bpy.data.curves.new("z",'CURVE'); c.dimensions='3D'; c.bevel_depth=.07/sd; s=c.splines.new('POLY'); s.points.add(10); p,e=Vec((sd-2,-.1,9)),Vec((-.18,-.62,1.75))
    for i in range(11): v=p.lerp(e,i/10)+(Vec((q.uniform(-.5,.5),0,0)) if 0<i<10 else Vec()); s.points[i].co=(*v,1)
    o=bpy.data.objects.new("z",c); S.collection.objects.link(o); c.materials.append(N.EL); bolt.append(o)
bpy.ops.mesh.primitive_torus_add(major_radius=1,minor_radius=.03,major_segments=96,location=(0,0,.1)); ring=N.fin(bpy.context.object,N.mat("ring",(1,.55,.15),.4,3))
CLD=[(o,Vec(o.location),Vec(o.scale),Vec((rnd.uniform(-1,1),rnd.uniform(-1,.2),rnd.uniform(-.2,1)))) for o in g["clouds"].children]; RN=[(o,o.location.z) for o in g["rain"].children]
EYES={k:[o for o in g[k].children] for k in("eyeL","eyeR")}
def storm(t,anger=0.,burst=0.,scared=0.,dy=0.,dz=0.):
    off=Vec((.1*math.sin(t*1.3),dy,dz))
    for k,(o,p,s,v) in enumerate(CLD): o.hide_render=burst>=1; o.location=p*(1+.012*math.sin(t*2+k))+v*22*burst**1.4+Vec((p.x,0,p.z))*2.2*burst; o.scale=s*max(.01,1-burst)**.8
    g["clouds"].location=Vec((0,20,9.6))+off
    for k,s in(("eyeL",-1),("eyeR",1)): e=g[k]; e.location=Vec((s*1.8,15,10.4))+off; e.rotation_euler=(0,-s*.62*scared+s*.1*anger,0); hide(e,burst>.1)
    g["maw"].location=Vec((0,14.9,7.9))+off; g["maw"].scale=(1-.45*scared,1,.6+.5*anger); hide(g["maw"],burst>.1)
    N.EL.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=14+20*anger
cam=S.camera
def camera(p,q,lens,f=2.4,focus=(0,-.3,2.3)):
    cam.location=p; cam.rotation_euler=(Vec(q)-Vec(p)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens; cam.data.dof.focus_distance=(Vec(focus)-Vec(p)).length; cam.data.dof.aperture_fstop=f
def pose(t):
    clear=t>=26.7; bg=N.W.node_tree.nodes["Background"].inputs[0]; bg.default_value=(.012,.014,.05,1) if not clear else (.03,.03,.11,1)
    hide(g["rain"],clear); hide(g["bolts"],True); ring.hide_render=True; hide(g["steam"],False)
    for o,z in RN: o.location.z=(z-t*9)%6.2
    for o in bolt: o.hide_render=True
    for o in stars: o.hide_render=not clear
    H.arcs(t,0); storm(t)
    if t<19.5:                      # he sips while the street starts to lift
        w=.10+.25*ramp(t,18.5,19.5); H.pose(t,w*.55,.25,lift=w*1.6); storm(t,.6); hide(g["bolts"],int(t*12)%5>1); camera(mix((.9,-5.6,.32),(.6,-5.0,.32),ramp(t,18.5,19.5)),(0,0,2.05),36,3.5)
    elif t<20: H.pose(t,.25,0,eye=ease(t,19.62,19.85)*.9,lift=.5); camera((0,-2.0,2.42),(0,-.3,2.425),88,3)
    elif t<20.95: w=.35+.65*ramp(t,20,20.9); H.pose(t,w,0,lift=w); H.arcs(t,5); storm(t,1.2); camera(mix((0,-5.6,.25),(0,-4.0,.45),ramp(t,20,20.95)),(0,0,1.95),30,4)
    elif t<21.5:                    # the strike lands on him
        H.pose(t,1,0,hot=1); H.arcs(t,8); storm(t,1.5)
        for o in bolt: o.hide_render=t>21.34
        camera((.1,-7.4,.35),(0,0,2.75),34,4)
    elif t<23.5:                    # silence: a silhouette and two eyes
        H.pose(t,0,0,dark=1,eye=.75,hot=.7,lift=.25*(1-ramp(t,21.5,23.3)),tilt=.10); storm(t,-.3); camera(mix((0,-4.6,1.55),(0,-3.5,1.85),ease(t,21.5,23.5)),(0,0,mix((2.0,),(2.2,),ease(t,21.5,23.5))[0]),50,3)
    elif t<25: H.pose(t,.0,.12,hot=.5,blink=1 if 23.5<t<23.6 else 0,turn=-.12,talk=23.70<=t<24.2 or 24.35<=t<25.0); storm(t); camera((-.55,-3.6,1.75),(-.02,-.1,2.17),56,2.6)
    elif t<26: H.pose(t,.12*ramp(t,25.4,26),.55,hot=.5,eye=.5*ramp(t,25.3,26),tilt=.05,lift=.4*ramp(t,25.3,26)); storm(t); camera(mix((-.9,-3.0,1.9),(-.7,-2.5,1.95),ramp(t,25,26)),(-.05,-.2,2.28),60,2.6)
    elif t<27.25:                   # THE DROP
        b=ramp(t,26.1,27.4); H.pose(t,1,.1,hot=.8); H.arcs(t,9); storm(t,.8,b**.75,1); r=1+7*b; ring.hide_render=b>.8; ring.scale=(r,r,.7); camera(mix((0,-7.8,.3),(0,-7.0,.3),b),(0,0,2.75),32,4)
    else: a=-.5+.55*ramp(t,27.25,28.5); H.pose(t,.9,.1,hot=.6); H.arcs(t,6); storm(t,0,1); camera((4.4*math.sin(a),-4.4*math.cos(a),.75),(0,0,2.12),42,3)
def run(pose,A):
    out,scale,smp=A[1],int(A[2]),int(A[3]); R=S.render; R.resolution_percentage=scale; S.cycles.samples=smp; R.use_persistent_data=True; S.cycles.max_bounces=5; S.cycles.transparent_max_bounces=10; R.image_settings.file_format='JPEG'; R.image_settings.quality=95; os.makedirs(out,exist_ok=True)
    fr=[round(float(x)*FPS) for x in A[5].split(",")] if A[4]=="list" else range(round(float(A[4])*FPS),round(float(A[5])*FPS))
    for f in fr:
        p=f"{out}/{f:04d}.jpg"
        if os.path.exists(p) and A[4]!="list": continue
        q=f"{out}/_{f:04d}.jpg"; pose(f/FPS+1e-4); R.filepath=q; bpy.ops.render.render(write_still=True); os.replace(q,p)
if __name__=="__main__": run(pose,sys.argv)
