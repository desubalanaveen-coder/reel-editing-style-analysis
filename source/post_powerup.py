"""Anime finishing for the power-up clip: glow, speed lines, impact frames, colour split, shake, captions.
usage: python post_powerup.py framesdir soundtrack.wav out.mp4 width"""
import sys,os,math,random,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
fr,snd,out,W=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]); H=W*16//9; k=W/1080; FPS=24; T0,T1=18.5,28.5; here=os.path.dirname(os.path.abspath(__file__))
F=lambda n,s:ImageFont.truetype(f"{here}/fonts/{n}.ttf",int(s*k))
CAP=[(18.5,19.45,"LAST WARNING.","rubik-wet-paint",128,(226,234,255),.13),(23.75,24.3,"Thanks.","lilita-one",120,(255,201,40),.80),(24.3,24.98,"It was cold.","lilita-one",120,(255,201,40),.80)]
HIT=[(20,10,4),(20.98,46,4),(26,56,2.4),(27.25,20,5)]; FL=[(20.94,1,.14),(26.0,1,.30)]
IMPACT={round(20.98*FPS)+3:0,round(20.98*FPS)+4:1,round(26*FPS)+2:1,round(26*FPS)+3:0}
yy,xx=np.mgrid[-1:1:H*1j,-1:1:W*1j]; VIG=(1-.32*np.clip((xx**2*.8+yy**2*.75),0,1.5)**1.5)[...,None].astype(np.float32)
def lines(seed,amt,inner,cx=.5,cy=.42):
    q=random.Random(seed); im=Image.new("L",(W,H)); d=ImageDraw.Draw(im); R=1.3*H; x0,y0=cx*W,cy*H
    for _ in range(int(120*amt)):
        a=q.uniform(0,2*math.pi); w=q.uniform(.002,.013); r0=inner*H*q.uniform(.9,1.6); d.polygon([(x0+r0*math.cos(a),y0+r0*math.sin(a)),(x0+R*math.cos(a-w),y0+R*math.sin(a-w)),(x0+R*math.cos(a+w),y0+R*math.sin(a+w))],fill=q.randint(90,220))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(1.2*k+.3)),np.float32)[...,None]/255
def cap(im,t):
    d=ImageDraw.Draw(im)
    for a,b,s,fn,sz,c,y in CAP:
        if a<=t<b:
            u=min(1,(t-a)/.14); f=F(fn,sz*(1.5-.5*u if "wet" in fn else .7+.3*u)); st=int(sz*k*.09); x=W/2-f.getlength(s)/2; yy_=H*y-sz*k*.6; j=3*k*math.sin(t*130) if "wet" in fn else 0
            d.text((x+j+st*.6,yy_+st*1.2),s,font=f,fill=(6,6,22),stroke_width=st,stroke_fill=(6,6,22)); d.text((x+j,yy_),s,font=f,fill=c,stroke_width=st,stroke_fill=(14,14,44))
ff=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-ss",str(T0),"-t",str(T1-T0),"-i",snd,"-map","0:v","-map","1:a","-af",f"afade=t=in:d=0.15,afade=t=out:st={T1-T0-.5}:d=0.5","-c:v","libx264","-crf","17","-preset","medium","-pix_fmt","yuv420p","-c:a","aac","-b:a","256k","-movflags","+faststart",out],stdin=subprocess.PIPE)
for n in range(round(T0*FPS),round(T1*FPS)):
    t=n/FPS; im=Image.open(f"{fr}/{n//2:04d}.jpg").convert("RGB"); sx=sy=0.; zoom=1.
    for a,A,d in HIT:
        if a<=t<a+1.6: e=A*k*math.exp(-(t-a)*d); sx+=e*math.sin((t-a)*88+1); sy+=e*math.cos((t-a)*71); zoom+=.003*e/k
    if 20<=t<20.95: q=(t-20)*9*k; sx+=q*math.sin(t*140); sy+=q*math.cos(t*113); zoom+=.05*(t-20)**2
    zoom=max(zoom,1+2.2*max(abs(sx),abs(sy))/W); iw,ih=im.size; cw,ch=iw/zoom,ih/zoom; cx,cy=iw/2+sx*iw/W,ih/2+sy*iw/W
    im=im.resize((W,H),Image.LANCZOS,box=(max(0,cx-cw/2),max(0,cy-ch/2),min(iw,cx+cw/2),min(ih,cy+ch/2))); a=np.asarray(im,np.float32)
    small=im.resize((W//4,H//4)); b=np.asarray(small,np.float32); b=np.clip(b-150,0,None)*1.6          # glow from bright areas
    g=sum(np.asarray(Image.fromarray(b.clip(0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r*k)).resize((W,H),Image.BILINEAR),np.float32)*w for r,w in((5,.45),(18,.55)))
    a=255-(255-a.clip(0,255))*(255-g.clip(0,255))/255
    pw=.7*max(0,t-20) if 20<=t<21.0 else 1 if 21<=t<21.5 else math.exp(-(t-26)*1.1) if t>=26 else 0
    if pw>.05: a=a+(np.array([255,236,190],np.float32)-a)*lines(n//2,pw,.40)*min(.75,pw)
    s=int(round(7*k*pw))
    if s: a=np.stack([np.roll(a[...,0],s,1),a[...,1],np.roll(a[...,2],-s,1)],-1)
    if n in IMPACT:                                      # two-tone manga frames on the biggest hits
        l=np.asarray(im.convert("L").filter(ImageFilter.GaussianBlur(1.5*k)),np.float32); m=(l>70)[...,None].astype(np.float32); m=1-m if IMPACT[n] else m; ln=lines(n,1.6,.34); m=np.clip(np.abs(m-(ln>.2)),0,1); a=np.array([8,6,20],np.float32)*(1-m)+np.array([255,238,200],np.float32)*m
    else: a=a*VIG
    for f0,gn,d in FL:
        if f0<=t<f0+d and n not in IMPACT: a=a+(255-a)*gn*(1-(t-f0)/d)
    im=Image.fromarray(a.clip(0,255).astype(np.uint8)); cap(im,t); ff.stdin.write(im.tobytes())
ff.stdin.close(); sys.exit(ff.wait())
