export type Tx = {
  id: string
  title: string
  category: string
  date: string
  amount: number
  type: 'expense' | 'income'
}
export const categories = ['Food & Dining', 'Transport', 'Shopping', 'Housing', 'Bills', 'Health', 'Education', 'Entertainment', 'Other']
export const colors = ['#a68bff', '#62bcff', '#ff80b8', '#ffaf61', '#47e4b4', '#fb737f', '#81dcff', '#d99bff', '#8e94b6']
export const periods = ['This month', 'Last month', 'All time'] as const
export type Period = typeof periods[number]
export const money = (amount: number) => new Intl.NumberFormat('en-IN', {
  style: 'currency', currency: 'INR', minimumFractionDigits: 0, maximumFractionDigits: 2
}).format(amount)

const pad = (v: number) => String(v).padStart(2, '0')
export function localDate(d = new Date()) {
  return [d.getFullYear(), pad(d.getMonth()+1), pad(d.getDate())].join('-')
}
export function monthStart(offset: number, now = new Date()) {
  return new Date(now.getFullYear(), now.getMonth()+offset, 1)
}

function totals(rows: Tx[]) {
  // Sum in paise so a series of decimal entries adds up exactly.
  let incoming = 0, outgoing = 0
  for (const row of rows) {
    const paise = Math.round(row.amount * 100)
    if (row.type === 'income') incoming += paise
    else outgoing += paise
  }
  return { Income: incoming/100, Expenses: outgoing/100, Balance: (incoming-outgoing)/100 }
}

export function summary(rows: Tx[], period: Period, now = new Date()) {
  const end = period === 'Last month' ? -1 : 0
  const inMonth = (date: Date) => {
    const key = localDate(date).slice(0, 7)
    return rows.filter(t => t.date.startsWith(key))
  }
  const list = period === 'All time' ? rows : inMonth(monthStart(end,now))
  const trend = Array.from({length:12}, (_, i) => {
    const date = monthStart(i-11+end, now)
    return { month: date.toLocaleDateString('en-IN', {month:'short'}), ...totals(inMonth(date)) }
  })
  const breakdown = Array.from(new Set(list.filter(t => t.type === 'expense').map(t => t.category)))
    .map(name => ({
      name, value: totals(list.filter(t => t.category === name)).Expenses,
      color: colors[categories.indexOf(name)] || colors[8]
    })).sort((a,b) => b.value - a.value)
  return { list, trend, breakdown, ...totals(list) }
}

// The preview and demo use only synthetic records. No entries leave the browser.
export function samples(now = new Date()): Tx[] {
  const history = [[30000,18200],[33600,16300],[31200,18600],[41800,22900],[36000,19200],[45200,23100],
    [39000,25800],[52500,28700],[48000,22800],[58900,27400],[55100,30700],[68500,23650]]
  return history.flatMap(([income,expense],i) => {
    const entries: [string, string, number][] = [
      ['Salary','Income',income],
      ['Apartment rent','Housing', Math.round(expense*.35)],
      ['Weekly groceries','Food & Dining',Math.round(expense*.22)],
      ['Metro pass','Transport',Math.round(expense*.12)],
      ['New headphones','Shopping',Math.round(expense*.15)],
      ['Electricity','Bills',Math.round(expense*.1)]
    ]
    entries.push(['Cafe lunch','Food & Dining',expense - entries.slice(1).reduce((s,r) => s+r[2],0)])
    return entries.map(([title, category, amount],j): Tx => {
      const date = monthStart(i-11,now)
      date.setDate(Math.min(i === 11 ? now.getDate() : 28, 1+j*3))
      return {id: 'sample-'+i+'-'+j, date:localDate(date), title, category, amount, type:j === 0 ? 'income' : 'expense'}
    })
  }).reverse()
}

export function exportRows(rows: Tx[]) {
  const table = [['Title','Category','Date','Type','Amount'],...rows.map(t => [t.title,t.category,t.date,t.type,String(t.amount)])]
  const csv = table.map(row => row.map(value => {
    const safe = /^[\s]*[=+@-]/.test(value) ? "'"+value : value
    return '"' + safe.replace(/"/g,'""') + '"'
  }).join(',')).join('\r\n')
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob(['\uFEFF',csv], {type:'text/csv;charset=utf-8'}))
  link.download = 'savingwise-transactions.csv'
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}