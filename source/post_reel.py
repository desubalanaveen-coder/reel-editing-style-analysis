"""Full-reel finishing: glow, speed lines, manga frames, shake, captions, soundtrack. usage: python post_reel.py framesdir soundtrack out.mp4 width"""
import sys,os,math,random,subprocess,multiprocessing as mp,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
fr,snd,out,W=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]); H=W*16//9; FPS=24; D=38; here=os.path.dirname(os.path.abspath(__file__))
k=W/1080
F=lambda n,s:ImageFont.truetype(f"{here}/fonts/{n}.ttf",int(s*k))
L,Z="lilita-one","rubik-wet-paint"
NOX,STORM,TOWN,PUFF=(255,201,40),(226,234,255),(255,255,255),(205,214,255)
# start,end,text,font,size,colour,y(0-1),style
CAP=[(0,1.95,"DON'T MAKE\nA SOUND.",L,150,STORM,.565,"slam"),
(2.0,3.95,"When the Storm walks,",L,84,TOWN,.76,"pop"),(4.0,5.95,"everyone goes silent.",L,84,TOWN,.125,"pop"),
(6.45,7.6,"sluuurp",L,150,NOX,.78,"wave"),
(8,8.48,"WHAT.",Z,250,STORM,.80,"slam"),(9,9.48,"WAS.",Z,250,STORM,.80,"slam"),(10,10.98,"THAT?!",Z,270,STORM,.80,"slam"),
(13.45,14.95,"Tea.",L,130,NOX,.80,"pop"),
(15,16.7,"LAST.",Z,260,STORM,.84,"slam"),(17,18.7,"WARNING.",Z,190,STORM,.17,"slam"),
(23.75,24.3,"Thanks.",L,120,NOX,.79,"pop"),(24.3,24.98,"It was cold.",L,120,NOX,.79,"pop"),
(32.6,34.5,"…can I have some?",L,88,PUFF,.17,"pop"),(36.95,38,"sluuu—",L,150,NOX,.78,"wave")]
def glyphs(txt,f,col,dy=None):
    st=int(f.size*.09); lines=txt.split("\n"); lh=int(f.size*1.05); w=int(max(f.getlength(l) for l in lines))+6*st; h=lh*len(lines)+8*st
    im=Image.new("RGBA",(w,h)); sh=Image.new("RGBA",(w,h)); d=ImageDraw.Draw(im); ds=ImageDraw.Draw(sh)
    for i,l in enumerate(lines):
        x=(w-f.getlength(l))/2
        for j,c in enumerate(l):
            yy=2*st+i*lh+(dy(j) if dy else 0); xx=x+f.getlength(l[:j])
            ds.text((xx+st*.5,yy+st*1.1),c,font=f,fill=(8,8,30,210),stroke_width=st,stroke_fill=(8,8,30,210))
        for pas in(0,1):
            for j,c in enumerate(l):
                yy=2*st+i*lh+(dy(j) if dy else 0); xx=x+f.getlength(l[:j])
                if pas==0: d.text((xx,yy),c,font=f,fill=(14,14,44),stroke_width=st,stroke_fill=(14,14,44,255))
                else: d.text((xx,yy),c,font=f,fill=col)
    sh=sh.filter(ImageFilter.GaussianBlur(st*.8)); sh.alpha_composite(im); return sh
