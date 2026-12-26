-- MEMcode write-through buffer (Supabase project: relaymemory)
-- Eliminates Geniffy async indexing lag (~15-45s) on memcode_recall, check_diff,
-- memories, and skills while keeping Geniffy as the long-term semantic memory store.
-- Stores ONLY secret-scrubbed text (never raw secrets or API keys).
-- RLS enabled: locked to service_role only (zero direct browser/PostgREST access).

create table if not exists public.memory_buffer (
  id uuid primary key default gen_random_uuid(),
  space_id text not null,
  repo_full_name text not null,
  kind text not null check (kind in ('dead_end', 'working_fix', 'handoff', 'note', 'stale')),
  task text not null default 'general',
  text text not null,
  source_id text,
  memory_id bigint,
  via text not null default 'mcp',
  meta jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  expires_at timestamptz not null default (now() + interval '15 minutes')
);

create index if not exists idx_memory_buffer_space_active
  on public.memory_buffer (space_id, expires_at desc, created_at desc);

alter table public.memory_buffer enable row level security;

revoke all on table public.memory_buffer from anon, authenticated;
grant select, insert, update, delete on table public.memory_buffer to service_role;
