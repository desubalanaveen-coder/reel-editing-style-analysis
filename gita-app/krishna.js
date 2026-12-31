// Brings the picture of Krishna to life: every frame the phone gently bends the picture
// (lips, eyelids, cheeks, brows, head, hands). Positions are pixels in each picture.
const VERT = "attribute vec2 a;varying vec2 q;void main(){q=vec2(a.x,-a.y)*.5+.5;gl_Position=vec4(a,0.,1.);}";

// Where things are in each picture. `turn` levels a tilted face about `at`; face positions are for the levelled face.
const PICTURES = {
  cosmic: { src: "art/krishna.jpg", size: [1119, 1348], turn: 0, at: [590, 400], face: [85, 110], light: [590, 330], glow: 1,
    head: [565, 330, 250, 250], neck: [590, 545], brows: [[588, 351, 20, 10], [625, 350, 12, 10]],
    cheeks: [[552, 418, 26, 20], [655, 418, 11, 18]], corners: [[591, 442, 13, 10], [645, 443, 9, 10]],
    eyes: [[565, 27, 382, 11, 7], [643, 17, 380, 7, 8]], lips: [617.5, 26, 442, -6], gape: 13, chin: [620, 42, 58],
    wide: [560, 430], close: [600, 400], span: 560,
    body: `p.y+=1.6*sin(t*1.3)*g(p,vec2(650.,720.),vec2(300.,260.));
      p-=vec2(.35,-1.)*hand*g(p,vec2(120.,730.),vec2(190.,150.));p-=vec2(-.2,-.7)*hand*g(p,vec2(1070.,1040.),vec2(110.,110.));
      p.x-=2.2*sin(t*.9+p.y*.012)*g(p,vec2(400.,880.),vec2(90.,200.));
      p.x-=1.8*sin(t*1.1)*(g(p,vec2(400.,190.),vec2(80.,80.))+g(p,vec2(705.,215.),vec2(60.,70.)));` },
  smile: { src: "art/smile.jpg", size: [835, 1395], turn: 0.3229, at: [400, 425], face: [85, 105], light: [385, 370], glow: 0.35,
    head: [380, 370, 210, 215], neck: [440, 540], brows: [[380, 369, 16, 9], [415, 369, 16, 9]],
    cheeks: [[342, 425, 20, 18], [445, 425, 18, 18]], corners: [[366, 456, 11, 9], [433, 454, 11, 9]],
    eyes: [[357, 21, 396, 9, 10], [436.5, 20.5, 395, 9, 10]], lips: [398, 27, 456.5, 4.5], gape: 11, chin: [400, 46, 48],
    wide: [418, 520], close: [400, 440], span: 640,
    body: `float reach=g(p,vec2(395.,850.),vec2(230.,200.));p-=(p-vec2(480.,640.))*.0045*hand*reach;p.y+=.5*hand*reach;
      p.y+=1.3*sin(t*1.3)*g(p,vec2(560.,720.),vec2(160.,220.));
      p.x-=5.*sin(t*.8+p.y*.011)*g(p,vec2(170.,1080.),vec2(110.,190.));p.x-=2.*sin(t*1.1)*g(p,vec2(225.,285.),vec2(70.,70.));
      p.x-=1.8*sin(t*.9+p.y*.02)*g(p,vec2(530.,500.),vec2(60.,90.));
      p.x-=7.*sin(t*.16)*(1.-smoothstep(0.,130.,p.x))*smoothstep(0.,60.,p.x);p.x-=7.*sin(t*.13)*smoothstep(710.,800.,p.x)*(1.-smoothstep(800.,835.,p.x));` },
};
const n = x => { const s = String(x); return /[.e]/.test(s) ? s : s + "."; };
const v2 = (a, i = 0) => `vec2(${n(a[i])},${n(a[i + 1])})`;
const G = a => `g(p,${v2(a)},${v2(a, 2)})`;
const shader = c => `precision highp float;
varying vec2 q;uniform sampler2D pic;uniform vec4 view;uniform float t,mouth,smile,brow,blink,tilt,nod,hand,power,show;
float g(vec2 p,vec2 c,vec2 r){vec2 d=(p-c)/r;return exp(-dot(d,d));}
void lid(inout vec2 p,float cx,float w,float yc,float up,float low){
  float u=(p.x-cx)/w;if(abs(u)>=1.)return;
  float k=1.-u*u,top=yc-up*k,edge=mix(top,yc+low*k,blink)+2.,from=top-7.;
  if(p.y>from&&p.y<edge)p.y=from+(p.y-from)*9./(edge-from);
}
void main(){
  vec2 p=view.xy+(q-.5)*view.zw;
  ${c.body}
  // the head turns about the neck
  float hm=1.-smoothstep(.65,1.35,length((p-${v2(c.head)})/${v2(c.head, 2)}));
  vec2 o=${v2(c.neck)};float a=-tilt*hm,x=cos(a),y=sin(a);p=o+mat2(x,y,-y,x)*(p-o);p.y-=nod*hm;
  float r=length(p-${v2(c.light)});
  // level the face, then cheeks rise, mouth corners lift, brows move
  mat2 T=mat2(${n(Math.cos(c.turn))},${n(Math.sin(c.turn))},${n(-Math.sin(c.turn))},${n(Math.cos(c.turn))});vec2 at=${v2(c.at)};p=at+T*(p-at);
  float face=1.-smoothstep(.8,1.25,length((p-at)/${v2(c.face)}));
  p.y+=smile*(5.5*${G(c.cheeks[0])}+4.5*${G(c.cheeks[1])});
  p-=smile*(vec2(-3.,-4.4)*${G(c.corners[0])}+vec2(2.2,-4.)*${G(c.corners[1])});
  p.y+=brow*(4.*${G(c.brows[0])}+3.5*${G(c.brows[1])});
  ${c.eyes.map(e => `lid(p,${e.map(n)});`).join("")}
  // lips part, and the jaw drops with them
  float u=(p.x-${n(c.lips[0])})/${n(c.lips[1])},k=max(0.,1.-u*u),line=${n(c.lips[2])}+${n(c.lips[3])}*k,w=mouth*${n(c.gape)};
  float up=line-.22*w*k,lo=line+.78*w*k,in_=0.,side=exp(-pow((p.x-${n(c.chin[0])})/${n(c.chin[1])},2.));vec3 inside=vec3(0.);
  if(p.y>up&&p.y<lo&&k>0.){
    float v=(p.y-up)/max(lo-up,.01);
    inside=mix(vec3(.17,.04,.07),vec3(.42,.14,.19),smoothstep(.62,1.,v));
    inside=mix(inside,vec3(.52,.50,.56)*(.75+.25*k),(1.-smoothstep(.22,.34,v))*smoothstep(.02,.1,v)*smoothstep(3.,7.,lo-up)*smoothstep(.1,.45,k));
    in_=smoothstep(0.,1.1,min(p.y-up,lo-p.y));p.y=line;
  }else if(p.y<=up)p.y+=.22*w*k*exp(-pow((p.y-up)/9.,2.));
  else p.y-=.78*w*mix(side,k,exp(-pow((p.y-lo)/8.,2.)))*(1.-smoothstep(0.,${n(c.chin[2])},p.y-lo));
  p=at+(p-at)*T;
  vec3 col=texture2D(pic,clamp(p/${v2(c.size)},.001,.999)).rgb;col=mix(col,inside,in_);
  // light: the halo breathes, stars twinkle, a ring of light spreads as he speaks
  float lum=dot(col,vec3(.3,.59,.11)),glow=${n(c.glow)};
  col*=1.+glow*(1.-face)*(.10*sin(t*.8)+.22*power)*(1.-smoothstep(120.,430.,r));
  col+=glow*col*smoothstep(.55,.95,lum)*smoothstep(330.,480.,r)*.4*sin(t*2.1+p.x*.045)*sin(t*1.3-p.y*.05);
  col+=vec3(1.,.78,.4)*.16*glow*exp(-pow((r-mod(t*70.,620.))/26.,2.))*power*(1.-face)*smoothstep(150.,300.,r);
  gl_FragColor=vec4(col,show);
}`;

