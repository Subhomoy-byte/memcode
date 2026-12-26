-- MEMcode production remote MCP tokens (Supabase project: relaymemory)
-- Stores ONLY SHA-256 hashes of per-repo revocable tokens (never plaintext).
-- Zero GENIFFY_API_KEY values are ever exposed to client laptops or coding agents.

create table if not exists public.agent_tokens (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete cascade,
  repo_full_name text not null,
  space_id text not null,
  label text not null default 'mcp-agent',
  token_prefix text not null,
  token_hash text not null unique,
  created_at timestamptz not null default now(),
  last_used_at timestamptz,
  revoked_at timestamptz
);

create index if not exists idx_agent_tokens_user_repo
  on public.agent_tokens (user_id, repo_full_name);

create index if not exists idx_agent_tokens_hash
  on public.agent_tokens (token_hash);

-- Deny all direct browser/PostgREST access; server uses service_role only.
alter table public.agent_tokens enable row level security;

revoke all on table public.agent_tokens from anon, authenticated;
grant select, insert, update, delete on table public.agent_tokens to service_role;
