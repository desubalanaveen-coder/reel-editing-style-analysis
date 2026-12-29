"""Soundtrack + voices for "It Eats the Light" (16 s, 120 BPM). Reuses the instruments from soundtrack.py and the approved voices from voices.py.
usage: python aura_sound.py modeldir out.wav"""
import sys,os,re,numpy as np,soundfile as sf
here=os.path.dirname(os.path.abspath(__file__)); md,out=sys.argv[1:3]; DR=16.
A={"__name__":"inst"}; sys.argv=["x",here]; exec(open(here+"/soundtrack.py").read().split("# --- 0-2 hook")[0],A); globals().update({k:v for k,v in A.items() if not k.startswith("__") and k not in("out","sys")})
n=int(DR*SR); mix=A["mix"]; wet=A["wet"]
i0=open(here+"/soundtrack.py").read(); exec(i0[i0.index("# --- beat engine"):i0.index("# --- 8-13 panic")],A); groove=A["groove"]
def shing(d=1.2): t=T(d); return fade(norm(sum(np.sin(2*np.pi*f*t*(1+.01*t))*np.exp(-t*k) for f,k in((2217,4),(3321,5),(4989,7),(7433,9)))+.4*filt(noise(d),6000)*np.exp(-t*12)),.004,.1)
def clunk(): t=T(.35); return norm(filt(noise(.35),180,2600)*np.exp(-t*45)+.8*np.sin(2*np.pi*(95*t))*np.exp(-t*20)+.25*np.sin(2*np.pi*1180*t)*np.exp(-t*30))
def splash(): t=T(.3); return norm(filt(noise(.3),500,5000)*np.exp(-t*16)*np.clip(t/.01,0,1)+.8*np.sin(2*np.pi*70*t)*np.exp(-t*22))
rain=filt(noise(DR),1200,9000); e=np.interp(np.arange(n)/SR,[0,5.4,5.7,7.9,8.4,9.9,10,16],[1,1,.55,.55,.04,.02,.8,1]); rain=rain[:n]*e; put(rain,0,.030,-.6); put(np.roll(rain,9000),0,.030,.6)
# lamps die, the Dark speaks
put(boom(2.4),0,.45,rev=.2); put(pad([38,45,50,51],3.4),0,.13,rev=.5); put(fade(rumble(3.5),.3,.1),0,.30)
for k in range(6): put(clunk(),.45+.27*k,(.26+.04*k)*(.25 if k in(2,3) else 1),(-1)**k*.6,.45)
for b in(2,2.5,3): put(braam(26,.9),b,.45,rev=.35); put(boom(1.1),b,.62)
# footsteps through water, heart underneath
for k in range(4): put(splash(),3.5+.5*k,.26+.05*k,(-1)**k*.3,.25); put(kick(.3),3.5+.5*k,.36); put(kick(.3),3.72+.5*k,.20)
put(teacup(74),4.0,.12,.3,.8); put(teacup(75),5.0,.12,-.3,.8)
put(teacup(86,1.2),7.0,.30,rev=.6); put(shing(),7.25,.30,rev=.5); put(boom(.8),7.25,.40)
# charge
put(kettle(1.92),8,.30,rev=.12); put(rumble(1.92)*np.linspace(.2,1,int(1.92*SR)),8,.42); put(whoosh(1.9),8,.30,rev=.2); put(braam(29,1.8),8,.36,rev=.3)
b=8.
while b<9.86: put(kick(.25),b,.32+.10*(b-8)); b+=.25 if b<9 else .125 if b<9.5 else .0625
# drop: relight notes climb with the lamps
put(crack(),10,1.1); put(boom(3.),10,.90,rev=.25); groove(10,2,1.); put(pad([50,57,62,65],4.),10,.15,rev=.5)
for k,m in enumerate((74,75,79,81,82,86)): put(teacup(m+12,.8),10.25+.22*k,.30,(-1)**k*.6,.7)
# lights on, sip, last lamp flickers into the loop
put(kick(),14,.6); put(boom(1.6),14,.45,rev=.3); put(pad([50,57,62,65],2.),14,.10,rev=.4); put(slurp(.95),14.72,.55,rev=.1)
for b in(15.46,15.58,15.71): put(clunk(),b,.16,.3,.3)
ir_n=int(1.6*SR); ir=rng.standard_normal((ir_n,2))*np.exp(-np.arange(ir_n)/SR*4.2)[:,None]
for c in(0,1): ir[:,c]=filt(ir[:,c],250,6500)
ir/=np.sqrt((ir**2).sum(0)); wet[int(9.88*SR):int(10*SR)]=0; mix[int(9.90*SR):int(10*SR)]*=.03
x=(mix+.6*np.stack([fftconvolve(wet[:,c],ir[:,c])[:len(mix)] for c in(0,1)],1))[:n]
for c in(0,1): x[:,c]=filt(x[:,c],25)
x=np.tanh(1.2*x); x*=.85/np.abs(x).max(); bed="/tmp/_aura_bed_%d.wav"%os.getpid(); sf.write(bed,x,SR)
# voices: same people as episode 1
Vn={"__name__":"v"}; sys.argv=["x",md,bed,"/dev/null"]; exec(open(here+"/voices.py").read().split("# start, latest end")[0],Vn); os.remove(bed); mon,nx,na=Vn["monster"],Vn["nox"],Vn["narr"]
crisp=lambda v: v+1.3*np.stack([filt(v[:,c],2200) for c in(0,1)],1)      # lifts the consonants over the rain
V=np.zeros((n+3*SR,2)); duck=np.ones(n); u=np.arange(n)/SR
for a,b,v,lv in((.15,1.95,crisp(na("It eats every light.")),.86),(2.0,3.5,mon("No more light!",.95,-4),.95),(5.80,7.0,nx("You missed one.",.95),.78)):
    d=np.abs(v).max(1); dry=np.where(d>.06*d.max())[0][-1]/SR; i=int(a*SR); V[i:i+len(v)]+=(v*lv/np.abs(v).max())[:len(V)-i]; print(f"{a:.2f} -> {a+dry:.2f} (room until {b})"); duck=np.minimum(duck,1-(.80 if a<1 else .60)*np.clip(np.minimum((u-a+.05)/.05,(a+dry+.12-u)/.15),0,1))
y=x*duck[:,None]*.95+V[:n]; y*=.86; k=.62; y=np.where(np.abs(y)>k,np.sign(y)*(k+(.80-k)*np.tanh((np.abs(y)-k)/(.80-k))),y); y[-480:]*=np.linspace(1,0,480)[:,None]; sf.write(out,y,SR,subtype="PCM_16"); print("peak",np.abs(y).max())