cache={}
def caption(im,t):
    for i,(a,b,s,fn,sz,col,y,sty) in enumerate(CAP):
        if not a-1e-6<=t<b: continue
        u=t-a
        if sty=="wave": g=glyphs(s,F(fn,sz),col,lambda j:math.sin(t*16-j*.9)*sz*k*.09); sc=.7+.3*min(1,u/.9)
        else:
            if i not in cache: cache[i]=glyphs(s,F(fn,sz),col)
            g=cache[i]; v=min(1,u/(.12 if sty=="slam" else .18)); sc=(1.7-.7*v) if sty=="slam" else .6+.4*(1+1.9*(v-1)**3+.9*(v-1)**2)
        q=min(1,W*.92/g.width); g=g.resize((max(1,int(g.width*sc*q)),max(1,int(g.height*sc*q))),Image.LANCZOS)
        jx=jy=0
        if sty=="slam": A=(10*math.exp(-u*5)+2.5)*k; jx,jy=A*math.sin(t*131),A*math.cos(t*97)
        im.alpha_composite(g,(max(0,int(W/2-g.width/2+jx)),max(0,int(H*y-g.height/2+jy)))) if g.width<=W else im.alpha_composite(g.crop(((g.width-W)//2,0,(g.width+W)//2,g.height)),(0,max(0,int(H*y-g.height/2+jy))))
HIT=[(0,16,3),(8,22,5),(9,18,6),(10,24,4),(15,20,4),(17,24,4),(19,10,4),(20.98,46,4),(26,56,2.4),(27.25,18,5),(29.5,8,5)]
FL=[(0,.35,.15),(20.95,.55,.20),(26,.60,.30)]          # kept to well under three flashes a second
IMPACT=[(21.12,21.25),(26.12,26.25)]
def lines(seed,amt,inner,cx=.5,cy=.42):
    q=random.Random(seed); im=Image.new("L",(W,H)); d=ImageDraw.Draw(im); R=1.3*H; x0,y0=cx*W,cy*H
    for _ in range(int(120*amt)):
        a=q.uniform(0,2*math.pi); w=q.uniform(.002,.013); r0=inner*H*q.uniform(.9,1.6); d.polygon([(x0+r0*math.cos(a),y0+r0*math.sin(a)),(x0+R*math.cos(a-w),y0+R*math.sin(a-w)),(x0+R*math.cos(a+w),y0+R*math.sin(a+w))],fill=q.randint(90,220))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(1.2*k+.3)),np.float32)[...,None]/255
def power(t): return .7*max(0,t-20) if 20<=t<21 else 1 if 21<=t<21.5 else math.exp(-(t-26)*1.1) if 26<=t<28.5 else .55 if 8<=t<8.5 or 9<=t<9.5 or 10<=t<11 else 0
def finish(im,t,n):
    if any(a<=t<b for a,b in IMPACT):
        l=np.asarray(im.convert("L").filter(ImageFilter.GaussianBlur(1.5*k)),np.float32); m=(l>70)[...,None].astype(np.float32); m=np.clip(np.abs(m-(lines(n//3,1.6,.34)>.2)),0,1); return np.array([8,6,20],np.float32)*(1-m)+np.array([225,208,180],np.float32)*m
    a=np.asarray(im,np.float32); b=np.clip(np.asarray(im.resize((W//4,H//4)),np.float32)-150,0,None)*1.6; b=Image.fromarray(b.clip(0,255).astype(np.uint8))
    g=sum(np.asarray(b.filter(ImageFilter.GaussianBlur(q*k)).resize((W,H),Image.BILINEAR),np.float32)*w for q,w in((5,.40),(18,.50))); a=255-(255-a)*(255-g.clip(0,255))/255; p=power(t)
    if p>.05: a=a+(np.array([255,236,190] if t>=20 else [205,215,255],np.float32)-a)*lines(n//2,p,.40)*min(.75,p)
    s=int(round(7*k*p))
    if s: a=np.stack([np.roll(a[...,0],s,1),a[...,1],np.roll(a[...,2],-s,1)],-1)
    return a*VIG
yy,xx=np.mgrid[-1:1:H*1j,-1:1:W*1j]; VIG=(1-.30*np.clip((xx**2*.8+yy**2*.75),0,1.5)**1.5)[...,None].astype(np.float32)
last=(None,None)
def frame(n):
    global last
    t=n/FPS; i=n//2
    if last[0]!=i: last=(i,Image.open(f"{fr}/{i:04d}.jpg").convert("RGB"))
    im=last[1]; sx=sy=0.; zoom=1.0
    for a,A,d in HIT:
        if t>=a-1e-6 and t<a+1.5: e=A*k*math.exp(-(t-a)*d); sx+=e*math.sin((t-a)*88+1); sy+=e*math.cos((t-a)*71); zoom+=.0022*e/k
    if 20<=t<20.95: q=(t-20)*7*k; sx+=q*math.sin(t*140); sy+=q*math.cos(t*113)
    zoom=max(zoom,1+2.2*max(abs(sx),abs(sy))/W); iw,ih=im.size; cw,ch=iw/zoom,ih/zoom; cx,cy=iw/2+sx*iw/W,ih/2+sy*iw/W
    im=im.resize((W,H),Image.LANCZOS,box=(max(0,cx-cw/2),max(0,cy-ch/2),min(iw,cx+cw/2),min(ih,cy+ch/2)))
    a=finish(im,t,n)
    for f0,g,d in FL:
        if f0-1e-6<=t<f0+d: a=a+(255-a)*g*(1-(t-f0)/d)
    im=Image.fromarray(a.clip(0,255).astype(np.uint8)).convert("RGBA"); caption(im,t); return im.convert("RGB").tobytes()
ff=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",snd,"-map","0:v","-map","1:a","-c:v","libx264","-crf","18","-preset","medium","-pix_fmt","yuv420p","-af","volume=-2.2dB","-c:a","aac","-b:a","256k","-t",str(D),"-movflags","+faststart",out],stdin=subprocess.PIPE)
with mp.get_context("fork").Pool(4) as pool:      # frames are independent; small batches keep memory low
    for b in range(0,D*FPS,32):
        for raw in pool.map(frame,range(b,min(D*FPS,b+32)),4): ff.stdin.write(raw)
ff.stdin.close(); sys.exit(ff.wait())
