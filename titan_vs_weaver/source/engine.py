"""CPU-friendly OpenGL renderer: skinned fighters, terrain, basalt columns, debris, volumetric glow, film post."""
import moderngl, numpy as np, os
from scipy.spatial import cKDTree
from models import load, skeleton, BONES
V=lambda *a:np.array(a,float)
def nrm(v): v=np.asarray(v,float); return v/(np.linalg.norm(v)+1e-9)

COMMON='''#version 330
uniform vec3 camP,sunD,sunC,ambS,ambG,fogC;uniform float fogD,time,flash;uniform vec3 PL[4];uniform vec3 PC[4];uniform sampler2D noi,cel;
float fbm(vec2 u){float a=0.,w=.5;for(int i=0;i<4;i++){a+=w*texture(noi,u).r;u=u*2.07+.13;w*=.5;}return a/.94;}
vec3 fogit(vec3 c,vec3 wp,float far){vec3 rd=wp-camP;float d=length(rd);rd/=d;
 float hf=exp(-max(.5*(camP.y+wp.y),0.)*.045);float a=1.-exp(-min(d,far)*fogD*hf);
 float s=max(dot(rd,sunD),0.);vec3 f=fogC*(.75+.5*rd.y)+sunC*(.10*pow(s,5.)+.16*pow(s,40.))+flash*vec3(.05,.055,.07);
 c=mix(c,f,a);
 for(int i=0;i<4;i++){vec3 q=camP-PL[i];float b=dot(q,rd),cc=dot(q,q),h=sqrt(max(cc-b*b,.02));c+=PC[i]*(atan((d+b)/h)-atan(b/h))/h*fogD*.55;}
 return c;}
'''
LIT=COMMON+'''uniform sampler2DShadow shm;uniform mat4 LVP;
float shad(vec3 p,vec3 n){vec4 q=LVP*vec4(p+n*.04,1);vec3 s=q.xyz*.5+.5;if(s.x<0.||s.x>1.||s.y<0.||s.y>1.||s.z>1.)return 1.;float r=0.;
 for(int i=0;i<4;i++)r+=texture(shm,vec3(s.xy+(vec2(i&1,i>>1)-.5)/1100.,s.z-.0012));return r*.25;}
vec3 light(vec3 p,vec3 n,vec3 alb,float rough,float spec,float ao){vec3 v=normalize(camP-p);float sh=shad(p,n);
 vec3 h=normalize(v+sunD);float nl=max(dot(n,sunD),0.);float pw=mix(120.,8.,rough);
 vec3 c=alb*(sunC*nl*sh+mix(ambG,ambS,n.y*.5+.5)*ao+flash*vec3(.7,.8,1.)*(.4+.6*max(dot(n,normalize(vec3(-.4,.8,.3))),0.)));
 c+=sunC*spec*pow(max(dot(n,h),0.),pw)*sh*(pw+8.)/25.;
 float fr=pow(1.-max(dot(n,v),0.),3.);c+=fr*(sunC*.20*sh*max(dot(-v,sunD)+.4,0.)+ambS*.7)*ao*(.4+spec);
 for(int i=0;i<4;i++){vec3 L=PL[i]-p;float d2=dot(L,L);L/=sqrt(d2);float at=1./(1.+d2*.12);float k=max(dot(n,L)*.85+.15,0.);
  c+=PC[i]*at*(alb*k+spec*pow(max(dot(n,normalize(v+L)),0.),pw)*(pw+8.)/25.*k+fr*.25*k);}
 return c;}
vec3 hot(float t){return vec3(1.,.27,.035)*t+vec3(.7,.55,.12)*max(t-1.3,0.)*.6+vec3(.3,.5,.9)*max(t-2.6,0.)*.35;}
'''
QUAD='#version 330\nin vec2 p;out vec2 uv;void main(){uv=p*.5+.5;gl_Position=vec4(p,.99999,1);}'
SKY=COMMON+'''in vec2 uv;out vec4 o;uniform mat4 iVP;uniform float swirl,skyb;uniform vec3 skyC,skyH,moonD;uniform float moonI;
void main(){vec4 a=iVP*vec4(uv*2.-1.,1,1);vec3 rd=normalize(a.xyz/a.w-camP);float y=max(rd.y,0.);
 vec2 q=rd.xz/(y+.16);float r=length(q);float an=swirl*exp(-r*.5);q=mat2(cos(an),-sin(an),sin(an),cos(an))*q;
 float n=fbm(q*.035+time*.0018),m=fbm(q*.09+n*.35-time*.003);float cl=smoothstep(.28,.75,n*.55+m*.5);
 float s=max(dot(rd,sunD),0.);
 vec3 c=mix(skyC*.35,skyC*1.5,cl);c+=skyH*exp(-y*5.5)*(.6+.8*m);c+=sunC*(pow(s,10.)*.16+pow(s,90.)*.5)*(.25+1.3*(1.-cl)*m*2.);
 c+=flash*vec3(.5,.6,.9)*(cl*cl)*(.35+.9*pow(max(dot(rd,normalize(vec3(.4,.35,.8))),0.),3.));c*=skyb;
 if(moonI>0.){float md=dot(rd,moonD);float R=.99915;float e=acos(clamp(md,-1.,1.))/acos(R);
  vec3 mc=vec3(0);if(e<1.){vec3 z=normalize(cross(moonD,vec3(0,1,0)));vec2 mu=vec2(dot(rd,z),rd.y-moonD.y)*14.;float cr=texture(cel,mu*.55).r;mc=vec3(.10,.09,.09)*(1.2-e*e)+vec3(1.,.3,.05)*smoothstep(.55,1.,cr)*2.2;c=mc*moonI+c*(1.-moonI);}
  c+=moonI*vec3(1.,.38,.1)*.28*exp(-max(e-1.,0.)*1.1)*(1.-cl*.4)+moonI*vec3(.1,.7,.65)*.5*exp(-pow((abs(e-1.9))*9.,2.));}
 o=vec4(fogit(c,camP+rd*90.,90.)*step(0.,1.),1);}'''
