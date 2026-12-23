import { Bar, CartesianGrid, ComposedChart, Legend, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { PALETTE } from '../lib';

function stacked(data, limit = 6) {
  const top = [...data.services].sort((a, b) => b.total - a.total).slice(0, limit).map(s => s.name);
  const rows = data.series.map((s, i) => {
    const row = { label: s.label, month: s.month };
    top.forEach(n => { row[n] = s.missing ? null : s.services[n] || 0; });
    if (data.services.length > limit) row.Other = s.missing ? null
      : data.services.filter(x => !top.includes(x.name)).reduce((sum, x) => sum + (x.values[i] || 0), 0);
    if (data.kpis.budget) row.Budget = data.kpis.budget;
    return row;
  });
  return { rows, keys: data.services.length > limit ? [...top, 'Other'] : top };
}

export default function TrendChart({ data, money, compact, height = 300 }) {
  const { rows, keys } = stacked(data);
  return <div style={{ height }}><ResponsiveContainer width="100%" height="100%">
    <ComposedChart data={rows} margin={{ top: 8, right: 8, left: -6, bottom: 0 }}>
      <CartesianGrid stroke="var(--line)" vertical={false} />
      <XAxis dataKey="label" stroke="var(--muted)" fontSize={11} tickLine={false} axisLine={false} />
      <YAxis stroke="var(--muted)" fontSize={11} tickLine={false} axisLine={false} tickFormatter={compact} />
      <Tooltip contentStyle={{ background: 'var(--card)', border: '1px solid var(--line)', borderRadius: 8, fontSize: 12 }}
        cursor={{ fill: 'var(--hover)' }} formatter={v => money(v)} />
      <Legend wrapperStyle={{ fontSize: 11 }} iconType="circle" iconSize={8} />
      {keys.map((k, i) => <Bar key={k} dataKey={k} stackId="s" fill={PALETTE[i % PALETTE.length]} maxBarSize={52} isAnimationActive={false} />)}
      {data.kpis.budget > 0 && <Line dataKey="Budget" stroke="#ef4444" strokeDasharray="6 4" dot={false} isAnimationActive={false} />}
    </ComposedChart>
  </ResponsiveContainer></div>;
}
