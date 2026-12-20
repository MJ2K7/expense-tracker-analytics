import { useEffect, useId, useState } from 'react'
import { ArrowDownLeft, ArrowUpRight, ChartPie, Wallet, ChartNoAxesCombined } from 'lucide-react'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis, PieChart, Pie, Cell } from 'recharts'
import { money, summary } from './finance'

type Summary = ReturnType<typeof summary>

function Spark({ values }: { values: number[] }) {
  const key = useId().replace(/:/g,'')
  const low = Math.min(...values), range = Math.max(...values) - low
  const points = values.map((n,i) => [i*10, range ? 42 - 36*(n-low)/range : 24])
  let line = 'M'+ points[0].join(' ')
  for (let i=1; i<points.length; i++) {
    const [x,y] = points[i]
    line += ' C'+[x-6,points[i-1][1],x-4,y,x,y].join(' ')
  }
  return <svg className="spark" viewBox="0 0 114 54" aria-hidden="true">
    <defs><linearGradient id={key} x2="0" y2="1">
      <stop stopColor="currentColor" stopOpacity=".38"/><stop offset="1" stopColor="currentColor" stopOpacity="0"/>
    </linearGradient></defs>
    <path fill={'url(#'+key+')'} d={line+' V54 H0 Z'} />
    <path className="trace" pathLength="1" d={line} fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round"/>
  </svg>
}

function useMotion() {
  const [motion,setMotion] = useState(!matchMedia('(prefers-reduced-motion: reduce)').matches)
  useEffect(() => {
    const mq = matchMedia('(prefers-reduced-motion: reduce)')
    function update() { setMotion(!mq.matches) }
    mq.addEventListener('change', update)
    return () => mq.removeEventListener('change', update)
  },[])
  return motion
}

export default function Insights({data, preview=false}:{data:Summary; preview?:boolean}) {
  const [months,setMonths] = useState(6)
  const motion = useMotion()
  const {trend,breakdown,Income,Balance,Expenses} = data
  const id = useId().replace(/:/g,'')
  const series = trend.slice(-months)
  const stats = [
    { key:'Balance', name:'Total balance', icon:Wallet, tone:'purple' },
    { key:'Income', name:'Total income', icon:ArrowDownLeft, tone:'mint' },
    { key:'Expenses', name:'Total expenses', icon:ArrowUpRight, tone:'rose' }
  ] as const
  const rate = Income ? Math.round(Balance/Income*100) : null
  const lines = [{key:'Income', color:'#49e2b0'}, {key:'Expenses', color:'#ff799c'}] as const

  return <div className="insights">
    <div className="stats">
      {stats.map(({key,name,icon:Icon,tone}) => <section className={'stat '+tone} key={key}>
        <div className="stat-name"><span><Icon size={19}/></span>{name}</div>
        <div className="stat-body">
          <strong key={data[key]}>{money(data[key])}</strong>
          <Spark values={trend.map(row=>row[key])}/>
        </div>
      </section>)}
    </div>
    <div className="analytics">
      <section className="chart-panel">
        <div className="row">
          <h2>Cash flow</h2>
          <div className="tabs" aria-label="Months shown">
            {[3,6,12].map(n => <button key={n} aria-pressed={n===months} onClick={()=>setMonths(n)}>{n}M</button>)}
          </div>
        </div>
        <div className="legend">{lines.map(l=><span key={l.key}><i style={{background:l.color}}/>{l.key}</span>)}</div>
        {series.some(row=>row.Income || row.Expenses) ? <div className="chart">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={series} margin={{top:10,right:16,bottom:0,left:0}}>
              <defs>{lines.map(l=><linearGradient key={l.key} id={id+l.key} x2="0" y2="1">
                <stop stopColor={l.color} stopOpacity={.32}/><stop offset="1" stopColor={l.color} stopOpacity={0}/>
              </linearGradient>)}</defs>
              <CartesianGrid vertical={false} stroke="#ffffff14" strokeDasharray="4 5"/>
              <XAxis dataKey="month" axisLine={false} tickLine={false} minTickGap={12} tickMargin={9} stroke="#a69fbc" fontSize={11}/>
              <YAxis width={43} axisLine={false} tickLine={false} stroke="#a69fbc" fontSize={11}
                tickFormatter={v=>Intl.NumberFormat('en-IN',{notation:'compact'}).format(v)}/>
              <Tooltip cursor={{stroke:'#8a80a4'}} formatter={v=>money(Number(v))}
                contentStyle={{background:'#1d1933',border:'1px solid #423959',borderRadius:12,fontSize:13}}/>
              {lines.map(l=><Area key={l.key} type="monotone" dataKey={l.key} stroke={l.color} strokeWidth={2.6}
                fill={'url(#'+id+l.key+')'} isAnimationActive={motion} animationDuration={850}/>)}
            </AreaChart>
          </ResponsiveContainer>
        </div> : <div className="empty"><ChartNoAxesCombined/>No entries in these {months} months.</div>}
      </section>
      <section className="chart-panel">
        <div className="row"><h2>Spending breakdown</h2>{preview && <span className="demo-label">Sample data</span>}</div>
        {breakdown.length ? <div className="distribution">
          <div className="donut">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={breakdown} dataKey="value" nameKey="name" innerRadius="70%" outerRadius="96%" startAngle={90}
                  endAngle={-270} cornerRadius={5} stroke="none" paddingAngle={3} isAnimationActive={motion} animationDuration={750}>
                  {breakdown.map(item=><Cell key={item.name} fill={item.color}/>)}
                </Pie>
                <Tooltip formatter={v=>money(Number(v))} contentStyle={{background:'#201b34',border:'1px solid #423959',borderRadius:12,fontSize:12}} itemStyle={{color:'#fff'}}/>
              </PieChart>
            </ResponsiveContainer>
            <div className="donut-center"><strong style={rate !== null && rate <= -100 ? {fontSize:'14px'} : undefined}>{rate === null ? '—' : rate < -999 ? '<−999%' : rate+'%'}</strong>Savings rate</div>
          </div>
          <div className="categories">{breakdown.map(item=><div className="row" key={item.name}>
            <span><i style={{background:item.color}}/>{item.name}</span><b>{money(item.value)}</b>
          </div>)}</div>
        </div> : <div className="empty"><ChartPie/>Add an expense to see your categories.</div>}
        {!Expenses && !!Income && <p className="saved">Savings rate 100%</p>}
      </section>
    </div>
  </div>
}