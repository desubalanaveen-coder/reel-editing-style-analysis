"""Spoken dialogue (Kokoro-82M, Apache-2.0) mixed over the soundtrack, music ducked under each line.
usage: python voices.py modeldir soundtrack.wav out.wav [voices_only.wav]   (modeldir: kokoro-v1.0.onnx, voices-v1.0.bin)"""
import sys,numpy as np,soundfile as sf
from scipy.signal import resample_poly,butter,sosfilt,fftconvolve
from kokoro_onnx import Kokoro
md,snd,out=sys.argv[1:4]; K=Kokoro(md+"/kokoro-v1.0.onnx",md+"/voices-v1.0.bin"); mix,SR=sf.read(snd,always_2d=True); N=len(mix); rng=np.random.default_rng(4)
flt=lambda x,f,t,o=2: sosfilt(butter(o,f,t,fs=SR,output="sos"),x)
def say(txt,voice,speed,semi=0.,lang="en-us"):
    x,sr=K.create(txt,voice=voice,speed=speed,lang=lang); x=resample_poly(x,SR,int(sr)); r=2**(semi/12)
    if semi: x=np.interp(np.arange(0,len(x)-1,r),np.arange(len(x)),x)                       # pitch and size together
    e=np.convolve(np.abs(x),np.ones(480)/480,"same"); on=np.where(e>.035*e.max())[0]; x=x[max(0,on[0]-int(.07*SR)):on[-1]+int(.10*SR)]; x[-900:]*=np.linspace(1,0,900); return x/np.abs(x).max()
def verb(x,sec,wet,dark):
    n=int(sec*SR); ir=rng.standard_normal((n,2))*np.exp(-6*np.arange(n)/n)[:,None]; ir=np.stack([flt(ir[:,c],dark,"low") for c in(0,1)],1); ir/=np.sqrt((ir**2).sum(0)); y=np.zeros((len(x)+n,2)); y[:len(x)]+=x[:,None]
    return y+wet*np.pad(np.stack([fftconvolve(x,ir[:,c]) for c in(0,1)],1),((0,1),(0,0)))[:len(y)]
def monster(txt,speed,semi=-5):
    x=say(txt,"am_fenrir",speed,semi); low=np.interp(np.arange(len(x))*.5,np.arange(len(x)),x); env=np.convolve(np.abs(x),np.ones(1200)/1200,"same")
    sub=flt(np.sin(2*np.pi*np.cumsum(np.full(len(x),52.))/SR),30,"high")*env; g=np.tanh(1.9*x)*(1+.12*np.sin(2*np.pi*31*np.arange(len(x))/SR)); y=.85*g+1.0*sub+.5*flt(x,1800,'high')+.15*np.tanh(3*np.roll(x,int(.011*SR))); y=flt(y,45,"high"); y/=np.abs(y).max(); return verb(y,1.1,.30,2600)
def nox(txt,speed=.9): x=say(txt,"bm_lewis",speed); x=x+.6*flt(x,2500,"high"); return verb(np.tanh(1.2*x/np.abs(x).max()),.3,.04,5000)
def cloud(txt): x=say(txt,"af_sky",.88,5); return verb(flt(x,220,"high"),.5,.12,7000)
def narr(txt): x=say(txt,"am_michael",.92,-1); return verb(flt(x,80,"high"),.6,.10,4500)
# start, latest end, voice, words, peak level
LINES=[(.12,1.95,monster("Don't make a sound.",1.05),.80),(2.1,3.95,narr("When the Storm walks,"),.62),(4.1,5.9,narr("everyone goes silent."),.62),
(8.0,8.9,monster("What",.9),.92),(9.0,9.9,monster("was",.9),.92),(10.0,11.0,monster("that?!",.85),.95),(13.45,14.6,nox("Tea.",.9),.72),
(15.0,16.6,monster("Last",.75),.92),(17.0,18.7,monster("warning.",.8),.95),(23.7,24.3,nox("Thanks.",1.0),.72),(24.32,25.1,nox("It was cold.",1.15),.72),(32.75,34.6,cloud("Can I have some?"),.62)]
V=np.zeros((N+3*SR,2)); duck=np.ones(N)
for a,b,x,lv in LINES:
    d=np.abs(x).max(1); dry=np.where(d>.06*d.max())[0][-1]/SR; i=int(a*SR); V[i:i+len(x)]+=x*lv/np.abs(x).max(); print(f"{a:6.2f} -> {a+dry:5.2f}  (room until {b})","" if a+dry<=b+.25 else "TOO LONG"); u=np.arange(N)/SR; duck=np.minimum(duck,1-.62*np.clip(np.minimum((u-a+.05)/.05,(a+dry+.12-u)/.15),0,1))
V=V[:N]; V[int(21.5*SR):int(23.6*SR)]=0; V[int(6*SR):int(6.4*SR)]*=np.linspace(1,0,int(6.4*SR)-int(6*SR))[:,None]; V[int(6.4*SR):int(7.9*SR)]=0
y=mix*duck[:,None]*.92+V; y=np.where(np.abs(y)>.8,np.sign(y)*(.8+.17*np.tanh((np.abs(y)-.8)/.17)),y); sf.write(out,y,SR,subtype="PCM_16"); print("peak",np.abs(y).max())
if len(sys.argv)>4: sf.write(sys.argv[4],V*.9,SR,subtype="PCM_16")
