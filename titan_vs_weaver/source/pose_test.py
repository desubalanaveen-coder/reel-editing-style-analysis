import sys,time,numpy as np
from PIL import Image
from engine import *;import poses as Q
C=sys.argv[1];R=Renderer(1280,720,C)
def ch(kind,p,**k):
    B,J=solve(kind,p);return dict(kind=kind,B=B,J=J,wind=V(.25,.02,-.1),heat=1.,seam=1.,dirt=0.,mcrack=0.)|k
im=[]
def go(S):
    t=time.time();x=R.frame([S]);print(round(time.time()-t,3));im.append(Image.fromarray(x))
S=State();S.eye=V(1,1.6,8);S.tgt=V(0,1.9,0);S.sunD=V(.8,.5,.5);S.chars=[ch('titan',Q.T['idle'])];go(S)
S=State();S.eye=V(.6,1.5,3.6);S.tgt=V(0,1.05,0);S.fov=36;S.sunD=V(.8,.5,.5);S.chars=[ch('weaver',Q.W['idle'])];go(S)
S=State();S.eye=V(1.2,3.1,4.2);S.tgt=V(0,2.8,.5);S.chars=[ch('titan',Q.T['roar'],heat=1.6)];S.lights=[(V(2,4,5),V(.3,2,1.8))];go(S)
S=State();S.eye=V(.35,1.75,1.3);S.tgt=V(0,1.72,0);S.chars=[ch('weaver',Q.W['idle'],mcrack=1.)];S.lights=[(V(1,2,2),V(1.6,.8,.3))];go(S)
for n in('punch','slam1','guard','kneel'):
    S=State();S.eye=V(6,2.2,5);S.tgt=V(0,1.6,0);S.sunD=V(-.5,.4,.6);S.chars=[ch('titan',Q.T[n])];go(S)
for n in('wide','palm','raise_','hit'):
    S=State();S.eye=V(1.6,1.4,2.7);S.tgt=V(0,1.1,0);S.sunD=V(-.5,.4,.6);S.chars=[ch('weaver',Q.W[n])];go(S)
o=Image.new('RGB',(640*3,360*4))
for i,x in enumerate(im):o.paste(x.resize((640,360)),(i%3*640,i//3*360))
o.save(C+'/t1.png')
