/* Xarajat kategoriyalari (Moliya → Xarajatlar): ro'yxat, qo'shish, olib tashlash. director/manager/admin.html da ulanadi — yagona nusxa.
   - newActionExpenseCategoriesDemoV1 = [nom…]   qo'shilganlar (haqiqiy ma'lumot)
   - newActionExpenseCatsOffV1       = [nom…]   olib tashlanganlar (standartlari ham); faqat tanlovdan yashiradi — eski xarajatlar o'zgarmaydi,
     shu nom qayta qo'shilsa tiklanadi.
   Qo'shish: direktor, filial menejeri; olib tashlash: direktor. Test: tests/balance/expense_cats_test.py */
(function(){
 var K='newActionExpenseCategoriesDemoV1',OFF='newActionExpenseCatsOffV1',STD=['Ijara','Marketing','Kommunal','Boshqa'];
 var rd=function(k){try{var v=JSON.parse(localStorage.getItem(k)||'[]');return Array.isArray(v)?v.filter(function(x){return typeof x==='string'&&x.trim()}):[]}catch(e){return []}};
 var wr=function(k,v){localStorage.setItem(k,JSON.stringify(v))},lc=function(x){return String(x).trim().toLocaleLowerCase()};
 var has=function(l,x){return l.some(function(y){return lc(y)===lc(x)})},uniq=function(l){return l.filter(function(x,i){return x&&l.findIndex(function(y){return lc(y)===lc(x)})===i})};
 var esc=function(x){return String(x==null?'':x).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})};
 var all=function(used){return uniq(STD.concat(rd(K),used||[]))},names=function(used){var off=rd(OFF);return all(used).filter(function(x){return !has(off,x)})};
 var canAdd=function(){return window.NewActionExpenseCategoryCreateAllowed!==false},canDel=function(){try{return canAdd()&&(!window.NewActionStaff||!NewActionStaff.panel||NewActionStaff.panel()==='director')}catch(e){return false}};
 function add(name,used){
  name=String(name||'').trim().replace(/\s+/g,' ');
  if(!canAdd())return{err:'Kategoriyani direktor yoki filial menejeri qo‘shadi.'};
  if(name.length<2)return{err:'Kategoriya nomini kamida 2 harf bilan kiriting.'};
  var ex=names(used).find(function(x){return lc(x)===lc(name)});if(ex)return{err:'Bu kategoriya mavjud — tanlab qo‘yildi.',name:ex};
  var off=rd(OFF),old=all(used).find(function(x){return lc(x)===lc(name)});
  if(has(off,name))wr(OFF,off.filter(function(x){return lc(x)!==lc(name)}));
  if(!old){var l=rd(K);l.push(name);wr(K,l)}
  return{name:old||name};
 }
 function remove(name,used){
  if(!canDel())return{err:'Kategoriyani faqat direktor olib tashlaydi.'};
  if(names(used).length<2)return{err:'Kamida bitta kategoriya qolishi kerak.'};
  var off=rd(OFF);if(!has(off,name)){off.push(name);wr(OFF,off)}
  var l=rd(K);if(has(l,name))wr(K,l.filter(function(x){return lc(x)!==lc(name)}));
  return{ok:true};
 }
 /* ---- forma ---- */
 var draft=null,mem={};
 /* ko'rinish sozlamasi: nomi newAction… emas — bulutga sinxronlanmaydi */
 var ui=function(k,v){k='naUiExp_'+k;if(v===undefined){try{return localStorage.getItem(k)||mem[k]}catch(e){return mem[k]}}mem[k]=v;try{localStorage.setItem(k,v)}catch(e){}};
 var read=function(f){var o={};f.querySelectorAll('[name]').forEach(function(x){o[x.name]=x.value});var c=f.querySelector('#fin-category-name');if(c)o['#new']=c.value;return o};
 function fill(form,filter,used,pick){
  var s=form.querySelector('[name="category"]'),cur=pick||s.value,n=names(used),opt=function(x){return '<option value="'+esc(x)+'">'+esc(x)+'</option>'};
  s.innerHTML=n.map(opt).join('');s.value=n.indexOf(cur)>=0?cur:n[0];s.dispatchEvent(new Event('change',{bubbles:true}));
  if(filter){var fv=filter.value;filter.innerHTML='<option value="">Barchasi</option>'+uniq(n.concat(used||[])).map(opt).join('');filter.value=fv;if(filter.selectedIndex<0)filter.value=''}
  var box=form.querySelector('[data-cat-list]');if(box)box.innerHTML=n.map(function(x){return '<span class="fin-cat-chip">'+esc(x)+'<button type="button" data-cat-del="'+esc(x)+'" aria-label="'+esc(x)+' kategoriyasini olib tashlash">×</button></span>'}).join('');
 }
 function mount(form,filter,usedFn){
  if(!form||form.dataset.cats)return;form.dataset.cats='1';
  var s=form.querySelector('[name="category"]');
  /* butun formani yashirish/ochish — holat shu qurilmada eslab qolinadi */
  var h=form.querySelector('h3'),t=document.createElement('button');t.type='button';t.className='fin-form-toggle';h.classList.add('fin-form-head');h.appendChild(t);
  var show=function(){var off=ui('form')==='0';form.classList.toggle('is-off',off);t.textContent=off?'▾ Ochish':'▴ Yashirish';t.setAttribute('aria-expanded',String(!off))};
  t.addEventListener('click',function(){ui('form',ui('form')==='0'?'1':'0');show()});show();
  if(canAdd()){
   var row=document.createElement('details');row.className='fin-cat-box';row.open=ui('cat')==='1';
   row.innerHTML='<summary>Kategoriya qo‘shish'+(canDel()?' yoki olib tashlash':'')+'</summary><div class="fin-add-category"><label>Yangi kategoriya<input id="fin-category-name" type="text" maxlength="60" placeholder="Kategoriya nomi" autocomplete="off"></label><button type="button" id="fin-category-add">＋ Qo‘shish</button><p role="status" id="fin-category-status"></p>'+(canDel()?'<div class="fin-cat-manage"><b>Olib tashlash uchun × ni bosing</b><div data-cat-list></div><small>Faqat tanlovdan olinadi, oldin kiritilgan xarajatlar o‘zgarmaydi. Nomini qayta qo‘shsangiz tiklanadi.</small></div>':'')+'</div>';
   row.addEventListener('toggle',function(){ui('cat',row.open?'1':'0')});
   s.closest('label').after(row);
  }
  fill(form,filter,usedFn());
  if(draft){var d=draft;Object.keys(d).forEach(function(k){if(k==='#new'){var c=form.querySelector('#fin-category-name');if(c)c.value=d[k];return}var x=form.querySelector('[name="'+k+'"]');if(!x)return;if(k==='category'&&![].some.call(x.options,function(o){return o.value===d[k]}))return;x.value=d[k]});s.dispatchEvent(new Event('change',{bubbles:true}))}
  var keep=function(){draft=read(form)},say=function(t){var p=form.querySelector('#fin-category-status');if(p)p.textContent=t};
  form.addEventListener('input',keep);form.addEventListener('change',function(e){if(e.isTrusted)keep()});
  /* saqlangach forma yangidan chiziladi (toza); rad etilsa yozilganlar joyida qoladi */
  form.addEventListener('submit',function(){draft=null;setTimeout(function(){if(form.isConnected)keep()},0)});
  var doAdd=function(){var i=form.querySelector('#fin-category-name'),r=add(i.value,usedFn());if(r.name){fill(form,filter,usedFn(),r.name);i.value=''}keep();say(r.err||('«'+r.name+'» qo‘shildi va tanlandi.'))};
  form.addEventListener('keydown',function(e){if(e.key==='Enter'&&e.target.id==='fin-category-name'){e.preventDefault();doAdd()}});
  form.addEventListener('click',function(e){
   if(e.target.closest('#fin-category-add')){doAdd();return}
   var b=e.target.closest('[data-cat-del]');if(!b)return;
   if(!b.dataset.sure){b.dataset.sure='1';b.textContent='Ha, olib tashlash';setTimeout(function(){if(b.isConnected){delete b.dataset.sure;b.textContent='×'}},4000);return}
   var n=b.dataset.catDel,r=remove(n,usedFn());if(r.ok)fill(form,filter,usedFn());keep();say(r.err||('«'+n+'» olib tashlandi.'));
  });
 }
 var css=document.createElement('style');css.textContent='.fin-cat-box{grid-column:1/-1}.fin-cat-box>summary{cursor:pointer;color:#2456c9;font-weight:600;font-size:13px;padding:4px 0}.fin-cat-box[open]>summary{margin-bottom:6px}.fin-form-head{display:flex;justify-content:space-between;align-items:center;gap:10px}#view-finance .fin-form-toggle{min-height:32px!important;padding:4px 12px!important;border:1px solid #c9d7ff!important;border-radius:999px!important;background:#eef3ff!important;color:#2456c9!important;font-size:12px;font-weight:600;box-shadow:none!important}.fin-expense-form.is-off>:not(h3){display:none!important}.fin-expense-form .fin-add-category{grid-column:1/-1;grid-template-columns:minmax(0,1fr) auto}.fin-add-category p:empty{display:none}.fin-cat-manage{grid-column:1/-1;font-size:12px;color:#52647a}.fin-cat-manage [data-cat-list]{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}.fin-cat-chip{display:inline-flex;align-items:center;gap:6px;background:#eef3ff;color:#1e3a6b;border-radius:999px;padding:3px 4px 3px 12px;font-weight:600}#view-finance .fin-cat-chip button{min-height:26px!important;height:26px;min-width:26px;padding:0 8px!important;border:0!important;border-radius:999px!important;background:#dbe5fb!important;color:#1e3a6b!important;font-size:13px;line-height:1;box-shadow:none!important}#view-finance .fin-cat-chip button[data-sure]{background:#d92d20!important;color:#fff!important}';document.head.appendChild(css);
 window.NAExpCats={names:names,add:add,remove:remove,mount:mount,refresh:function(form,filter,used){if(form&&form.dataset.cats)fill(form,filter,used)},reset:function(){draft=null},keys:[K,OFF]};
})();
