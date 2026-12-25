-- Supporter qabul grafigi (Dilmurod, 2026-12-23): oxirgi vaqt 1-mahalda 12:00, 2-mahalda 17:30; o'quvchi bir kunda faqat bitta yarim soat oladi.
-- 2026-12-supporter-booking.sql dan keyin. sup_slots qoidasi supbook.js slotsFromSched bilan bir xil bo'lsin. Test: python3 tests/db/supbook_limits_test.py
create or replace function app_private.sup_slots(p_sup text, p_date date)
returns text[]
language plpgsql stable security definer set search_path to ''
as $function$
declare
 def jsonb := '{"days":[1,2,3,4,5,6],"s1":"09:00","e1":"13:00","s2":"14:00","e2":"18:00"}';
 sch jsonb; hs jsonb; hh jsonb; dow int := extract(dow from p_date)::int; d text := to_char(p_date,'YYYY-MM-DD');
 res text[] := '{}'; pr text[]; a text; b text; ss int; ee int; t int;
begin
 select s.data->'schedules'->p_sup into sch from app_private.app_state_store s where s.key='newActionAttendanceV2';
 sch := def || case when jsonb_typeof(sch)='object' then sch else '{}'::jsonb end;
 if (sch->'split')='true'::jsonb and jsonb_typeof(sch->'even')='object' and dow in (2,4,6) then sch := sch || (sch->'even'); end if;
 if jsonb_typeof(sch->'days')<>'array' or not ((sch->'days') @> to_jsonb(dow)) then return res; end if;
 select s.data->'holidays' into hs from app_private.app_state_store s where s.key='newActionDirectorSettingsDemoV1';
 select s.data into hh from app_private.app_state_store s where s.key='newActionHolidaysV1';
 if jsonb_typeof(hs)='array' and exists(select 1 from jsonb_array_elements(hs) h where coalesce(case when jsonb_typeof(h)='object' then h->>'date' else h#>>'{}' end,'')=d) then return res; end if;
 if jsonb_typeof(hh)='array' and exists(select 1 from jsonb_array_elements(hh) h where coalesce(case when jsonb_typeof(h)='object' then h->>'date' else h#>>'{}' end,'')=d) then return res; end if;
 foreach pr slice 1 in array array[array['s1','e1'],array['s2','e2']] loop
  a := sch->>pr[1]; b := sch->>pr[2];
  if a ~ '^([01]?[0-9]|2[0-3]):[0-5][0-9]$' and b ~ '^([01]?[0-9]|2[0-3]):[0-5][0-9]$' then
   ss := split_part(a,':',1)::int*60+split_part(a,':',2)::int; ee := split_part(b,':',1)::int*60+split_part(b,':',2)::int;
   ss := ((ss+29)/30)*30; ee := least((ee/30)*30, case when pr[1]='s1' and ss<=720 then 750 else 1080 end); t := ss; -- oxirgi vaqt: 1-mahal 12:00, 2-mahal 17:30
   while t+30<=ee loop res := res || to_char(make_time(t/60,t%60,0),'HH24:MI'); t := t+30; end loop;
  end if;
 end loop;
 return (select coalesce(array_agg(distinct x order by x),'{}') from unnest(res) x);
end $function$;

create or replace function public.student_sup_book(p_sup text, p_date text, p_slots jsonb, p_name text, p_group text, p_module text, p_note text default '')
returns jsonb
language plpgsql security definer set search_path to ''
as $function$
declare
 pid text := app_private.student_pid(); brs jsonb; sbr text; d date; today date := (now() at time zone 'Asia/Tashkent')::date;
 nowts timestamp := (now() at time zone 'Asia/Tashkent'); cur jsonb; its jsonb; nw jsonb := '[]'::jsonb; sl text; ok text[];
 nm text := btrim(coalesce(p_name,'')); gr text := btrim(coalesce(p_group,'')); md text := btrim(coalesce(p_module,'')); nt text := btrim(coalesce(p_note,''));
 mine int; n int; stamp text := to_char(nowts,'YYYY-MM-DD"T"HH24:MI:SS');
begin
 if pid is null then raise exception 'O‘quvchi topilmadi' using errcode='42501'; end if;
 if nm='' then raise exception 'Ism va familiyani kiriting.'; end if;
 if gr='' then raise exception 'Guruhni kiriting.'; end if;
 if md='' then raise exception 'O‘tiladigan modulni kiriting.'; end if;
 if length(nm)>80 or length(gr)>60 or length(md)>60 or length(nt)>300 then raise exception 'Matn juda uzun.'; end if;
 if p_date !~ '^\d{4}-\d{2}-\d{2}$' then raise exception 'Sana noto‘g‘ri.'; end if;
 d := p_date::date;
 if d<today or d>today+6 then raise exception 'Faqat bugundan boshlab 7 kun ichida yozilish mumkin.'; end if;
 if jsonb_typeof(p_slots) is distinct from 'array' then raise exception 'Vaqtni tanlang.'; end if;
 if jsonb_array_length(p_slots)<>1 then raise exception 'Bir kunda faqat bitta yarim soatlik vaqt tanlash mumkin.'; end if;
 brs := app_private.student_branches(pid);
 select x->>'branch' into sbr from app_private.app_state_store s, jsonb_array_elements(case when jsonb_typeof(s.data->'list')='array' then s.data->'list' else '[]'::jsonb end) x
  where s.key='newActionStaffRegistryV1' and x->>'id'=p_sup and x->>'role'='Supporter' and coalesce(x->>'status','Faol')='Faol';
 if sbr is null or not (brs ? sbr) then raise exception 'Bu supporterga yozilib bo‘lmaydi.'; end if;
 ok := app_private.sup_slots(p_sup,d);
 insert into app_private.app_state_store(key,data,version) values('newActionSupBookingsV1','{"items":[]}'::jsonb,0) on conflict(key) do nothing;
 select data into cur from app_private.app_state_store where key='newActionSupBookingsV1' for update;
 its := case when jsonb_typeof(cur->'items')='array' then cur->'items' else '[]'::jsonb end;
 if exists(select 1 from jsonb_array_elements(its) it where it->>'pid'=pid and it->>'by'='student' and it->>'date'=p_date) then raise exception 'Siz bu kunga allaqachon yozilgansiz. Bir kunda faqat bitta yarim soatlik vaqt olish mumkin.'; end if;
 for sl in select distinct value #>> '{}' from jsonb_array_elements(p_slots) loop
  if sl is null or not (sl = any(ok)) then raise exception 'Tanlangan vaqt supporterning ish vaqtiga to‘g‘ri kelmaydi (%).', coalesce(sl,'?'); end if;
  if (d::text||' '||sl)::timestamp <= nowts then raise exception 'O‘tib ketgan vaqtga yozilib bo‘lmaydi (%).', sl; end if;
  if exists(select 1 from jsonb_array_elements(its) it where it->>'sup'=p_sup and it->>'date'=p_date and it->>'time'=sl) then raise exception 'Bu vaqt band (%). Sahifani yangilang.', sl; end if;
  if exists(select 1 from jsonb_array_elements(its) it where it->>'pid'=pid and it->>'date'=p_date and it->>'time'=sl) then raise exception 'Siz bu vaqtga (%) allaqachon yozilgansiz.', sl; end if;
  nw := nw || jsonb_build_array(jsonb_build_object('id','b'||substr(md5(random()::text||clock_timestamp()::text||sl),1,10),'sup',p_sup,'date',p_date,'time',sl,'kind','student',
        'name',nm,'group',gr,'module',md,'note',nt,'by','student','pid',pid,'at',stamp));
 end loop;
 select count(*) into mine from jsonb_array_elements(its) it where it->>'pid'=pid and it->>'by'='student' and it->>'date' ~ '^\d{4}-\d{2}-\d{2}$' and it->>'time' ~ '^\d{2}:\d{2}$' and ((it->>'date')||' '||(it->>'time'))::timestamp > nowts;
 n := jsonb_array_length(nw);
 if mine+n>4 then raise exception 'Oldindan ko‘pi bilan 4 kunga yozilish mumkin. Sizda hozir % ta bor.', mine; end if;
 update app_private.app_state_store set data=jsonb_set(cur,'{items}',its||nw,true), version=version+1, updated_at=now(), updated_by=(select auth.uid()) where key='newActionSupBookingsV1';
 return public.student_sup_board();
end $function$;
