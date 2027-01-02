import "jsr:@supabase/functions-js/edge-runtime.d.ts";
const cors={"Access-Control-Allow-Origin":"*","Access-Control-Allow-Headers":"authorization, apikey, content-type, x-client-info","Access-Control-Allow-Methods":"POST, OPTIONS","Content-Type":"application/json"};
const reply=(b:unknown,s=200)=>new Response(JSON.stringify(b),{status:s,headers:cors});
const ROLES=['super_admin','manager','admin','branch_admin','supporter','marketing','teacher','student'];
const CAN:Record<string,string[]>={super_admin:ROLES,manager:['admin','supporter','marketing','teacher','student'],branch_admin:['admin','supporter','marketing','teacher','student'],admin:['teacher','student']};
const NOBRANCH=['super_admin','marketing'];
// Xodim hisobini yaratadi yoki yangilaydi (telefon bo'yicha). Yangi parol kamida 6 belgi.
// Marketing xodimi (filiali «Markaz», branch_id = null; Dilmurod, 2027-01-02): direktordan tashqari faqat bazadagi public.mk_staff_can
// ruxsat bergan menejer (21-mikrorayon) — va faqat reestrda faol marketing xodimi bo'lib turgan telefon uchun. Ya'ni ismi/telefoni/paroli
// o'zgaradi; yangi xodim qo'shish, o'chirish, lavozim yoki rolni almashtirish yo'q. Testlar: tests/staff/create_staff_edge_test.mjs
const wait=(ms:number)=>new Promise(r=>setTimeout(r,ms));
Deno.serve(async(req:Request)=>{
 if(req.method==='OPTIONS')return new Response('ok',{headers:cors});
 if(req.method!=='POST')return reply({error:'Noto‘g‘ri so‘rov.'},405);
 const url=Deno.env.get('SUPABASE_URL'),key=Deno.env.get('SUPABASE_SERVICE_ROLE_KEY'),anon=Deno.env.get('SUPABASE_ANON_KEY'),auth=req.headers.get('authorization');
 if(!url||!key||!anon||!auth)return reply({error:'Kirish talab qilinadi.'},401);
 const caller={apikey:anon,Authorization:auth,'Content-Type':'application/json'};
 const ur=await fetch(url+'/auth/v1/user',{headers:caller});if(!ur.ok)return reply({error:'Kirish talab qilinadi.'},401);
 const user=await ur.json();
 const h={apikey:key,Authorization:`Bearer ${key}`,'Content-Type':'application/json'};
 const mr=await fetch(url+'/rest/v1/profiles?id=eq.'+encodeURIComponent(user.id)+'&select=role,active,branch_id',{headers:h});
 const me=mr.ok?(await mr.json())[0]:null;
 if(!me?.active||!CAN[me.role])return reply({error:'Ruxsat yo‘q.'},403);
 let body:any;try{body=await req.json()}catch{return reply({error:'Ma’lumot noto‘g‘ri.'},400)}
 const phone=String(body.phone??'').replace(/\D/g,'').replace(/^(\d{9})$/,'998$1'),name=String(body.fullName??'').trim(),password=body.password==null?'':String(body.password),role=String(body.role??''),position=String(body.position??'').slice(0,80),active=body.active!==false;
 const dirs=Array.isArray(body.directions)?body.directions.map(String).slice(0,6):[];
 if(!/^998\d{9}$/.test(phone)||name.length<2||name.length>100||!ROLES.includes(role))return reply({error:'Ism, telefon va rolni tekshiring.'},400);
 if(password&&(password.length<6||password.length>64))return reply({error:'Parol kamida 6 belgidan iborat bo‘lsin.'},400);
 if(!CAN[me.role].includes(role))return reply({error:'Bu rolni boshqarishga ruxsat yo‘q.'},403);
 const mk=role==='marketing'&&me.role!=='super_admin';let pos=position;
 if(mk){
  if(!active)return reply({error:'Marketing xodimini faqat direktor o‘chira oladi.'},403);
  let st:any=null;
  // telefon hozirgina tahrirlangan bo'lsa, reestr bazaga 1-3 soniya keyin yoziladi — biroz kutamiz
  for(let i=0;;i++){
   const r=await fetch(url+'/rest/v1/rpc/mk_staff_can',{method:'POST',headers:caller,body:JSON.stringify({p_phone:'+'+phone})});
   if(!r.ok&&r.status!==404)return reply({error:'Server hozir javob bermadi, qayta uriniladi.'},503);
   st=r.ok?await r.json():null;
   if(!st)return reply({error:'Marketing xodimlarini boshqarishga ruxsat yo‘q.'},403);
   if(st.found||i>=3)break;
   await wait(1500);
  }
  if(!st.found)return reply({error:'Bu telefon raqami xodimlar ro‘yxatida hali yo‘q, qayta uriniladi.'},409);
  pos=String(st.position??'').slice(0,80);
 }
 let branch:string|null=body.branchId?String(body.branchId):null;
 if(!branch&&body.branchName){const bn=String(body.branchName).trim();const br=await fetch(`${url}/rest/v1/branches?name=ilike.${encodeURIComponent(bn)}&select=id`,{headers:h});const l=br.ok?await br.json():[];branch=l[0]?.id||null}
 if(me.role!=='super_admin')branch=mk?null:me.branch_id;
 if(!branch&&!NOBRANCH.includes(role))return reply({error:'Filial topilmadi.'},400);
 const email=`${phone}@accounts.newaction.invalid`;
 const ex=await fetch(`${url}/rest/v1/profiles?phone=eq.${encodeURIComponent('+'+phone)}&select=id,role,branch_id`,{headers:h});
 const old=ex.ok?(await ex.json())[0]:null;
 let id:string;
 const setPw=async(uid:string)=>{if(!password)return true;const r=await fetch(`${url}/auth/v1/admin/users/${uid}`,{method:'PUT',headers:h,body:JSON.stringify({password})});return r.ok};
 if(old){
  if(old.role==='super_admin'&&me.role!=='super_admin')return reply({error:'Ruxsat yo‘q.'},403);
  if(mk){if(old.role!=='marketing')return reply({error:'Bu telefon raqami boshqa xodim yoki o‘quvchi hisobida.'},403)}
  else if(me.role!=='super_admin'&&(old.role==='marketing'||old.branch_id!==me.branch_id||!CAN[me.role].includes(old.role)))return reply({error:'Bu xodim boshqa filialda.'},403);
  id=old.id;if(!(await setPw(id)))return reply({error:'Parolni yangilab bo‘lmadi.'},500);
 } else {
  if(!password)return reply({error:'Yangi hisob uchun parol kerak.'},400);
  const cr=await fetch(url+'/auth/v1/admin/users',{method:'POST',headers:h,body:JSON.stringify({email,password,email_confirm:true,user_metadata:{full_name:name}})});
  if(!cr.ok)return reply({error:'Hisob yaratilmadi.'},400);
  id=(await cr.json()).id;
 }
 const up=await fetch(`${url}/rest/v1/profiles?id=eq.${id}`,{method:'PATCH',headers:{...h,Prefer:'return=representation'},body:JSON.stringify({full_name:name,phone:'+'+phone,role,branch_id:branch,active,position:pos||null,directions:dirs})});
 if(!up.ok||(await up.json()).length!==1){if(!old)await fetch(`${url}/auth/v1/admin/users/${id}`,{method:'DELETE',headers:h});return reply({error:'Hisobni saqlab bo‘lmadi.'},500)}
 if(role==='student'&&!old){await fetch(`${url}/rest/v1/students`,{method:'POST',headers:h,body:JSON.stringify({profile_id:id,branch_id:branch,full_name:name,phone:'+'+phone})})}
 // Direktor/menejer ko'ra olishi uchun yangi parolning nusxasi alohida qulflangan jadvalda saqlanadi (xodimlar uchun, o'quvchi va direktorniki emas).
 if(password&&role!=='student'&&role!=='super_admin'){try{await fetch(url+'/rest/v1/rpc/staff_pin_put',{method:'POST',headers:h,body:JSON.stringify({p_phone:'+'+phone,p_pin:password})})}catch(_e){}}
 return reply({message:old?'Hisob yangilandi.':'Hisob yaratildi.',id,created:!old});
});
