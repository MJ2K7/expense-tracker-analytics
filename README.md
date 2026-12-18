# Pennywise — Expense Tracker Analytics

A responsive personal-finance dashboard built with **React, TypeScript, Vite and Recharts**. Track income and expenses, understand category-wise spending, and export your transaction history.

## Features

- Overview cards for balance, income, expenses and saving rate.
- Six-month cash-flow chart and category spending donut chart.
- Add income and expense transactions with date, amount and category.
- Search and filter transaction history; remove entries.
- Export transaction records as CSV.
- Browser local storage persistence — no account or backend required.
- Responsive layout for desktop, tablet and mobile.
- Indian Rupee (INR) formatting.

## Run locally

Requirements: Node.js 18 or newer and npm.

```bash
git clone https://github.com/MJ2K7/expense-tracker-analytics.git
cd expense-tracker-analytics
npm install
npm run dev
```

Open the local URL printed by Vite. To create a production build:

```bash
npm run build
npm run preview
```

## Data and privacy

Transactions are stored in the browser's `localStorage` on the device where the app is used. Clearing browser site data removes those records. CSV export creates a local download. This starter version does not connect to a bank, sync across devices, or provide cloud backup.

## Tech stack

- React 18 + TypeScript
- Vite
- Recharts
- Lucide React
- CSS and browser localStorage

## Project structure

```
src/
  App.tsx       Dashboard, charts, transaction flows
  main.tsx      React entry point
  styles.css    Responsive application styling
index.html
vite.config.ts
tsconfig.json
package.json
```

## Notes

The dashboard includes sample December 2026 transactions on first launch to demonstrate the charts. Add, edit by deleting and re-adding, or delete your own records as needed. The sample data is only a local demo and is not connected to any real financial account.
