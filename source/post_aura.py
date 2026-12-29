"""Finishing for aura.py frames: impact frames, speed lines, shake, colour-gradient grade, captions, sound.
usage: python post_aura.py framesdir sound.wav out.mp4 width [t1,t2 stillprefix]"""
import sys,os,math,random,subprocess,multiprocessing as mp,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
fr,snd,out,W=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]); H=W*16//9; FPS=24; D=16; k=W/1080; here=os.path.dirname(os.path.abspath(__file__))
src=open(here+"/post_reel.py").read(); L,Z="lilita-one","rubik-wet-paint"; F=lambda n,s:ImageFont.truetype(f"{here}/fonts/{n}.ttf",int(s*k))
exec(src[src.index("def glyphs"):src.index("cache={}")]); exec(src[src.index("def lines("):src.index("def power")])
NOX,DARK,TOWN=(255,201,40),(214,170,255),(255,255,255)
CAP=[(.05,1.95,"It eats every light.",L,100,TOWN,.17,"pop"),(2,2.48,"NO MORE",Z,200,DARK,.80,"slam"),(2.5,3.5,"LIGHT.",Z,250,DARK,.80,"slam"),(5.75,7,"You missed one.",L,112,NOX,.80,"pop"),(14.75,15.65,"sluuurp",L,140,NOX,.80,"wave")]
def put(im,g,x,y): x,y=int(x-g.width/2),int(y-g.height/2); q=Image.new("RGBA",im.size); q.paste(g,(x,y)); im.alpha_composite(q)
def caption(im,t):
    for a,b,s,fn,sz,col,y,sty in CAP:
        if not a-1e-6<=t<b: continue
        u=t-a; g=glyphs(s,F(fn,sz),col,(lambda j:math.sin(t*16-j*.9)*sz*k*.09) if sty=="wave" else None); v=min(1,u/.14); sc=(1.7-.7*v) if sty=="slam" else 1. if sty=="wave" else .6+.4*(1+1.9*(v-1)**3+.9*(v-1)**2); sc=min(sc*min(1,W*.86/g.width),W*.97/g.width); g=g.resize((max(1,int(g.width*sc)),max(1,int(g.height*sc))),Image.LANCZOS); A=(10*math.exp(-u*5)+2)*k if sty=="slam" else 0; put(im,g,W/2+A*math.sin(t*131),H*y+A*math.cos(t*97))
    if 12.1<=t<14:                      # aura counter races up, then locks
        u=min(1,(t-12.1)/.9); n=int(9999*(1-(1-u)**3)); g=glyphs(f"+{n} AURA",F(L,150),NOX); sc=min(1,W*.90/g.width)*(1+.10*math.exp(-max(0,t-13)*9)*(t>=13)); g=g.resize((int(g.width*sc),int(g.height*sc)),Image.LANCZOS); put(im,g,W/2,H*.80)
HIT=[(2,22,6),(2.5,22,6),(3,28,5),(7.25,12,6),(10,52,2.6),(11.5,12,5),(12,14,5),(14,12,5)]
FL=[(7.25,.22,.14),(10.12,.34,.22)]; IMPACT=[(10.0,10.12)]
def power(t): return .45 if 2<=t<3.5 else .8*max(0,t-9)**1.5 if 9<=t<10 else math.exp(-(t-10.12)*1.6) if 10.12<=t<12 else 0
yy,xx=np.mgrid[-1:1:H*1j,-1:1:W*1j]; VIG=(1-.28*np.clip((xx**2*.8+yy**2*.75),0,1.5)**1.5)[...,None].astype(np.float32); G=((yy+1)/2)[...,None].astype(np.float32)
def grade(a,t):                         # vertical colour gradient, soft-light: cold before the drop, sunset after
    u=min(1,max(0,(t-10)/1.0)); top=np.array([60,70,190],np.float32)*(1-u)+np.array([120,50,200],np.float32)*u; bot=np.array([20,110,150],np.float32)*(1-u)+np.array([255,140,50],np.float32)*u; if15=max(0,(t-15.3)/.7); c=(top*(1-G)+bot*G)/255; c=c*(1-if15*.6)+.5*if15*.6; x=a/255; s=(1-2*c)*x*x+2*c*x; return (x*.74+s*.26)*255
def finish(im,t,n):
    if any(a<=t<b for a,b in IMPACT):
        l=np.asarray(im.convert("L").filter(ImageFilter.GaussianBlur(1.5*k)),np.float32); m=(l>105)[...,None].astype(np.float32); m=np.clip(np.abs(m-(lines(n//2,1.6,.34)>.2)),0,1); return np.array([10,5,24],np.float32)*(1-m)+np.array([232,205,165],np.float32)*m
    a=grade(np.asarray(im,np.float32),t); p=power(t)
    if p>.05: a=a+(np.array([255,214,170] if t>=8 else [200,170,255],np.float32)-a)*lines(n//2,min(1,p),.42)*min(.6,p)
    s=int(round(6*k*min(1,p)))
    if s: a=np.stack([np.roll(a[...,0],s,1),a[...,1],np.roll(a[...,2],-s,1)],-1)
    return a*VIG
def frame(n):
    t=n/FPS+1e-6; im=Image.open(f"{fr}/{n:04d}.jpg").convert("RGB"); sx=sy=0.; zoom=1.
    for a,A,d in HIT:
        if a-1e-5<=t<a+1.5: e=A*k*math.exp(-(t-a)*d); sx+=e*math.sin((t-a)*88+1); sy+=e*math.cos((t-a)*71); zoom+=.0020*e/k
    if 8.8<=t<10: q=(t-8.8)*6*k; sx+=q*math.sin(t*140); sy+=q*math.cos(t*113)
    zoom=max(zoom,1+2.2*max(abs(sx),abs(sy))/W); iw,ih=im.size; cw,ch=iw/zoom,ih/zoom; cx,cy=iw/2+sx*iw/W,ih/2+sy*iw/W; im=im.resize((W,H),Image.LANCZOS,box=(max(0,cx-cw/2),max(0,cy-ch/2),min(iw,cx+cw/2),min(ih,cy+ch/2))); a=finish(im,t,n)
    for f0,g,d in FL:
        if f0-1e-5<=t<f0+d: a=a+(255-a)*g*(1-(t-f0)/d)
    im=Image.fromarray(a.clip(0,255).astype(np.uint8)).convert("RGBA"); caption(im,t); return im.convert("RGB")
def raw(n): return frame(n).tobytes()
if len(sys.argv)>6:
    for x in sys.argv[5].split(","): n=round(float(x)*FPS); frame(n).save(f"{sys.argv[6]}{n:04d}.jpg",quality=92)
    sys.exit()
ff=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",snd,"-map","0:v","-map","1:a","-c:v","libx264","-crf","18","-preset","medium","-pix_fmt","yuv420p","-c:a","aac","-b:a","256k","-t",str(D),"-movflags","+faststart",out],stdin=subprocess.PIPE)
with mp.get_context("fork").Pool(4) as pool:
    for b in range(0,D*FPS,32):
        for r in pool.map(raw,range(b,min(D*FPS,b+32)),4): ff.stdin.write(r)
ff.stdin.close(); sys.exit(ff.wait())
