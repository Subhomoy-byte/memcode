-- RelayMemory SaaS schema (Supabase project: relaymemory)
-- Stores users, connected repositories, revocable API sessions, and durable audit events.
-- No secrets, OAuth tokens, or GENIFFY_API_KEY values are stored in the database.

create or replace function public.set_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

create table if not exists public.users (
  id uuid primary key default gen_random_uuid(),
  github_id bigint not null unique,
  login text not null unique,
  display_name text,
  email text,
  avatar_url text,
  html_url text,
  plan text not null default 'free' check (plan in ('free', 'pro', 'enterprise')),
  role text not null default 'member' check (role in ('admin', 'member', 'readonly')),
  created_at timestamptz not null default now(),
  last_login_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create trigger users_set_updated_at
  before update on public.users
  for each row execute function public.set_updated_at();

create table if not exists public.connected_repos (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete cascade,
  github_repo_id bigint,
  owner text not null,
  name text not null,
  full_name text not null,
  space_id text not null,
  is_private boolean not null default false,
  default_branch text not null default 'main',
  html_url text,
  connected_at timestamptz not null default now(),
  last_synced_at timestamptz not null default now(),
  unique (user_id, full_name)
);

create index if not exists idx_connected_repos_user_id on public.connected_repos (user_id);
create index if not exists idx_connected_repos_space_id on public.connected_repos (space_id);

create table if not exists public.api_sessions (
  jti text primary key,
  user_id uuid not null references public.users(id) on delete cascade,
  expires_at timestamptz not null,
  revoked_at timestamptz,
  created_at timestamptz not null default now()
);

create index if not exists idx_api_sessions_user_id on public.api_sessions (user_id);
create index if not exists idx_api_sessions_expires_at on public.api_sessions (expires_at);

create table if not exists public.audit_events (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references public.users(id) on delete set null,
  repo_full_name text,
  space_id text,
  action text not null,
  status_code integer,
  x_request_ids text[] not null default '{}',
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create index if not exists idx_audit_events_user_created on public.audit_events (user_id, created_at desc);
create index if not exists idx_audit_events_space_created on public.audit_events (space_id, created_at desc);

-- Deny all direct browser/PostgREST access; server uses service_role only.
alter table public.users enable row level security;
alter table public.connected_repos enable row level security;
alter table public.api_sessions enable row level security;
alter table public.audit_events enable row level security;

revoke all on table public.users from anon, authenticated;
revoke all on table public.connected_repos from anon, authenticated;
revoke all on table public.api_sessions from anon, authenticated;
revoke all on table public.audit_events from anon, authenticated;

grant select, insert, update, delete on table public.users to service_role;
grant select, insert, update, delete on table public.connected_repos to service_role;
grant select, insert, update, delete on table public.api_sessions to service_role;
grant select, insert, update, delete on table public.audit_events to service_role;