SKIN_V='''#version 330
in vec3 p,n;in vec4 bi,bw;in vec3 mcc;uniform mat4 B[14];uniform mat4 VP;uniform vec3 wind;uniform float time,cloths;out vec3 wp,wn,rp,rn;out vec2 mc;
void main(){mat4 M=B[int(bi.x)]*bw.x+B[int(bi.y)]*bw.y+B[int(bi.z)]*bw.z+B[int(bi.w)]*bw.w;vec4 q=M*vec4(p,1);float c=mcc.z*mcc.z;
 q.xyz+=cloths*c*(wind*(.8+.35*sin(p.y*7.+time*7.+p.x*4.))+.05*length(wind)*vec3(sin(time*9.+p.y*12.+p.z*9.),sin(time*6.+p.x*9.)*.5,cos(time*8.+p.y*10.+p.x*9.)));
 wp=q.xyz;wn=mat3(M)*n;rp=p;rn=n;mc=mcc.xy;gl_Position=VP*q;}'''
SKIN_F=LIT+'''in vec3 wp,wn,rp,rn;in vec2 mc;out vec4 o;uniform float heat,seam,dirt,mcrack;
float tri(vec3 p,vec3 n,float s){vec3 w=abs(n);w/=w.x+w.y+w.z;return fbm(p.yz*s)*w.x+fbm(p.xz*s)*w.y+fbm(p.xy*s)*w.z;}
void main(){vec3 n=normalize(wn),rN=normalize(rn);float m=mc.x;vec3 em=vec3(0),alb;float rough=.7,sp=.12,ao=1.;
 if(m<.9||m>3.8){float t=tri(rp,rN,.33),t2=tri(rp+.05*rN,rN,1.1);vec3 g=vec3(dFdx(t2),dFdy(t2),0.);
  vec3 X=normalize(dFdx(wp)),Y=normalize(dFdy(wp));float px=length(dFdx(wp))+1e-5;n=normalize(n-clamp((X*dFdx(t+t2*.5)+Y*dFdy(t+t2*.5))/px*.10,-.7,.7));
  alb=mix(vec3(.035,.034,.038),vec3(.20,.175,.16),smoothstep(.25,.75,t*.6+t2*.45));alb=mix(alb,vec3(.10,.10,.115),step(.4,m)*step(m,.6)*.6);sp=.25;rough=.55;ao=1.-.75*mc.y;
  float fl=.55+.75*texture(noi,rp.xy*.12+vec2(time*.03,rp.z*.2-time*.05)).r;float body=1.-smoothstep(.9,1.7,length(rp-vec3(0,2.4,.2)));
  float k=smoothstep(.25,.95,mc.y)*(m<.9?1.:0.);em=hot(heat*fl*(.55+.9*body))*k*heat*1.8;em+=hot(heat*.7)*max(heat-1.4,0.)*.35*t*t;
  em+=vec3(1.,.25,.03)*mc.y*.1*heat;
  if(m>3.8){alb=vec3(.02);em=hot(1.2+heat*.7)*(m>4.3?.55*heat:(1.1+1.7*heat));}
 }else if(m<1.6){float w=fbm(rp.xy*vec2(3.,1.));alb=mix(vec3(.022,.026,.05),vec3(.055,.06,.10),w);rough=.8;sp=.08;alb=mix(alb,vec3(.17,.12,.08),dirt*w);}
 else if(m<2.7){alb=vec3(.62,.58,.50);rough=.35;sp=.3;if(m>2.4){float x=abs(rp.x+.004*sin(rp.y*90.));em=vec3(.12,1.,.86)*seam*(smoothstep(.0055,.001,x)*5.+smoothstep(.05,.0,x)*.22);
   if(mcrack>0.){float c=texture(cel,rp.xy*1.7+.31).r;float reg=smoothstep(mcrack*.24,mcrack*.24-.05,length(rp.xy-vec2(.05,1.80)));float ck=smoothstep(.62,.93,c)*reg;alb*=1.-.93*ck;em+=vec3(.12,1.,.86)*ck*.8*seam;}}
   alb=mix(alb,vec3(.2,.15,.11),dirt*.7*fbm(rp.xy*2.));}
 else{alb=vec3(.75,.50,.20);rough=.3;sp=.7;em=vec3(.1,.8,.7)*seam*.12;}
 if(!gl_FrontFacing)n=-n; vec3 c=light(wp,n,alb,rough,sp,ao)+em;o=vec4(fogit(c,wp,1e4),1);}'''
TER_V='''#version 330
in vec3 p;uniform mat4 VP;uniform vec4 crat;uniform sampler2D noi;out vec3 wp;
float H(vec2 u){float r=length(u);float h=(texture(noi,u*.011).r-.5)*.8*smoothstep(4.,30.,r)+(texture(noi,u*.0037+.3).r-.42)*26.*smoothstep(55.,150.,r);
 if(crat.z>0.){float d=length(u-crat.xy)/crat.z;h+=crat.w*(-exp(-d*d*2.2)+.42*exp(-pow((d-1.15)*3.2,2.)))*(1.+.5*(texture(noi,u*.05).r-.5));}return h;}
void main(){wp=vec3(p.x,H(p.xz),p.z);gl_Position=VP*vec4(wp,1);}'''
TER_F=LIT+'''in vec3 wp;out vec4 o;uniform vec4 crat,lava,fis;uniform float fisI,wet;
void main(){vec3 n=normalize(cross(dFdy(wp),dFdx(wp)));if(n.y<0.)n=-n;vec2 u=wp.xz;float dist=length(wp-camP);
 float a=fbm(u*.021),b=texture(noi,u*.19).r;float ce=texture(cel,u*.055).r;float ce2=texture(cel,u*.19+.2).r;float fade=exp(-dist*.02);
 float ck=smoothstep(.5,.95,ce+(b-.5)*.2)*fade;vec3 g=vec3(dFdx(b*.05-ck*.07-ce2*.03),0,dFdy(b*.05-ck*.07-ce2*.03));
 vec3 X=dFdx(wp),Y=dFdy(wp);n=normalize(n-clamp((X*g.x/(dot(X,X)+1e-6)+Y*g.z/(dot(Y,Y)+1e-6)),-.6,.6)*fade);
 vec3 alb=mix(vec3(.045,.047,.055),vec3(.17,.155,.15),smoothstep(.3,.75,a*.7+b*.35))*(1.-.75*ck)*(1.-.35*ce2*fade);
 float inC=0.;if(crat.z>0.){float d=length(u-crat.xy)/crat.z;inC=smoothstep(1.3,.4,d);alb*=1.-.55*inC;}
 float w=wet*smoothstep(.5,.35,a);vec3 c=light(wp,n,alb,mix(.75,.12,w),mix(.08,.4,w),1.);
 vec3 em=vec3(0);if(lava.w>0.){float d=length(u-lava.xy);float q=smoothstep(lava.z,lava.z*.35,d+b*2.5);em+=hot(1.1*lava.w*(.6+b))*q*(smoothstep(.45,.85,ce)*2.2+smoothstep(.4,.9,ce2)*.5)*lava.w;}
 if(fisI>0.){vec2 A=fis.xy,B=fis.zw,D=B-A;float t=clamp(dot(u-A,D)/dot(D,D),0.,1.);vec2 N=normalize(vec2(-D.y,D.x));float s=dot(u-A,N)+(texture(noi,vec2(t*.9,.2)).r-.5)*3.5+(b-.5)*.5;float wd=(.55-.35*t)*step(0.,dot(u-A,D))*step(dot(u-A,D),dot(D,D));
  em+=hot(1.9)*smoothstep(wd,wd*.3,abs(s))*2.6*fisI+hot(.8)*exp(-abs(s)*1.3)*step(.01,wd)*.25*fisI;}
 o=vec4(fogit(c+em,wp,1e4),1);}'''
