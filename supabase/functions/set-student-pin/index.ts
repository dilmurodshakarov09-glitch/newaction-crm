import "jsr:@supabase/functions-js/edge-runtime.d.ts";
const cors={"Access-Control-Allow-Origin":"*","Access-Control-Allow-Headers":"authorization, apikey, content-type, x-client-info","Access-Control-Allow-Methods":"POST, OPTIONS","Content-Type":"application/json"};
const reply=(b:unknown,s=200)=>new Response(JSON.stringify(b),{status:s,headers:cors});
// O'quvchining Student App parolini (4 raqam) faqat direktor/menejer/admin o'zgartiradi.
// Tekshiruv va yozish — public.student_pin_set (chaqiruvchi huquqi bilan): CRM'dagi parol va o'quvchi hisobi birga almashadi.
Deno.serve(async(req:Request)=>{
 if(req.method==='OPTIONS')return new Response('ok',{headers:cors});
 if(req.method!=='POST')return reply({error:'Noto‘g‘ri so‘rov.'},405);
 const url=Deno.env.get('SUPABASE_URL'),anon=Deno.env.get('SUPABASE_ANON_KEY'),auth=req.headers.get('authorization');
 if(!url||!anon||!auth)return reply({error:'Kirish talab qilinadi.'},401);
 let body:any;try{body=await req.json()}catch{return reply({error:'Ma’lumot noto‘g‘ri.'},400)}
 const r=await fetch(url+'/rest/v1/rpc/student_pin_set',{method:'POST',headers:{apikey:anon,Authorization:auth,'Content-Type':'application/json'},
  body:JSON.stringify({p_pin:String(body.password??''),p_pid:body.pid?String(body.pid):null,p_phone:String(body.phone??'')})});
 const j=await r.json().catch(()=>null);
 if(!r.ok){const own=['42501','22023'].includes(j?.code);return reply({error:own?j.message:'Parolni yangilab bo‘lmadi.'},j?.code==='42501'?403:own?400:500)}
 return reply(j);
});
