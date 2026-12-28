const o=require('./cores.json');const en=/\b(is|are|the|he|she|you|do|does|what|where|who|at|of|my|your|his|her|they|we|it|don't|and|was|not|please|for|with|has|have|to be|I)\b|n't|'s\b|’s\b/i;
const sk=x=>/[А-Яа-я]/.test(x.t)||(en.test(x.t)&&!/[‘]|lar\b|ning\b|gan\b|adi\b|ing\b\.?$|bilan|uchun|yo/.test(x.t));
let r=o.filter(x=>!sk(x)&&x.t.length<700&&!/[{};]\s*[a-z-]+:[^ ]|=>|\.fin-|\[data/.test(x.t));
const pr=f=>f.length*100;r.sort((a,b)=>{const g=x=>/student/.test(x.f.join())&&x.f.length===1?1:x.f.some(f=>/teacher|supporter|student/.test(f))?0:x.f.some(f=>/manager|admin/.test(f))?2:3;return g(a)-g(b)});
r.forEach((x,i)=>x.i=i);require('fs').writeFileSync('todo.json',JSON.stringify(r));console.log(r.length,r.reduce((a,x)=>a+x.t.length,0));