INS_V='''#version 330
in vec3 p,n;in vec4 i0,i1,i2,i3;uniform mat4 VP;out vec3 wp,wn,rp;flat out vec2 sd;
void main(){mat3 M=mat3(i1.xyz,i2.xyz,i3.xyz);wp=i0.xyz+M*p;wn=M*n;vec3 l=vec3(dot(i1.xyz,i1.xyz),dot(i2.xyz,i2.xyz),dot(i3.xyz,i3.xyz));wn=i1.xyz*n.x/l.x+i2.xyz*n.y/l.y+i3.xyz*n.z/l.z;rp=p*sqrt(l);sd=vec2(i0.w,i1.w);gl_Position=VP*vec4(wp,1);}'''
INS_F=LIT+'''in vec3 wp,wn,rp;flat in vec2 sd;out vec4 o;void main(){vec3 n=normalize(wn);vec3 q=rp+sd.x*7.;vec3 w=abs(n);w/=w.x+w.y+w.z;
 float t=fbm(q.xy*.13+q.z*.07)*.6+fbm(q.zy*.31)*.4;float L=texture(cel,q.xy*.16+q.z*.11).r;vec3 X=normalize(dFdx(wp)),Y=normalize(dFdy(wp));n=normalize(n-clamp((X*dFdx(t)+Y*dFdy(t))/(length(dFdx(wp))+1e-5)*.25,-.6,.6));
 vec3 alb=mix(vec3(.04,.04,.047),vec3(.19,.17,.165),smoothstep(.3,.7,t));vec3 c=light(wp,n,alb,.6,.15,1.)+hot(sd.y)*sd.y*(smoothstep(.45,.9,L)*2.+.12*t);o=vec4(fogit(c,wp,1e4),1);}'''
BB_V='''#version 330
in vec2 q;in vec3 c,u,v;in vec4 col;in vec3 tsp;uniform mat4 VP;out vec2 uv;out vec4 cl;flat out vec3 ts;out vec3 wp;void main(){uv=q;wp=c+u*q.x+v*q.y;cl=col;ts=tsp;gl_Position=VP*vec4(wp,1);}'''
BB_F=COMMON+'''in vec2 uv;in vec4 cl;flat in vec3 ts;in vec3 wp;out vec4 o;
void main(){int T=int(ts.x+.5);float r=length(uv),s=ts.y,k=ts.z;vec3 c=cl.rgb;float a=0.;vec2 un=uv*.11+vec2(s*3.17,s*1.73);
 if(T==0){ // smoke
  float n=fbm(un+time*.006)*.65+fbm(un*2.3-time*.01)*.35;float d=smoothstep(1.,.15,r+(.5-n)*1.25);a=d*cl.a*smoothstep(-.1,.7,wp.y+.2)*smoothstep(.6,3.,length(wp-camP));
  float lt=.55+.65*(n-.35)*2.+uv.y*.22;c=c*max(lt,.15)*(length(sunC)*.10+.25+flash*.4);for(int i=0;i<4;i++){vec3 L=PL[i]-wp;c+=PC[i]*cl.rgb*.55/(1.+dot(L,L)*.10)*(.6+n);}
  c=fogit(c,wp,1e4);o=vec4(c*a,a);return;}
 if(T==1){float g=exp(-r*r*5.)*smoothstep(1.,.6,r);o=vec4(c*g*cl.a,0);return;}
 if(T==2){ // flame
  float n=fbm(uv*vec2(.10,.05)+vec2(s*3.1,s-time*.13));float e=smoothstep(1.,.1,length(uv*vec2(1.+.45*uv.y,.95))+(.5-n)*1.5);o=vec4(c*cl.a*e*(.35+1.5*e*n),0);return;}
 if(T==3){ // star orb
  if(r<.72){float z=sqrt(max(.5184-r*r,0.));vec3 p=vec3(uv,z);float n=fbm(p.xy*(.35-.12*z)+vec2(time*.04,s)),m=texture(cel,p.xy*(.8-.45*z)+n*.3+time*.03).r;
   float rim=pow(1.-z/.72,2.);vec3 q=c*(.35+1.2*m*m+1.5*rim+n*.6)+vec3(1)*k*(.25+m*.6)*dot(c,vec3(.33));o=vec4(q*cl.a,.8*cl.a);}
  else{float n=fbm(vec2(atan(uv.y,uv.x)*.4,r*.35-time*.09)+s);float g=exp(-(r-.72)*(9.+8.*n))*smoothstep(1.,.85,r);o=vec4(c*g*1.6*cl.a,0);}return;}
 if(T==4){float x=abs(uv.x);float g=smoothstep(1.,0.,x);o=vec4((c*pow(g,3.)+vec3(.8)*pow(g,16.))*cl.a,0);return;}
 if(T==5){ // ground ring / burst
  float n=fbm(vec2(atan(uv.y,uv.x)*.6+s,r*.3));float w=mix(.05,.22,k);float g=exp(-pow((r-.8+(n-.5)*.10)/w*1.6,2.))*(r<.8?1.:.8)*smoothstep(1.,.93,r);g+=.25*smoothstep(.8,.3,.8-r)*step(r,.8)*n;o=vec4(c*g*cl.a,0);return;}
 if(T==6){ // dome
  float n=texture(cel,uv*.9+s+time*.05).r;float e=smoothstep(.55,.97,r)*smoothstep(1.,.965,r);o=vec4(c*cl.a*(e*(.6+n*1.1)+.12*n*n*step(r,.97)),0);return;}
 if(T==7){ // orbit ring with engraved ticks
  float an=atan(uv.y,uv.x)/6.2832;float w=k;float g=smoothstep(w,.0,abs(r-.9));float b=smoothstep(.055,.05,abs(r-.9));float tk=step(.35,fract(an*48.))*step(.12,fract(an*6.+s));float th=smoothstep(.006,.001,abs(abs(r-.9)-.06));
  o=vec4(c*cl.a*(b*tk*1.0+th*1.6+g*.18),0);return;}
 if(T==8){ // beam: x across, y along
  float n=fbm(vec2(uv.x*.10,uv.y*.35-time*1.1)+s);float x=abs(uv.x)*(1.+.7*(n-.4));float g=exp(-x*x*9.);float co=exp(-x*x*70.);o=vec4((c*g*(.6+n)+vec3(1.)*co*1.6*dot(c,vec3(.4)))*cl.a*smoothstep(1.,.96,abs(uv.y)),0);return;}
 if(T==9){ // flash star
  float an=atan(uv.y,uv.x);float ry=pow(texture(noi,vec2(an*.75+s,s)).r,3.);float g=exp(-r*7.)*2.+exp(-r*2.7)*ry*1.1;o=vec4(c*g*smoothstep(1.,.5,r)*cl.a,0);return;}
 if(T==10){o=vec4(c*cl.a,cl.a)*smoothstep(1.,.9,abs(uv.x));return;}
 o=vec4(0);}'''
