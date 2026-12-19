-- RelayMemory password authentication migration (Supabase project: relaymemory)
-- Stores ONLY salted scrypt password hashes in an isolated RLS-locked table.
-- No plaintext passwords, OAuth tokens, or API keys are ever stored in the database.

alter table public.users
  alter column github_id drop not null;

alter table public.users
  add column if not exists auth_provider text not null default 'github'
  check (auth_provider in ('github', 'password', 'both'));

create table if not exists public.user_credentials (
  user_id uuid primary key references public.users(id) on delete cascade,
  username_lower text not null unique check (username_lower ~ '^[a-z0-9_.-]{3,32}$'),
  password_hash text not null,
  failed_attempts integer not null default 0 check (failed_attempts >= 0),
  locked_until timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

drop trigger if exists user_credentials_set_updated_at on public.user_credentials;
create trigger user_credentials_set_updated_at
  before update on public.user_credentials
  for each row execute function public.set_updated_at();

create index if not exists idx_user_credentials_username_lower
  on public.user_credentials (username_lower);

-- Deny all direct browser/PostgREST access; server uses service_role only.
alter table public.user_credentials enable row level security;

revoke all on table public.user_credentials from anon, authenticated;
grant select, insert, update, delete on table public.user_credentials to service_role;
