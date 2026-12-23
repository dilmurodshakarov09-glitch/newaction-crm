"""student-seed.js → student.html dagi NA-SEEDCHK bloki (standart darslar fayli kerakmi — kichik tekshiruv).
Blokni qo'lda o'zgartirmang. python3 tools/gen_student_seed_check.py [--check]"""
import hashlib,json,os,re,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src=open(R+'/student-seed.js',encoding='utf8').read()
body=src.split('_p=function(d){cur=d;ch=true};\n',1)[1].rsplit('\nreturn ch?',1)[0]
units,buf=[],[]
for l in body.split('\n'):
    if not buf and not l.startswith('(function(){try{'): raise SystemExit('Kutilmagan qator: '+l[:120])
    buf.append(l)
    if l.endswith('})();'): units.append('\n'.join(buf));buf=[]
assert not buf
HEAD=re.compile(r"\(function\(\)\{try\{const K='newActionContentV1',k='([^']*)',d=_g\(\);")
conds,items,lite,extra={},[],[],[]
def add(k,c): items.append([k,conds.setdefault(c,len(conds))])
for u in units:
    m=HEAD.match(u);a=u.find('){d.items[k]=Object.assign(')
    if m and a>0:
        pre=u[m.end():a]
        b=re.search(r"\{const o=d\.items\['([^']*)'\];if\(o&&o\.updatedAt==='([^']*)'\)\{delete.*?\}\}",pre)
        if b: add(b[1],"e&&e.updatedAt==='%s'"%b[2]); pre=pre.replace(b[0],'')
        c=pre[pre.rindex('if(')+3:] if pre.count('if(')==1 else None
        rest=re.sub(r"d\.items=d\.items\|\|\{\};|d\.seeded=d\.seeded\|\|\{\};|const [eo]=d\.items\[k\];",'',pre)
        assert c and rest=='if('+c,(m[1],rest[:300])
        assert u.endswith("_p(d)}}catch(e){}})();"),m[1]
        add(m[1],re.sub(r'\bo\b','e',c) if 'const o=' in pre else c)
    else:
        x=re.match(r"\(function\(\)\{try\{const K='newActionContentV1',d=_g0\(\);if\(d&&d\.items&&d\.items\['([^']*)'\]&&d\.items\['\1'\]\.updatedAt==='([^']*)'\)\{delete d\.items\['\1'\];_p\(d\)\}\}catch",u)
        if x: add(x[1],"e&&e.updatedAt==='%s'"%x[2])
        else: assert len(u)<13000 or 'd.mig' in u,u[:200]; lite.append(u)
ver=hashlib.sha256(src.encode()).hexdigest()[:10]
js='''/* Avtomatik yasalgan: tools/gen_student_seed_check.py (manba: student-seed.js) — qo‘lda o‘zgartirmang */
window.NASeed=(function(){var V='%s',CT='newActionContentV1',FK='naStuSeedOk',C=[%s],
M=%s;
function need(d){d.items=d.items||{};d.seeded=d.seeded||{};for(var i=0;i<M.length;i++){var k=M[i][0];try{if(C[M[i][1]](d,k,d.items[k]))return k}catch(x){}}return ''}
/* katta faylsiz bajariladigan kichik tuzatishlar */
function lite(cur){var ch=false,_g=function(){return cur},_p=function(){ch=true};
%s
return ch}
var fp=null;function file(){return window.NAStudentSeed?Promise.resolve():(fp||(fp=new Promise(function(ok,no){var s=document.createElement('script');s.src='/student-seed.js?v='+V;s.onload=ok;s.onerror=function(){s.remove();fp=null;no(new Error('student-seed.js'))};document.head.appendChild(s)})))}
function late(p,ms){return Promise.race([p,new Promise(function(r){setTimeout(r,ms)})])}
/* bankni tekshirib, kerak bo‘lsa to‘ldiradi; natija saqlangach (va server versiyasi ma’lum bo‘lsa) qayta tekshirilmaydi */
function apply(){var S=window.NAStore,t=S.content.get(),v=S.content.ver(),tag=v==null?null:V+'|'+v,done=function(p){if(tag)Promise.resolve(p).then(function(ok){if(ok!==false&&S.content.ver()===v)try{localStorage.setItem(FK,tag)}catch(e){}})};
 try{if(t!=null&&tag&&localStorage.getItem(FK)===tag)return Promise.resolve()}catch(e){}
 var d=null;if(t!=null)try{d=JSON.parse(t)}catch(e){}
 if(d&&!need(d)){done(lite(d)?S.content.set(JSON.stringify(d)):true);return Promise.resolve()}
 return file().then(function(){if(S.content.get()!==t)return apply();var r=window.NAStudentSeed(t);done(r!=null?S.content.set(r):true)},function(e){console.warn('[NEW ACTION]',e)})}
function sess(){try{return !!localStorage.getItem('newActionCloudAuthV1')&&!!(window.NACloud&&NACloud.available())}catch(e){return false}}
function prep(){var S=window.NAStore;if(!S)return Promise.resolve();
 if(S.content.get()!=null)return late(apply(),8000);
 if(sess()){/* darslar birinchi marta bulutdan kelyapti */var a=document.getElementById('auth');if(a)a.innerHTML='<div class="auth-card" style="text-align:center">⏳ Darslar yuklanmoqda…<br><small style="color:var(--mut)">Bu faqat birinchi kirishda biroz vaqt oladi.</small></div>';
  return late(Promise.resolve(window.NAStuSync&&NAStuSync.ready),45000).then(function(){return late(apply(),20000)})}
 if(window.NA_PROD)return Promise.resolve();/* kirish sahifasi: darslar kerak emas */
 return late(apply(),20000)}
return{prep:prep,apply:apply,need:need,lite:lite,V:V}})();'''%(ver,',\n'.join('function(d,k,e){return %s}'%c for c in conds),json.dumps(items,ensure_ascii=False,separators=(',',':')),'\n'.join(lite))
p=R+'/student.html';h=open(p,encoding='utf8').read();B,E='/*NA-SEEDCHK-BEGIN*/','/*NA-SEEDCHK-END*/'
i,j=h.index(B)+len(B),h.index(E);n=h[:i]+'\n'+js+'\n'+h[j:]
if '--check' in sys.argv: sys.exit(0 if n==h else 'student.html dagi NA-SEEDCHK eskirgan: python3 tools/gen_student_seed_check.py')
open(p,'w',encoding='utf8').write(n);print('darslar',len(items),'shartlar',len(conds),'kichik tuzatishlar',len(lite),'blok',len(js),'V',ver)