SPACE=COMMON+'''in vec2 uv;out vec4 o;uniform mat4 iVP;uniform vec3 plC,impD,impCol;uniform float plR,impA,impI,veins,ringA;
float N3(vec3 p,float s){vec3 w=p*p;return fbm(p.yz*s+.1)*w.x+fbm(p.zx*s+.4)*w.y+fbm(p.xy*s+.7)*w.z;}
void main(){vec4 a=iVP*vec4(uv*2.-1.,1,1);vec3 rd=normalize(a.xyz/a.w-camP);vec3 oc=camP-plC;float b=dot(oc,rd),c=dot(oc,oc)-plR*plR,h=b*b-c;
 vec2 su=vec2(atan(rd.z,rd.x),asin(rd.y))*3.;vec2 id=floor(su*60.),fu=fract(su*60.)-.5;vec4 rn=fract(sin(vec4(dot(id,vec2(12.9,78.2)),dot(id,vec2(39.3,11.1)),dot(id,vec2(73.1,52.2)),dot(id,vec2(26.6,35.7))))*43758.5);
 vec3 col=vec3(.75,.85,1.)*step(.90,rn.x)*exp(-dot(fu-(rn.yz-.5)*.7,fu-(rn.yz-.5)*.7)*260.)*(rn.w*2.5);col+=vec3(.05,.035,.075)*pow(fbm(su*.10),3.)*1.4;
 float cl=length(oc+rd*max(-b,0.));
 if(h>0.&&-b-sqrt(h)>0.){vec3 p=camP+rd*(-b-sqrt(h)),n=(p-plC)/plR;float q=N3(n,.55),q2=N3(n,2.2);float cd=N3(normalize(n+.03*q),1.1);cd=smoothstep(.5,.75,cd*.75+q2*.32);
  vec3 g=mix(vec3(.035,.05,.075),mix(vec3(.15,.12,.11),vec3(.28,.22,.18),q2),smoothstep(.43,.52,q));
  float d=max(dot(n,sunD),0.);vec3 k=g*mix(1.,.45,cd)+cd*vec3(.5);float ang=acos(clamp(dot(n,impD),-1.,1.));
  col=k*(sunC*d*.55+vec3(.02,.03,.05));
  if(impI>0.){float w=exp(-pow((ang-impA)*(28./(1.+impA*2.)),2.));col=mix(col,vec3(.42,.36,.34)*(.4+d)*(.5+q2),smoothstep(impA,impA*.4,ang)*.8*min(impI,1.));col+=(vec3(.8)*w*.7+impCol*w*.9)*impI*(.5+q2);
   col+=impCol*impI*(1.6*exp(-ang*ang*900.)+.35*exp(-ang*9.));vec3 t1=normalize(cross(impD,vec3(.3,1,.1))),t2=cross(impD,t1);float th=atan(dot(n,t1),dot(n,t2));float bz=texture(noi,vec2(ang*.9,floor((th+3.1416)/6.2832*9.)*.13)).r-.5;float f=abs(fract((th+bz*.6)/6.2832*9.)-.5)*ang*.7;
   col+=impCol*veins*exp(-f*110.)*smoothstep(veins*.75,veins*.3,ang)*2.4;}
  float fr=pow(1.-max(dot(n,-rd),0.),3.);col+=vec3(.25,.5,.8)*fr*(d+.08)*.9;}
 float at=exp(-max(cl-plR,0.)/plR*55.)*step(0.,-b);if(h<=0.)col+=vec3(.2,.45,.85)*at*(.12+.8*max(dot(normalize(oc+rd*-b),sunD),0.));
 float sn=max(dot(rd,sunD),0.);if(!(h>0.&&b<0.))col+=sunC*(pow(sn,900.)*4.+pow(sn,60.)*.12);
 for(int i=0;i<4;i++){vec3 q=camP-PL[i];float bb=dot(q,rd);if(-bb>0.){float hh=sqrt(max(dot(q,q)-bb*bb,.001));col+=PC[i]*.012/(hh*hh+.05);}}
 o=vec4(col,1);}'''
