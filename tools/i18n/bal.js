// qavs/tirnoq mosligi: tarjimada asl matndagidek ochiq/yopiq belgilar bormi
const fs=require('fs'),todo=require('./todo.json');const S=s=>{let o={};for(const [a,b,n] of [['(',')','p'],['«','»','q'],['“','”','d']]){let x=0,m=0;for(const c of s){if(c===a)x++;if(c===b){x--;m=Math.min(m,x)}}o[n]=x+'/'+m}return JSON.stringify(o)};
const norm=s=>s.replace(/"/g,'');
for(const f of fs.readdirSync(__dirname+'/tr'))for(const l of fs.readFileSync(__dirname+'/tr/'+f,'utf8').split('\n')){const a=l.split('|');if(a.length!==3)continue;const u=todo[+a[0]].t;for(const i of [1,2]){if(!a[i])continue;const uq=u.replace(/[«“]/g,'«').replace(/[»”]/g,'»'),tq=a[i].replace(/[«“]/g,'«').replace(/[»”]/g,'»');if(S(uq)!==S(tq))console.log(f+' '+a[0]+' '+['','RU','KAA'][i]+' | '+u+' | '+a[i])}}
