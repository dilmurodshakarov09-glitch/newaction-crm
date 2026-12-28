const {SPLIT,EDGE}=require('./norm.js'),a=require('./all.json'),M=new Map();
for(const x of a){for(const seg of x.t.split(SPLIT)){if(!seg||SPLIT.test(seg)&&!/[A-Za-z]/.test(seg))continue;let s=seg;const m=EDGE.exec(s);let c=(m?m[2]:s).trim();
 if(!/[a-zA-Z]{2}/.test(c.replace(/\{\}/g,'')))continue;const e=M.get(c)||{n:0,f:new Set()};e.n+=x.n;x.f.forEach(f=>e.f.add(f));M.set(c,e)}}
let o=[...M].map(([t,e])=>({t,n:e.n,f:[...e.f]}));
const isUI=x=>!x.f.every(f=>/^(slovar|sozluk|wordlist)/.test(f));
o=o.filter(isUI);
const junk=t=>/^[a-z-]+\[|^#|querySelector|^\.?[a-z]+(-[a-z0-9]+)+$|^https?:|^[a-z0-9_.-]+\.(js|html|css)|^M\d|px|var\(--|\|\d+\||^(rgba?|url|calc)\(/.test(t);
o=o.filter(x=>!junk(x.t));
require('fs').writeFileSync('cores.json',JSON.stringify(o));
const st=o.filter(x=>x.f.length===1&&x.f[0]==='student.html');
console.log(o.length,o.reduce((a,x)=>a+x.t.length,0),'student only',st.length,st.reduce((a,x)=>a+x.t.length,0));