DOWN='''#version 330
in vec2 uv;out vec4 o;uniform sampler2D t;uniform float th;void main(){vec2 p=1./vec2(textureSize(t,0));vec3 c=texture(t,uv).rgb*4.;for(int i=0;i<4;i++)c+=texture(t,uv+p*(vec2(i&1,i>>1)*2.-1.)*1.2).rgb*2.;c/=12.;if(th>0.){c=min(c,vec3(12.));float l=max(c.r,max(c.g,c.b));c*=smoothstep(th*.6,th*1.6,l);}o=vec4(c,1);}'''
UP='''#version 330
in vec2 uv;out vec4 o;uniform sampler2D t,b;uniform float w;void main(){vec2 p=1./vec2(textureSize(t,0));vec3 c=vec3(0);for(int x=-1;x<2;x++)for(int y=-1;y<2;y++)c+=texture(t,uv+p*vec2(x,y)).rgb*(2.-abs(x))*(2.-abs(y));o=vec4(texture(b,uv).rgb+c/16.*w,1);}'''
POST='''#version 330
in vec2 uv;out vec4 o;uniform sampler2D t,b,ttl;uniform float time,fade,white,zb,ca,ti,bloom,expo,asp;uniform vec2 zc;uniform vec4 shk;uniform vec3 tint;
vec3 S(vec2 u){return texture(t,u).rgb+texture(b,u).rgb*bloom;}
void main(){vec2 u=uv;if(shk.w>0.){vec2 d=(u-shk.xy)*vec2(asp,1);float r=length(d);float k=exp(-pow((r-shk.z)*14.,2.))*shk.w;u-=d/max(r,.01)*k*vec2(1./asp,1);}
 vec3 c=vec3(0);if(zb>0.){float j=fract(sin(dot(gl_FragCoord.xy,vec2(12.9,78.2)))*4375.5);for(int i=0;i<9;i++)c+=S(mix(u,zc,zb*(float(i)+j)/9.));c/=9.;}
 else{vec2 d=(u-.5)*ca;c=vec3(S(u+d).r,S(u).g,S(u-d).b);}
 c*=expo;c=mix(c,vec3(1.,.97,.93)*2.5,white);
 c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);float l=dot(c,vec3(.3,.59,.11));c=mix(vec3(l),c,1.08);
 c=mix(c,c*mix(vec3(.82,.98,1.14),vec3(1.07,1.,.90),smoothstep(.05,.6,l)),.65);c=pow(clamp(c,0.,1.),vec3(1./2.05));
 vec2 v=(uv-.5)*vec2(1.05,1.);c*=1.-.62*pow(dot(v,v)*2.,1.4);
 float g=fract(sin(dot(gl_FragCoord.xy+fract(time*7.13)*917.,vec2(12.9898,78.233)))*43758.5453)-.5;c+=g*.035;
 vec4 T=texture(ttl,vec2(uv.x,1.-uv.y));c=mix(c,T.rgb/max(T.a,.001),T.a*ti);
 c*=fade;float bar=step(.0625,uv.y)*step(uv.y,.9375);o=vec4(c*bar,1);}'''

def tileable(n=512,seed=1):
    r=np.random.default_rng(seed);f=np.fft.fftfreq(n)*n;k=np.hypot(*np.meshgrid(f,f));k[0,0]=1
    s=np.fft.fft2(r.normal(size=(n,n)))*np.where(k<3,.0,1)*k**-1.5*np.exp(-(k/170)**2); x=np.fft.ifft2(s).real; x=(x-x.mean())/x.std(); 
    return np.clip(.5+x*.19,0,1).astype('f4')
def cells(n=1024,m=130,seed=2):
    r=np.random.default_rng(seed);p=r.random((m,2));P=np.concatenate([p+(i,j) for i in(-1,0,1) for j in(-1,0,1)])
    g=(np.stack(np.meshgrid(np.arange(n),np.arange(n)),-1).reshape(-1,2)+.5)/n; w=tileable(n,9).ravel()-.5
    g=g+np.stack([w,np.roll(w,5000)],1)*.05; d,_=cKDTree(P).query(g,2); e=(d[:,1]-d[:,0])*np.sqrt(m); return np.exp(-(e/.10)**1.0).reshape(n,n).astype('f4')
def persp(f,a,n,r):
    t=1/np.tan(np.radians(f)/2);return np.array([[t/a,0,0,0],[0,t,0,0],[0,0,(r+n)/(n-r),2*r*n/(n-r)],[0,0,-1,0]])
def look(e,t,roll=0,up=(0,1,0)):
    f=nrm(np.asarray(t)-e);s=nrm(np.cross(f,up));u=np.cross(s,f);c,n=np.cos(roll),np.sin(roll);s,u=s*c+u*n,u*c-s*n
    M=np.eye(4);M[0,:3]=s;M[1,:3]=u;M[2,:3]=-f;M[:3,3]=-M[:3,:3]@e;return M,s,u,f

def frame(a,b,pole):
    y=nrm(b-a);x=np.cross(y,pole);x=nrm(x) if np.linalg.norm(x)>1e-5 else nrm(np.cross(y,(.1,.3,1)));z=np.cross(x,y)
    M=np.eye(4);M[:3,0]=x;M[:3,1]=y;M[:3,2]=z;M[:3,3]=a;return M

