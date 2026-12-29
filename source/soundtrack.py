"""Original soundtrack for "Don't Make a Sound". 120 BPM: every beat is 0.5 s, so cuts land on the grid."""
import sys, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
SR=48000; DUR=38.0; N=int(SR*DUR); rng=np.random.default_rng(7)
out=sys.argv[1]
T=lambda d: np.arange(int(d*SR))/SR
def filt(x,lo=None,hi=None,o=2):
    if lo and hi: s=butter(o,[lo,hi],'band',fs=SR,output='sos')
    elif lo: s=butter(o,lo,'high',fs=SR,output='sos')
    else: s=butter(o,hi,'low',fs=SR,output='sos')
    return sosfilt(s,x)
def noise(d): return rng.standard_normal(int(d*SR))
def fade(x,a=.005,r=.02):
    x=x.copy(); n=max(1,int(a*SR)); m=max(1,int(r*SR)); x[:n]*=np.linspace(0,1,n); x[-m:]*=np.linspace(1,0,m); return x
mix=np.zeros((N,2)); wet=np.zeros((N,2))
def put(x,t,g=1.,pan=0.,rev=0.):
    i=int(t*SR); x=x[:max(0,N-i)]; a=(pan+1)*np.pi/4
    st=np.stack([x*np.cos(a),x*np.sin(a)],1)*g*1.414
    mix[i:i+len(x)]+=st; wet[i:i+len(x)]+=st*rev
def norm(x): return x/(np.abs(x).max()+1e-9)
hz=lambda m: 440*2**((m-69)/12)
# --- instruments
def teacup(m,d=.7):           # tuned china cup: inharmonic partials, the signature lead
    t=T(d); f=hz(m)
    x=sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*k) for r,a,k in((1,1,6),(2.74,.55,10),(5.2,.3,17),(8.1,.16,28)))
    return fade(norm(x+.25*filt(noise(d),4000)*np.exp(-t*220)),.0008)
def kick(d=.45):
    t=T(d); return fade(np.tanh(2.2*np.sin(2*np.pi*(46*t+ 11*(1-np.exp(-t*28))))*np.exp(-t*7)),.001)
def bass(m,d):
    t=T(d); f=hz(m); ph=2*np.pi*np.cumsum(f*(1+.8*np.exp(-t*35)))/SR
    x=.62*np.tanh(3.2*np.sin(ph))+.42*np.tanh(2.5*np.sin(2*ph))+.24*np.tanh(2*np.sin(4*ph))   # upper octaves survive phone speakers
    return fade(x*np.exp(-t*1.3)*.8,.002,.05)
def clap():
    t=T(.3); e=sum(np.exp(-np.clip(t-o,0,9)*(90 if o<.02 else 17))*(t>=o) for o in(0,.011,.022))
    return norm(filt(noise(.3),900,6000)*e)
def hat(d=.05): return filt(noise(d),7500)*np.exp(-T(d)*75)*.35
def boom(d=3.):
    t=T(d); return fade(np.tanh(2.5*np.sin(2*np.pi*(32*t+9*(1-np.exp(-t*9))))*np.exp(-t*1.5))+.35*filt(noise(d),None,500)*np.exp(-t*3),.001,.3)
def crack():
    t=T(2.2); return norm(filt(noise(2.2),1200)*np.exp(-t*16)+1.6*filt(noise(2.2),60,900)*np.exp(-t*2.6)*(1+.6*np.sin(2*np.pi*11*t)))
def rumble(d):
    t=T(d); return norm(filt(noise(d),28,140)*(1+.5*np.sin(2*np.pi*.7*t)))
def braam(m,d):
    t=T(d); f=hz(m); x=sum(np.sign(np.sin(2*np.pi*f*k*t+k))/1 for k in(1,1.006,.994,2.003))
    x=filt(x,None,900); return fade(norm(np.tanh(x))*np.exp(-t*.9),.03,.3)
