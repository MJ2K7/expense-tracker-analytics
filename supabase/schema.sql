-- Savingwise database schema (Supabase / Postgres 15+)
-- Safe to run repeatedly in the Supabase SQL Editor.

create table if not exists public.transactions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  category text not null,
  date date not null,
  amount numeric(12,2) not null check (amount > 0),
  type text not null check (type in ('income', 'expense')),
  created_at timestamptz not null default now()
);

-- Composite index for per-user date-filtered and date-ordered queries
-- Covers: WHERE user_id = ? AND date BETWEEN ? AND ? ORDER BY date DESC, id ASC
create index if not exists transactions_user_date_idx
  on public.transactions (user_id, date desc, id asc);

alter table public.transactions enable row level security;
revoke all on table public.transactions from anon, authenticated;
grant select, insert, delete on table public.transactions to authenticated;

drop policy if exists "Users can view their own transactions" on public.transactions;
create policy "Users can view their own transactions"
  on public.transactions
  for select
  to authenticated
  using ((select auth.uid()) = user_id);

drop policy if exists "Users can add their own transactions" on public.transactions;
create policy "Users can add their own transactions"
  on public.transactions
  for insert
  to authenticated
  with check ((select auth.uid()) = user_id);

drop policy if exists "Users can delete their own transactions" on public.transactions;
create policy "Users can delete their own transactions"
  on public.transactions
  for delete
  to authenticated
  using ((select auth.uid()) = user_id);

-- Monthly budgets per category
create table if not exists public.monthly_budgets (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  month date not null check (extract(day from month) = 1),
  category text not null check (char_length(category) between 1 and 50),
  limit_amount numeric(12,2) not null check (limit_amount > 0),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (user_id, month, category)
);

alter table public.monthly_budgets enable row level security;
revoke all on table public.monthly_budgets from anon, authenticated;
grant select, insert, update, delete on table public.monthly_budgets to authenticated;

drop policy if exists "Users can view their own budgets" on public.monthly_budgets;
create policy "Users can view their own budgets"
  on public.monthly_budgets
  for select
  to authenticated
  using ((select auth.uid()) = user_id);

drop policy if exists "Users can add their own budgets" on public.monthly_budgets;
create policy "Users can add their own budgets"
  on public.monthly_budgets
  for insert
  to authenticated
  with check ((select auth.uid()) = user_id);

drop policy if exists "Users can update their own budgets" on public.monthly_budgets;
create policy "Users can update their own budgets"
  on public.monthly_budgets
  for update
  to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

drop policy if exists "Users can delete their own budgets" on public.monthly_budgets;
create policy "Users can delete their own budgets"
  on public.monthly_budgets
  for delete
  to authenticated
  using ((select auth.uid()) = user_id);

-- Aggregated monthly income & spending view by category
-- Uses security_invoker so RLS on public.transactions is always enforced.
create or replace view public.monthly_category_totals
with (security_invoker = true) as
select
  user_id,
  date_trunc('month', date::timestamp)::date as month,
  type,
  category,
  sum(amount) as total_amount,
  count(*)::bigint as transaction_count
from public.transactions
group by user_id, date_trunc('month', date::timestamp)::date, type, category;

revoke all on public.monthly_category_totals from anon, authenticated;
grant select on public.monthly_category_totals to authenticated;