const MOODS = { // smile, brow (up is tender, down is firm)
  rest: [0.35, 0.1], gentle: [0.75, 0.25], joy: [1.15, 0.45], tender: [0.2, 1.0], firm: [0.15, -0.7], listening: [0.45, 0.35],
};
export const MOOD_NAMES = ["gentle", "joy", "tender", "firm"];

const load = async src => { const i = new Image(); i.src = src; await i.decode(); return i; };

export async function create(canvas) {
  const gl = canvas.getContext("webgl", { alpha: false, antialias: false, powerPreference: "low-power" });
  if (!gl) throw new Error("no webgl");
  const images = { cosmic: await load(PICTURES.cosmic.src) }, scenes = {};
  function setup(name) {
    const c = PICTURES[name], prog = gl.createProgram(), at = {};
    for (const [type, src] of [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, shader(c)]]) {
      const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(prog, s);
    }
    gl.bindAttribLocation(prog, 0, "a"); gl.linkProgram(prog);
    const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, images[name]);
    for (const [k, v] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]])
      gl.texParameteri(gl.TEXTURE_2D, k, v);
    for (const u of ["view", "t", "mouth", "smile", "brow", "blink", "tilt", "nod", "hand", "power", "show"]) at[u] = gl.getUniformLocation(prog, u);
    scenes[name] = { c, prog, tex, at };
  }
  function begin() {
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    for (const name of Object.keys(images)) setup(name);
  }
  begin();
  // The second picture arrives a moment later; until then the first does all the talking.
  load(PICTURES.smile.src).then(i => { images.smile = i; if (!gl.isContextLost()) setup("smile"); }).catch(() => {});

  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let level = null, mood = "rest", raf = 0, last = 0, t = 0, blinkAt = 2, zoom = 0, scene = "cosmic", from = "cosmic", fade = 1;
  const now = { mouth: 0, smile: 0.35, brow: 0.1, tilt: 0, nod: 0, hand: 0, power: 0, rest: 0 };
  const ease = (k, to, speed, dt) => (now[k] += (to - now[k]) * (1 - Math.exp(-dt * speed)));

  function draw(name, w, h, blink, show) {
    const { c, prog, tex, at } = scenes[name], [W, H] = c.size, ar = w / h, fit = (x, v, max) => Math.max(v / 2, Math.min(max - v / 2, x));
    // Frame the picture: wide at rest, closer while he speaks. Never past its edges.
    const wide = Math.min(W, H * ar), near = Math.min(wide, Math.max(c.span * 0.76, c.span * ar));
    const vw = wide + (near - wide) * zoom, vh = vw / ar;
    gl.useProgram(prog); gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.uniform4f(at.view, fit(c.wide[0] + (c.close[0] - c.wide[0]) * zoom, vw, W), fit(c.wide[1] + (c.close[1] - c.wide[1]) * zoom, vh, H), vw, vh);
    for (const k of ["mouth", "smile", "brow", "tilt", "nod", "hand", "power"]) gl.uniform1f(at[k], now[k]);
    // This face already smiles, so it needs less lift.
    if (name === "smile") gl.uniform1f(at.smile, now.smile * 0.7 - 0.2);
    gl.uniform1f(at.blink, blink); gl.uniform1f(at.t, still ? 0 : t); gl.uniform1f(at.show, show);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  function frame(ms) {
    raf = requestAnimationFrame(frame);
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h || document.hidden) { last = ms; return; }
    const dt = Math.min(0.1, (ms - last) / 1000); last = ms; t += dt;
    const dpr = Math.min(devicePixelRatio || 1, 2), W = Math.round(w * dpr), H = Math.round(h * dpr);
    if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; gl.viewport(0, 0, W, H); }

    const talk = !!level, open = talk ? Math.max(0, Math.min(1, level(t))) : 0, [sm, br] = MOODS[mood];
    ease("mouth", open, open > now.mouth ? 26 : 18, dt);
    // The smile arrives slowly and swells and softens, never a fixed grin.
    ease("smile", sm * (0.88 + 0.12 * Math.sin(t * 0.7)) * (talk ? 0.85 : 1), 1.6, dt);
    ease("brow", br + (talk ? 0.25 * Math.sin(t * 1.7) * open : 0), 2.2, dt);
    ease("rest", mood === "listening" ? 0.8 : mood === "tender" ? 0.22 : 0, 2.5, dt);
    ease("power", talk ? 1 : 0, 1.5, dt);
    const m = still ? 0 : 1;
    ease("tilt", m * (0.012 * Math.sin(t * 0.55) + (talk ? 0.016 * Math.sin(t * 1.25) : 0) + (mood === "tender" ? 0.022 : 0)), 3, dt);
    ease("nod", m * (1.5 * Math.sin(t * 0.8) + (talk ? 3.2 * Math.sin(t * 1.9) : 0) + (mood === "listening" ? 5 : 0)), 3, dt);
    ease("hand", m * (4 * Math.sin(t * 0.7) + (talk ? 11 * Math.sin(t * 1.15) : 0)), 2.5, dt);
    if (t > blinkAt + 0.32) blinkAt = t + 2.4 + Math.random() * 3.2;
    const b = Math.max(now.rest, t < blinkAt ? 0 : Math.sin(Math.PI * (t - blinkAt) / 0.32));
    zoom += ((talk || mood === "listening" ? 1 : 0) - zoom) * (1 - Math.exp(-dt * 0.9));

    const want = mood === "rest" ? scene : (mood === "gentle" || mood === "joy") && scenes.smile ? "smile" : "cosmic";
    if (want !== scene && fade === 1) { from = scene; scene = want; fade = 0; }
    fade = Math.min(1, fade + dt / 1.4);
    if (fade < 1) draw(from, w, h, b, 1);
    draw(scene, w, h, b, fade * fade * (3 - 2 * fade));
    canvas.dataset.scene = scene;
  }
  canvas.addEventListener("webglcontextlost", e => { e.preventDefault(); cancelAnimationFrame(raf); });
  canvas.addEventListener("webglcontextrestored", () => { begin(); gl.viewport(0, 0, canvas.width, canvas.height); raf = requestAnimationFrame(frame); });
  raf = requestAnimationFrame(frame);
  return {
    /** fn(time) -> 0..1 mouth opening, or null when silent */
    speaking(fn) { level = fn; canvas.dataset.speaking = !!fn; },
    mood(m) { mood = MOODS[m] ? m : "gentle"; canvas.dataset.mood = mood; },
  };
}