class Renderer:
    def __init__(s,W,H,cache,ms=4):
        s.W,s.H=W,H;c=s.c=moderngl.create_standalone_context(backend='egl');s.z=load(cache)
        q=s.qb=c.buffer(np.array([-1,-1,3,-1,-1,3],'f4'))
        s.P={}
        for n,v,f in(('sky',QUAD,SKY),('skin',SKIN_V,SKIN_F),('ter',TER_V,TER_F),('ins',INS_V,INS_F),('bb',BB_V,BB_F),('space',QUAD,SPACE),('down',QUAD,DOWN),('up',QUAD,UP),('post',QUAD,POST),
          ('sskin',SKIN_V,'#version 330\nvoid main(){}'),('sins',INS_V,'#version 330\nvoid main(){}')): s.P[n]=c.program(vertex_shader=v,fragment_shader=f)
        s.fs={n:c.vertex_array(s.P[n],[(q,'2f','p')]) for n in('sky','space','down','up','post')}
        s.noi=c.texture((512,512),1,tileable().tobytes(),dtype='f4');s.cel=c.texture((1024,1024),1,cells().tobytes(),dtype='f4')
        for t in(s.noi,s.cel):t.build_mipmaps();t.filter=(moderngl.LINEAR_MIPMAP_LINEAR,moderngl.LINEAR)
        s.ch={}
        for k,a in(('titan','t'),('weaver','w')):
            vb=c.buffer(s.z[a+'v'].tobytes());ib=c.buffer(s.z[a+'f'].tobytes())
            def va(p):
                have=[x for x in('p','n','bi','bw','mcc') if x in s.P[p]]; fm={'p':'3f','n':'3f','bi':'4f','bw':'4f','mcc':'3f'}
                return c.vertex_array(s.P[p],[(vb,' '.join(fm[x] if x in have else fm[x].replace('f','x4') for x in fm),*have)],ib)
            s.ch[k]=(va('skin'),va('sskin'))
        # terrain
        r=np.concatenate([np.linspace(0,30,110),np.geomspace(30.5,420,90)]);A=np.linspace(0,2*np.pi,241)
        R,T=np.meshgrid(r,A,indexing='ij');v=np.stack([R*np.sin(T),0*R,R*np.cos(T)],-1).reshape(-1,3).astype('f4')
        i=np.arange(len(r)-1)[:,None]*241+np.arange(240);i=i.ravel();f=np.stack([i,i+1,i+241,i+1,i+242,i+241],1).astype('i4')
        s.ter=c.vertex_array(s.P['ter'],[(c.buffer(v.tobytes()),'3f','p')],c.buffer(f.tobytes()))
        # instance meshes
        from scipy.spatial import ConvexHull
        g=np.random.default_rng(4)
        def flat(vs,fs):
            t=vs[fs];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-9;o=np.sign((n*t.mean(1)-n*vs.mean(0)).sum(1));n*=o[:,None]
            return np.concatenate([t,np.repeat(n[:,None],3,1)],2).reshape(-1,6).astype('f4')
        p=g.normal(size=(26,3));p/=np.linalg.norm(p,axis=1)[:,None];p*=g.uniform(.75,1.05,(26,1));rock=flat(p,ConvexHull(p).simplices)
        a=np.arange(6)*np.pi/3;h=np.concatenate([np.c_[np.sin(a),0*a,np.cos(a)],np.c_[np.sin(a),0*a+.985,np.cos(a)],np.c_[.9*np.sin(a),0*a+1,.9*np.cos(a)]]);hexm=flat(h,ConvexHull(h).simplices)
        p=g.normal(size=(420,3));p/=np.linalg.norm(p,axis=1)[:,None];p*=1+.05*g.normal(size=(420,1));moon=flat(p,ConvexHull(p).simplices)
        s.ibuf=c.buffer(reserve=16*4*6000,dynamic=True);s.ins={}
        for k,m in(('rock',rock),('hex',hexm),('moon',moon)):
            b=c.buffer(m.tobytes());f='4f 4f 4f 4f/i'
            s.ins[k]=(c.vertex_array(s.P['ins'],[(b,'3f 3f','p','n'),(s.ibuf,f,'i0','i1','i2','i3')]),c.vertex_array(s.P['sins'],[(b,'3f 12x','p'),(s.ibuf,f,*[x if x in s.P['sins'] else x for x in('i0','i1','i2','i3')])]) if 'i0' in s.P['sins'] and 'i3' in s.P['sins'] else None)
        s.bbuf=c.buffer(reserve=64*20000,dynamic=True)
        s.bb=c.vertex_array(s.P['bb'],[(c.buffer(np.array([-1,-1,1,-1,-1,1,1,1],'f4')),'2f','q'),(s.bbuf,'3f 3f 3f 4f 3f/i','c','u','v','col','tsp')])
        s.ms=c.framebuffer([c.renderbuffer((W,H),4,samples=ms,dtype='f2')],c.depth_renderbuffer((W,H),samples=ms))
        s.acc=c.framebuffer([c.texture((W,H),4,dtype='f2')]);s.hdr=c.framebuffer([c.texture((W,H),4,dtype='f2')])
        s.sh=c.depth_texture((1536,1536));s.sh.compare_func='<=';s.shf=c.framebuffer(depth_attachment=s.sh)
        s.pyr=[];w,h=W,H
        for i in range(6):w,h=w//2,h//2;s.pyr.append([c.framebuffer([c.texture((w,h),4,dtype='f2')]) for _ in(0,1)])
        for f in[s.acc,s.hdr]+sum(s.pyr,[]):f.color_attachments[0].repeat_x=f.color_attachments[0].repeat_y=False
        s.out=c.framebuffer([c.texture((W,H),4)]);s.ttl=c.texture((W,H),4);s.ttl.write(bytes(W*H*4));s.tkey=None
        s.rest={k:skeleton(k) for k in('titan','weaver')};s.cols=s.columns()
    def columns(s):
        g=np.random.default_rng(12);o=[]
        for k in range(46):
            a=g.uniform(0,2*np.pi);r=g.uniform(36,130);c=V(np.sin(a)*r,0,np.cos(a)*r);sc=g.uniform(.8,1.6)*(1+r/110);n=g.integers(7,17);tilt=g.normal(0,.10,2)
            for j in range(n):
                q=c+V(*(g.normal(0,1.9*sc,2)),0)[[0,2,1]];d=np.hypot(*(q-c)[[0,2]]);h=max(9*sc-d*1.7,1.5)*g.uniform(.75,1.15)
                o.append(col(q,.95*sc*g.uniform(.8,1.1),h,tilt,g.random()))
        return np.array(o,'f4')
    def set(s,p,**k):
        P=s.P[p]
        for n,v in k.items():
            if n in P:
                P[n].write(np.asarray(v,'f4').T.tobytes() if getattr(v,'shape',0)==(4,4) else np.asarray(v,'f4').tobytes())
    def scene(s,S,target):
        c=s.c;W,H=s.W,s.H;eye=np.asarray(S.eye,float);Vw,r,u,f=look(eye,S.tgt,S.roll,S.up);VP=persp(S.fov,W/H,S.near,900)@Vw;S.VP,S.r,S.u,S.f=VP,r,u,f
        sd=nrm(S.sunD);PL=np.full((4,3),1e4);PC=np.zeros((4,3))
        ls=sorted(S.lights,key=lambda l:-np.sum(l[1])/(1+.02*np.sum((np.asarray(l[0])-S.tgt)**2)))[:4]
        for i,(p,k) in enumerate(ls):PL[i]=p;PC[i]=k
        foc=np.asarray(S.focus if S.focus is not None else S.tgt,float);R=S.shR;Lv,*_=look(foc+sd*60,foc);O=np.diag([1/R,1/R,-1/60.,1.]);O[2,3]=-1.;LVP=O@Lv
        com=dict(camP=eye,sunD=sd,sunC=S.sunC,ambS=S.ambS,ambG=S.ambG,fogC=S.fogC,fogD=S.fogD,time=S.time,flash=S.flash,PL=PL,PC=PC,VP=VP,LVP=LVP,iVP=np.linalg.inv(VP),swirl=S.swirl,skyb=S.skyb,skyC=S.skyC,skyH=S.skyH,moonD=nrm(S.moonD),moonI=S.moonI,
          crat=S.crat,lava=S.lava,fis=S.fis,fisI=S.fisI,wet=.9,plC=S.plC,plR=S.plR,impD=nrm(S.impD),impCol=S.impCol,impA=S.impA,impI=S.impI,veins=S.veins)
        for p in('sky','skin','ter','ins','bb','space'):
            s.set(p,**com)
            for i,n in enumerate(('noi','cel','shm')):
                if n in s.P[p]:s.P[p][n].value=i
        ins=[(k,np.asarray(a,'f4')) for k,a in S.inst if len(a)]
        if not S.space and S.world:ins.append(('hex',s.cols))
        # shadows
        c.enable(moderngl.DEPTH_TEST);c.disable(moderngl.BLEND|moderngl.CULL_FACE);c.depth_func='<';s.shf.use();s.shf.clear(depth=1.)
        s.set('sskin',VP=LVP,time=S.time);s.set('sins',VP=LVP)
        for ch in S.chars:
            s.set('sskin',wind=ch['wind'],cloths=1.);s.P['sskin']['B'].write(ch['B'].transpose(0,2,1).astype('f4').tobytes());s.ch[ch['kind']][1].render()
        for k,a in ins:
            if s.ins[k][1]:s.ibuf.write(a.tobytes());s.ins[k][1].render(instances=len(a))
        s.ms.use();s.ms.clear(0,0,0,1,depth=1.);s.noi.use(0);s.cel.use(1);s.sh.use(2)
        for ch in S.chars:
            s.set('skin',wind=ch['wind'],cloths=1.,heat=ch['heat'],seam=ch['seam'],dirt=ch['dirt'],mcrack=ch['mcrack']);s.P['skin']['B'].write(ch['B'].transpose(0,2,1).astype('f4').tobytes());s.ch[ch['kind']][0].render()
        for k,a in ins:s.ibuf.write(a.tobytes());s.ins[k][0].render(instances=len(a))
        if not S.space and S.world:s.ter.render()
        c.depth_func='<=';s.fs['space' if S.space else 'sky'].render();c.depth_func='<'
        if S.bb:
            a=np.concatenate(S.bb).astype('f4');d=(a[:,:3]-eye)@f;a=a[np.argsort(-d)];a=a[:20000]
            c.enable(moderngl.BLEND);c.blend_func=moderngl.ONE,moderngl.ONE_MINUS_SRC_ALPHA;s.ms.depth_mask=False;s.bbuf.write(a.tobytes());s.bb.render(moderngl.TRIANGLE_STRIP,instances=len(a));s.ms.depth_mask=True;c.disable(moderngl.BLEND)
        c.copy_framebuffer(target,s.ms)
    def frame(s,states):
        """states: list of sub-frame states (motion blur)."""
        c=s.c;n=len(states)
        if 'k' not in s.P:
            s.P['k']=c.program(vertex_shader=QUAD,fragment_shader='#version 330\nin vec2 uv;out vec4 o;uniform sampler2D t;uniform float k;void main(){o=vec4(min(texture(t,uv).rgb,vec3(40.))*k,0);}');s.fs['k']=c.vertex_array(s.P['k'],[(s.qb,'2f','p')])
        s.acc.clear()
        for S in states:
            s.scene(S,s.hdr);s.acc.use();c.disable(moderngl.DEPTH_TEST);c.enable(moderngl.BLEND);c.blend_func=moderngl.ONE,moderngl.ONE;s.hdr.color_attachments[0].use(0);s.P['k']['k'].value=1/n;s.fs['k'].render();c.disable(moderngl.BLEND)
        S=states[-1];src=s.acc;s.P['down']['t'].value=0
        for i,(a,b) in enumerate(s.pyr):a.use();src.color_attachments[0].use(0);s.P['down']['th'].value=.75 if i==0 else 0.;s.fs['down'].render();src=a
        s.P['up']['t'].value=0;s.P['up']['b'].value=1
        for i in range(4,-1,-1):
            s.pyr[i][1].use();src.color_attachments[0].use(0);s.pyr[i][0].color_attachments[0].use(1);s.P['up']['w'].value=.85;s.fs['up'].render();src=s.pyr[i][1]
        if S.title is not None and s.tkey is not S.title:s.ttl.write(S.title.tobytes());s.tkey=S.title
        s.out.use();s.acc.color_attachments[0].use(0);src.color_attachments[0].use(1);s.ttl.use(2)
        for n,i in(('t',0),('b',1),('ttl',2)):s.P['post'][n].value=i
        def scr(p):q=S.VP@np.append(np.asarray(p,float),1);return (q[:2]/q[3]*.5+.5) if q[3]>.01 else V(.5,.5)
        s.set('post',time=S.time,fade=S.fade,white=S.white,zb=S.zb,ca=S.ca,ti=S.ti if S.title is not None else 0,bloom=S.bloom,expo=S.expo,asp=s.W/s.H,zc=scr(S.zc) if S.zc is not None else (.5,.5),shk=(*(scr(S.shk[0]) if S.shk else (0,0)),*(S.shk[1:] if S.shk else (0,0))))
        s.fs['post'].render();return np.frombuffer(s.out.read(components=3),'u1').reshape(s.H,s.W,3)[::-1]

