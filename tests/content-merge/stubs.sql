-- Mahalliy test uchun Supabase'dagi bog'liqliklarning soddalashtirilgan nusxasi (faqat test bazasida).
create schema if not exists auth;
create schema if not exists app_private;
create or replace function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('test.uid', true),'')::uuid $$;
create table if not exists app_private.app_state_store(key text primary key, data jsonb not null, version bigint not null default 1,
  updated_at timestamptz not null default now(), updated_by uuid);
create table if not exists app_private.state_backups(id bigserial primary key, key text, data jsonb, version bigint, note text, at timestamptz default now());
create or replace function app_private.state_can(k text, w boolean) returns boolean language sql stable as $$ select true $$;
create or replace function app_private.st_ctx() returns jsonb language sql stable as $$ select '{"mode":"full"}'::jsonb $$;
create or replace function app_private.state_merge(k text, cur jsonb, nw jsonb) returns jsonb language sql immutable as $$ select nw $$;