def pad(ms,d):
    t=T(d); x=0
    for m in ms:
        for c in(-.07,0,.07):
            f=hz(m+c); x=x+sum(np.sin(2*np.pi*f*k*t+rng.random()*6)/k**1.6 for k in range(1,7))
    return norm(x)*np.clip(t/.8,0,1)*np.clip((d-t)/.4,0,1)
def slurp(d=1.):
    t=T(d); u=t/d; x=np.zeros_like(t); src=noise(d)
    n=24
    for i in range(n):          # moving mouth resonance
        c=520+1500*(i/n)**1.5; w=np.exp(-((u-(i+.5)/n)/(1.1/n))**2); x+=filt(src,c*.75,c*1.35)*w
    bub=.45+.55*np.abs(np.sin(2*np.pi*np.cumsum(19+14*u)/SR+1.5*np.sin(2*np.pi*7*t)))
    return fade(norm(x*bub*np.sin(np.pi*np.clip(u,0,1)**.8)**.5),.03,.05)
def kettle(d):
    t=T(d); u=t/d; f=700+1900*u**1.7; f=f*(1+.007*np.sin(2*np.pi*(6+5*u)*t)); p=2*np.pi*np.cumsum(f)/SR
    return fade(norm(np.sin(p)+.45*np.sin(2.005*p)+.2*np.sin(3.01*p)+.35*filt(noise(d),2500,7000))*u**1.8,.05,.004)
def breath(d):
    t=T(d); return fade(norm(filt(noise(d),350,2600))*np.sin(np.pi*np.clip(t/d,0,1))**.7,.05,.08)
def whoosh(d): 
    t=T(d); return fade(norm(filt(noise(d),200,5000))*(t/d)**3,.01,.005)
def pour(d):
    t=T(d); x=filt(noise(d),500,2200)*.35
    for _ in range(int(d*38)):
        s=rng.uniform(0,d-.06); q=T(.05); f=rng.uniform(600,1000)+500*s/d; b=np.sin(2*np.pi*(f*q+2500*q*q))*np.exp(-q*80); i=int(s*SR); x[i:i+len(b)]+=b*rng.uniform(.3,1)
    return fade(norm(x),.1,.1)
# --- 0-2 hook: the Storm
put(boom(2.6),0,.8,rev=.2); put(braam(26,2.4),0,.5,rev=.5); put(fade(rumble(6),.02,.02),0,.35); put(crack(),0.,.25,.3,.4)
# --- 2-6 rule: heartbeat, lights going out one by one, dark pad
put(pad([38,45,50,51],4.),2,.17,rev=.6)
for b in(2,2.25,3,3.25,4,4.25,5,5.25): put(kick(.3),b,.42 if b%1==0 else .28)
for i,b in enumerate((3,4,4.5,5,5.25,5.5)): put(clap()*np.exp(-T(.3)*25),b,.22,(-1)**i*.7,.5)
for b,m in((2,74),(3.5,75),(4,74),(5.5,70)): put(teacup(m),b,.13,.2,.8)
# --- 6-8 total silence, then the slurp
put(slurp(1.05),6.45,.62,rev=.12)
# --- beat engine
RIFF=[(0,74),(.75,74),(1,75),(1.5,74),(2,70),(2.75,69),(3,70),(3.5,67)]   # own D-phrygian hook, in beats/2
def groove(t0,bars,g=1.,full=True):
    for k in range(bars):
        s=t0+2*k; root=(26,26,27,24)[k%4]
        for o in(0,.75,1.25): put(kick(),s+o,.62*g)
        put(clap(),s+1,.34*g,0,.25)
        for o in np.arange(0,2,.25): put(hat(),s+o,.3*g,.35 if int(o*4)%2 else -.35)
        for o in(1.625,1.75,1.875): put(hat(.04),s+o,.22*g,.5)
        for o,d,m in((0,.7,root),(.75,.45,root),(1.25,.7,root+(12 if k%2 else 0))): put(bass(m+0,d),s+o,.42*g)
        if full:
            for o,m in RIFF: put(teacup(m+(12 if k%2 else 0),.5),s+o/2,.40*g,.15*(-1)**int(o),.3)