def col(p,r,h,tilt=(0,0),seed=0.,heat=0.):
    y=V(tilt[0],1,tilt[1])*h;x=V(1,-tilt[0],0);z=np.cross(x,y);z=nrm(z);a=seed*6;x,z=nrm(x)*np.cos(a)+z*np.sin(a),z*np.cos(a)-nrm(x)*np.sin(a)
    return [p[0],p[1]-1,p[2],seed,*(x*r),heat,*y,0,*(z*r),0]
def rocks(p,sz,ang,ax,seed,heat=0.):
    """vectorised rock instances"""
    n=len(p);ax=ax/(np.linalg.norm(ax,axis=1)[:,None]+1e-9);c,s=np.cos(ang)[:,None],np.sin(ang)[:,None];o=np.zeros((n,16));I=np.eye(3)
    sh=np.stack([.8+.5*np.modf(seed*(7.1+3*i))[0] for i in range(3)],1)
    for i in range(3):
        e=np.repeat(I[i][None],n,0);o[:,4*i+4:4*i+7]=(e*c+np.cross(ax,e)*s+ax*(ax@I[i])[:,None]*(1-c))*(sz*sh[:,i])[:,None]
    o[:,:3]=p;o[:,3]=seed;o[:,7]=heat;return o

class State:
    def __init__(s):
        s.eye=V(0,3,12);s.tgt=V(0,2,0);s.roll=0;s.fov=38;s.up=(0,1,0);s.near=.08;s.time=0;s.lights=[];s.chars=[];s.inst=[];s.bb=[];s.space=False;s.world=True
        s.sunD=V(.5,.16,-1);s.sunC=V(3.4,2.0,1.15);s.ambS=V(.20,.24,.34);s.ambG=V(.07,.06,.06);s.fogC=V(.085,.085,.11);s.fogD=.013;s.flash=0;s.swirl=0;s.skyb=1
        s.skyC=V(.055,.065,.095);s.skyH=V(.22,.13,.085);s.moonD=V(0,.6,-1);s.moonI=0;s.crat=(0,0,0,0);s.lava=(0,0,0,0);s.fis=(0,0,1,1);s.fisI=0;s.focus=None;s.shR=9
        s.plC=V(0,-60,0);s.plR=50;s.impD=V(0,1,0);s.impCol=V(.1,1,.85);s.impA=0;s.impI=0;s.veins=0
        s.fade=1;s.white=0;s.zb=0;s.zc=None;s.ca=.0022;s.title=None;s.ti=0;s.bloom=.5;s.expo=1.25;s.shk=None

