import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { ArrowRight, UploadCloud } from 'lucide-react';
import useReportData from '../../hooks/useReportData';

const money = (value, currency = 'USD') =>
  new Intl.NumberFormat(currency === 'INR' ? 'en-IN' : 'en-US', {style: 'currency', currency}).format(value);
const colors = ['#528bff', '#16c6c9', '#a38bff', '#e9ac50', '#eb719f'];

export default function Overview({user,reports, selectedMonth, onChangeMonth}) {
  const {data, loading, error} = useReportData(selectedMonth);
  const [history, setHistory] = useState([]);
  const [limit, setLimit] = useState(() => localStorage.getItem('monthly-budget-'+user.username) || '');
  useEffect(() => {
    const controller = new AbortController();
    fetch('/api/history', {signal: controller.signal})
      .then(res => res.json()).then(result => setHistory(result.history || []))
      .catch(err => { if (err.name !== 'AbortError') setHistory([]); });
    return () => controller.abort();
  }, [reports]);
  if (!reports.length) return <section className="glass-panel p-10 text-center space-y-5">
    <h2 className="text-xl font-semibold">Start with an AWS statement</h2>
    <p>Upload a monthly statement to review service costs and export a management report.</p>
    {user.role==='owner'?<Link className="btn btn-primary" to="/upload"><UploadCloud size={18}/> Upload Bill</Link>:<p>Ask your owner for access.</p>}
  </section>;
  if (loading || !data) return <p>{error || 'Loading statement…'}</p>;

  const {billing_summary: bill, top_services: services, recommendations} = data;
  const series = history.filter(item => item.month <= selectedMonth).slice(-12);
  const previous = series.at(-2);
  const delta = previous && bill.total_usd - previous.total_usd;
  const cards = [
    ['Monthly spend', money(bill.total_usd), 'USD · including GST'],
    [user.role==='owner'?'Invoice equivalent':'Estimated INR', money(bill.total_inr, 'INR'), 'INR per USD · ' + bill.currency_conversion_rate],
    ['Change', previous ? (delta > 0 ? '+' : '') + money(delta) : '—', previous ? 'Since ' + previous.month : 'First statement'],
    ['Paid services', services.length, data.zero_cost_services.length + ' with zero spend'],
  ];
  const top = recommendations[0];
  return <div className="space-y-5">
    <div className="flex flex-wrap gap-3 items-center justify-between">
      <div><h2 className="text-2xl font-bold tracking-tight">AWS spending</h2>
        <p className="text-sm text-finops-textMuted mt-1">{user.role==='owner'?'Account '+bill.account_number:'Assigned services only'}</p></div>
      <select aria-label="Billing period" className="form-control w-auto" value={selectedMonth} onChange={e => onChangeMonth(e.target.value)}>
        {reports.map(m => <option key={m}>{m}</option>)}
      </select>
    </div>
    <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
      {cards.map(([label, value, detail]) => <div key={label} className="glass-panel p-5">
        <p className="heading-sub">{label}</p><div className="text-2xl font-bold tabular-nums">{value}</div>
        <p className="text-sm text-finops-textMuted mt-2">{detail}</p>
      </div>)}
    </div>
    <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
      <section className="glass-panel p-5 min-w-0">
        <h3 className="font-semibold mb-5">Monthly trend · USD</h3>
        <div className="h-60">
          {series.length ? <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={series} margin={{left: -8, right: 24, top: 10}}>
              <defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#528bff" stopOpacity=".48"/><stop offset="100%" stopColor="#528bff" stopOpacity=".02"/></linearGradient></defs>
              <CartesianGrid vertical={false} stroke="rgb(var(--color-border))" strokeDasharray="4 5"/>
              <XAxis dataKey="month" tickLine={false} axisLine={false} fontSize={12} stroke="rgb(var(--color-text-muted))"/>
              <YAxis tickFormatter={v => '$' + v} tickLine={false} axisLine={false} fontSize={12} stroke="rgb(var(--color-text-muted))"/>
              <Tooltip formatter={v => [money(v),'Spend']} contentStyle={{background:'rgb(var(--color-card))',borderRadius:10}}/>
              <Area type="linear" dataKey="total_usd" stroke="#528bff" strokeWidth={3} fill="url(#fill)" dot={{r:5,fill:'#528bff'}}/>
            </AreaChart>
          </ResponsiveContainer> : <p>History unavailable</p>}
        </div>
      </section>
      <section className="glass-panel p-5">
        <div className="flex justify-between mb-5"><h3 className="font-semibold">Top services</h3><Link to="/analysis" className="text-finops-accent text-sm">View all</Link></div>
        {services.length === 0 && <p>No paid services this month.</p>}
        {services.slice(0,5).map((item,i) => <div key={item.service_name} className="mb-4">
          <div className="flex justify-between gap-2 text-sm mb-1.5"><span>{item.service_name}</span><strong>{money(item.total_usd)}</strong></div>
          <div className="h-1.5 rounded-full bg-finops-border"><div className="h-full rounded-full" style={{background:colors[i],width:item.percentage_of_total+'%'}} /></div>
        </div>)}
      </section>
      <section className="glass-panel p-5 space-y-3">
        <label className="flex justify-between items-center gap-3 font-semibold">Monthly budget · USD
          <input className="form-control w-32" type="number" min="0" step="0.01" placeholder="Set limit" value={limit} onChange={e => {
            setLimit(e.target.value);
            localStorage.setItem('monthly-budget-'+user.username, e.target.value);
          }}/></label>
        {Number(limit)>0 && <p className={bill.total_usd>limit ? 'text-finops-danger' : 'text-finops-success'}>
          {money(Math.abs(limit-bill.total_usd))} {bill.total_usd>limit ? 'over budget' : 'remaining'}
        </p>}
        {data.month_over_month_observations.map(obs => <p key={obs} className="text-sm text-finops-textMuted">{obs}</p>)}
      </section>
      {top && <section className="glass-panel p-5 space-y-3">
        <p className="heading-sub">Suggested review</p>
        <h3 className="font-semibold">{top.title}</h3><p className="text-sm">{top.action_items[0]}</p>
        <Link className="text-finops-accent text-sm inline-flex items-center gap-2" to="/recommendations">Review recommendations <ArrowRight size={16}/></Link>
      </section>}
    </div>
  </div>;
}