# --- 8-13 panic
put(boom(),8,.6,rev=.2); groove(8,2,.72,True); put(fade(whoosh(1.)),12,.35,rev=.2)
# --- 13-15 "Tea." : nothing but a clock-dry cup
put(teacup(74,.5),13.05,.3,rev=.25)
# --- 15-21 threat: rising stomps plus the kettle whistle
put(braam(26,2),15,.42,rev=.4); put(braam(27,2),17,.45,rev=.4); put(braam(29,2),19,.48,rev=.4)
b=15.
while b<20.95:
    put(kick(.3),b,.35+.03*(b-15)); b+=.5 if b<17 else .25 if b<19.5 else .125
put(rumble(6)*np.linspace(.2,1,6*SR),15,.35); put(kettle(4.),17,.34,rev=.12)
mix[int(20.9*SR):int(20.98*SR)]*=.1                                  # tiny gap makes the strike hit harder
put(crack(),20.98,1.9); put(boom(1.),20.98,.7)
# hard cut to silence
i,j=int(21.75*SR),int(22.0*SR); 
cut=np.ones(N); cut[i:j]=np.linspace(1,0,j-i)**2; cut[j:]=0
mix*=cut[:,None]
# --- 21-25 silence, tink, line; 25-26 he blows
put(teacup(86,1.4),23.5,.6,rev=.5)
put(breath(1.),25.,.42,rev=.1); put(whoosh(.5),25.5,.25)
# --- 26-31 THE DROP
put(boom(3.5),26,.85,rev=.25); groove(26,2,1.); put(pad([50,57,62,65],5.),26,.16,rev=.5)
for o in(0,.75,1.25): pass
put(kick(),30,.62); put(bass(26,1.),30,.42); put(boom(1.4),30,.45,rev=.3)
# --- 31-35 tiny cloud: music-box cups
for o,m in((0,74),(.5,81),(1,79),(1.5,74),(2,75),(2.5,79),(3,74)): put(teacup(m+12,1.),31+o,.17,.3*np.sin(o*3),.9)
# --- 35-38 pour, then a slurp that the loop swallows
put(pour(1.7),35,.2,rev=.1); put(slurp(1.),36.95,.55,rev=.1)
# --- reverb, master
ir_n=int(1.6*SR); ir=rng.standard_normal((ir_n,2))*np.exp(-np.arange(ir_n)/SR*4.2)[:,None]
for c in(0,1): ir[:,c]=filt(ir[:,c],250,6500)
ir/=np.sqrt((ir**2).sum(0))
rv=np.stack([fftconvolve(wet[:,c],ir[:,c])[:N] for c in(0,1)],1)
def gate(a,b,f=.12):          # keep the comic silences truly silent
    i,j=int(a*SR),int(b*SR); n=int(f*SR); rv[i:i+n]*=np.linspace(1,0,n)[:,None]; rv[i+n:j]=0
gate(6.0,6.45); gate(21.75,23.5); gate(13.0,13.05)
i,j=int(5.97*SR),int(6.*SR); k=int(6.45*SR); mix[i:j]*=np.linspace(1,0,j-i)[:,None]; mix[j:k]=0
i,j=int(12.98*SR),int(13.*SR); k=int(13.05*SR); mix[i:j]*=np.linspace(1,0,j-i)[:,None]; mix[j:k]=0
x=mix+.6*rv
for c in(0,1): x[:,c]=filt(x[:,c],25)
x=np.tanh(1.25*x); x*=.89/np.abs(x).max()
x[-int(.01*SR):]*=np.linspace(1,0,int(.01*SR))[:,None]
wavfile.write(out+"/soundtrack_38s.wav",SR,(x*32767).astype(np.int16))
s=x[int(18.5*SR):int(28*SR)].copy(); n=int(.3*SR); s[:n]*=np.linspace(0,1,n)[:,None]; m=int(.4*SR); s[-m:]*=np.linspace(1,0,m)[:,None]
wavfile.write(out+"/signature_sting.wav",SR,(s*32767).astype(np.int16))