# ---------- rig ----------
def rotY(a):c,s=np.cos(a),np.sin(a);return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rotX(a):c,s=np.cos(a),np.sin(a);return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def rotZ(a):c,s=np.cos(a),np.sin(a);return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def ik(a,t,l1,l2,pole):
    d=t-a;L=np.clip(np.linalg.norm(d),abs(l1-l2)+.02,(l1+l2)*.995);d=nrm(d);x=(l1*l1-l2*l2+L*L)/(2*L);h=np.sqrt(max(l1*l1-x*x,0));p=pole-d*(pole@d);return a+d*x+nrm(p)*h,a+d*L
SK={k:skeleton(k) for k in('titan','weaver')};SC={'titan':1.,'weaver':.62}
def solve(kind,P):
    """pose dict -> bone matrices + joint positions. Hand targets are chest-space, feet are root-space."""
    sk=SK[kind];mirr=V(-1,1,1);R0=rotY(P['yaw'])@rotX(P['pitch'])@rotZ(P['roll']);root=np.asarray(P['pos'],float);pel0=sk['pelvis'][0]
    W=lambda p:root+R0@p
    pel=V(P['hx'],pel0[1]+P['hy'],P['hz']);Rp=rotY(P['tw']*.4)@rotX(P['lean']*.35);Rc=rotY(P['tw'])@rotX(P['lean'])@rotZ(P['side']);Rh=Rc@rotY(P['hdy'])@rotX(P['hdx'])@rotZ(P['hdz'])
    out={};J={}
    def rigid(b,R,o):M=np.eye(4);M[:3,:3]=R;M[:3,3]=o-R@sk[b][0];out[b]=M;return lambda p:o+R@(p-sk[b][0])
    fp=rigid('pelvis',Rp,pel);wai=fp(sk['pelvis'][1]);fc=rigid('chest',Rc,wai);nek=fc(sk['chest'][1]);fh=rigid('head',Rh,nek)
    Rj=Rh@rotX(P['jaw']);rigid('jaw',Rj,fh(sk['jaw'][0]))
    J['chest']=fc((sk['chest'][0]+sk['chest'][1])/2);J['head']=fh(sk['head'][1]*.5+sk['head'][0]*.5+V(0,0,.1));J['pelvis']=pel;J['neck']=nek
    for s,sg in(('L',1),('R',-1)):
        m=V(sg,1,1);rs,re=sk['ua'+s];_,rh=sk['fa'+s];l1,l2=np.linalg.norm(re-rs),np.linalg.norm(rh-re);sh=fc(rs);t=wai+Rc@(np.asarray(P['h'+s])*V(sg,1,1)+V(0,0,0)-0*wai)
        pol=Rc@nrm(np.asarray(P['e'+s])*m);el,ha=ik(sh,t,l1,l2,pol);rp=nrm(np.cross(rs-re,rh-re)) # rest bend normal
        poleR=V(0,0,-1.)
        out['ua'+s]=frame(sh,el,pol)@np.linalg.inv(frame(rs,re,poleR));out['fa'+s]=frame(el,ha,pol)@np.linalg.inv(frame(re,rh,poleR));J['h'+s]=ha+nrm(ha-el)*(.25 if kind=='titan' else .08);J['e'+s]=el;J['s'+s]=sh
        rt,rk=sk['th'+s];_,ra=sk['sh'+s];l1,l2=np.linalg.norm(rk-rt),np.linalg.norm(ra-rk);hp=fp(rt);ft=ra*V(1,1,1)+np.asarray(P['f'+s])*m
        pk=nrm(V(sg*.25,.1,1));kn,an=ik(hp,ft,l1,l2,pk);pr=V(0,0,1.)
        out['th'+s]=frame(hp,kn,pk)@np.linalg.inv(frame(rt,rk,pr));out['sh'+s]=frame(kn,an,pk)@np.linalg.inv(frame(rk,ra,pr));Rf=rotX(P['fp'+s]);M=np.eye(4);M[:3,:3]=Rf;M[:3,3]=an-Rf@ra;out['ft'+s]=M;J['f'+s]=an;J['k'+s]=kn
    G=np.eye(4);G[:3,:3]=R0*P['scale'];G[:3,3]=root
    B=np.stack([G@out[b] for b in BONES]);return B,{k:root+R0@v*P['scale'] for k,v in J.items()}
