-- Test uchun eng kam muhit: rollar, profil/filial jadvallari va eski (repo'da yo'q) yordamchi funksiyalar. tests/db/role_scope_test.py
create role authenticated; create role anon; create role service_role;
create schema app_private; create schema auth;
create table public.branches(id uuid primary key, name text);
create table public.profiles(id uuid primary key, role text, branch_id uuid, full_name text, phone text, position text, active boolean default true);
create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid $$;
create table public.app_state(key text primary key, data jsonb, version bigint default 1, updated_at timestamptz default now(), updated_by uuid);
CREATE OR REPLACE FUNCTION app_private.current_role() RETURNS text LANGUAGE sql STABLE SECURITY DEFINER SET search_path TO '' AS $function$ select p.role::text from public.profiles p where p.id=(select auth.uid()) and p.active $function$;
CREATE OR REPLACE FUNCTION app_private.state_can(k text, w boolean) RETURNS boolean LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path TO '' AS $function$
declare a jsonb := app_private.state_acl_json();
begin
 if (a->'deny') ? k then return false; end if;
 if (a->>'all')::boolean then return true; end if;
 if (a->'rw') ? k then return true; end if;
 if exists(select 1 from jsonb_array_elements_text(coalesce(a->'prefix_rw','[]'::jsonb)) p where k like p||'%') then return true; end if;
 if not w and (a->'ro') ? k then return true; end if;
 return false;
end $function$;

CREATE OR REPLACE FUNCTION app_private.current_branch() RETURNS uuid LANGUAGE sql STABLE SECURITY DEFINER SET search_path TO '' AS $function$ select p.branch_id from public.profiles p where p.id=(select auth.uid()) and p.active $function$;
CREATE OR REPLACE FUNCTION app_private.student_pid() RETURNS text LANGUAGE sql STABLE AS $function$ select null::text $function$;
