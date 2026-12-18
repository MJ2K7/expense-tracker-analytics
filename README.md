# Savingwise — Personal Finance & Expense Analytics

A responsive expense analytics dashboard with email/password accounts and private cloud-saved transactions.

## Features
- Email sign-up, login, and logout through Supabase Auth.
- User-specific transaction records stored in Supabase Postgres with Row Level Security.
- Income and expense tracking, category breakdowns, six-month cash-flow chart.
- Search/filter transactions and CSV export.
- Responsive layout and Indian Rupee formatting.

## Setup

Requirements: Node.js 18+ and npm.

1. Create a free project at [Supabase](https://supabase.com/).
2. In the Supabase SQL Editor, run the contents of `supabase/schema.sql`.
3. In Supabase Authentication settings, configure your site's Site URL and allowed redirect URLs after deployment.
4. Copy your Project URL and publishable key from Project Settings → API Keys.
5. Create a local `.env` file using `.env.example` and fill in those two values.

```bash
npm install
npm run dev
```

## Environment variables

- `VITE_SUPABASE_URL`
- `VITE_SUPABASE_PUBLISHABLE_KEY`

Never put a Supabase service-role key in frontend code. The publishable key is designed for browser use when Row Level Security is enabled.

## Deploy to Vercel

Import this GitHub repository into Vercel, set the two environment variables above for Production (and Preview if desired), then deploy. Vercel will assign a public `.vercel.app` address. A purchased custom domain can be connected later in Vercel → Project Settings → Domains.

## Data and privacy

Transactions are stored in the Supabase database and protected by row-level security policies so signed-in users can access only their own rows. Email confirmation may be required depending on your Supabase Auth settings. Savingwise does not connect to banks or process payments.

## Tech stack

React 18, TypeScript, Vite, Supabase Auth + Postgres, Recharts, Lucide React, CSS.
