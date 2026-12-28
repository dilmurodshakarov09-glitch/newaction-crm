const fs=require('fs'),A=require('acorn'),W=require('acorn-walk'),D='/home/claude/newaction-crm/';
const files=process.argv.slice(2),M=new Map();let bad=0;
const add=(t,f)=>{t=t.replace(/&nbsp;/g,'\u00a0').replace(/&amp;/g,'&').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&quot;/g,'"').replace(/&#39;/g,"'").replace(/\s+/g,' ').trim();
 if(!/[A-Za-zЀ-ӿ]{2}/.test(t.replace(/\u0001/g,'')))return;const e=M.get(t)||{n:0,f:new Set()};e.n++;e.f.add(f);M.set(t,e)};
// html bo'lagi: teglar orasidagi matn va atributlar
function html(s,f){s=s.replace(/<(style|svg)[\s\S]*?<\/\1>/gi,'\n').replace(/<!--[\s\S]*?-->/g,'');let m;const at=/\b(placeholder|title|aria-label|alt|data-label)="([^"]*)"/g;while(m=at.exec(s))add(m[2],f);s.replace(/<[^<>]*>/g,'\u0002').split('\u0002').forEach(x=>add(x,f))}
const looks=t=>/<[a-z!\/]/i.test(t);
const uz=t=>/[a-z]/i.test(t)&&(/\s/.test(t.trim())||/^[A-ZЀ-Я‘O]/.test(t.trim()))&&!/^[\w-]+(\s[\w-]+)*\s*$/.test(t)|| /^[A-Z][a-z‘’]+( [a-z‘’]+)*[.!?…:]?$/.test(t.trim())||/[‘’]/.test(t);
function js(src,f){let ast;try{ast=A.parse(src,{ecmaVersion:'latest',sourceType:'script',allowReturnOutsideFunction:true,allowAwaitOutsideFunction:true})}catch(e){bad++;console.error(f,e.message);return}
 const flat=n=>{if(n.type==='Literal'&&typeof n.value==='string')return n.value;if(n.type==='TemplateLiteral')return n.quasis.map((q,i)=>q.value.cooked+(i<n.expressions.length?'\u0001':'')).join('');if(n.type==='BinaryExpression'&&n.operator==='+')return flat(n.left)+flat(n.right);return'\u0001'};
 const seen=new Set();const take=n=>{const t=flat(n);if(!/[A-Za-z]/.test(t))return;if(looks(t))html(t,f);else if(uz(t.replace(/\u0001/g,'1')))add(t,f)};
 (function w(n,skip){if(!n||typeof n.type!=='string')return;let s=false;if(!skip&&(n.type==='Literal'&&typeof n.value==='string'||n.type==='TemplateLiteral'||n.type==='BinaryExpression'&&n.operator==='+')){take(n);s=n.type==='BinaryExpression'}
  for(const k in n){if(k==='type'||k==='start'||k==='end')continue;const v=n[k];if(Array.isArray(v))v.forEach(x=>x&&w(x,false));else if(v&&typeof v.type==='string'){const ch=s&&(k==='left'||k==='right')&&(v.type==='Literal'||v.type==='TemplateLiteral'||v.type==='BinaryExpression'&&v.operator==='+');w2(v,ch)}}
  function w2(v,ch){if(ch&&v.type!=='BinaryExpression'){for(const k in v){const z=v[k];if(Array.isArray(z))z.forEach(x=>x&&typeof x.type==='string'&&x.type!=='TemplateElement'&&w(x,false))}}else if(ch){// ichki + zanjiri
     (function d(b){for(const kk of ['left','right']){const c=b[kk];if(c.type==='BinaryExpression'&&c.operator==='+')d(c);else if(c.type==='Literal');else if(c.type==='TemplateLiteral')c.expressions.forEach(x=>w(x,false));else w(c,false)}})(v)}else w(v,false)}
 })(ast,false)}
for(const f of files){let s=fs.readFileSync(D+f,'utf8');if(f.endsWith('.js')){js(s,f);continue}
 s=s.replace(/<script\b([^>]*)>([\s\S]*?)<\/script>/g,(m,a,b)=>{if(!/\bsrc=/.test(a)&&!/json/.test(a))js(b,f);return''});html(s.replace(/<style[\s\S]*?<\/style>/g,''),f)}
const out=[...M].map(([t,e])=>({t:t.replace(/\u0001/g,'{}'),n:e.n,f:[...e.f]}));fs.writeFileSync('all.json',JSON.stringify(out,null,0));
console.log('unique',out.length,'chars',out.reduce((a,x)=>a+x.t.length,0),'bad',bad);
