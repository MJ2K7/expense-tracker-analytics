create table if not exists public.transactions (
 id uuid primary key default gen_random_uuid(),
 user_id uuid not null references auth.users(id) on delete cascade,
 title text not null,
 category text not null,
 date date not null,
 amount numeric(12,2) not null check (amount > 0),
 type text not null check (type in ('income','expense')),
 created_at timestamptz not null default now()
);
alter table public.transactions enable row level security;
drop policy if exists "Users can view their own transactions" on public.transactions;
create policy "Users can view their own transactions" on public.transactions for select using (auth.uid() = user_id);
drop policy if exists "Users can add their own transactions" on public.transactions;
create policy "Users can add their own transactions" on public.transactions for insert with check (auth.uid() = user_id);
drop policy if exists "Users can delete their own transactions" on public.transactions;
create policy "Users can delete their own transactions" on public.transactions for delete using (auth.uid() = user_id);
