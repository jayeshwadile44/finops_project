import { Bar, BarChart, Cell, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { signed } from '../lib';
import { Delta, Panel } from '../ui';
import TrendChart from '../components/TrendChart';

export default function BillHistory({ data, money, compact, set }) {
  const high = Math.max(0.01, ...data.services.flatMap(s => s.values.map(v => v || 0)));
  const months = data.series.map((s, i) => {
    const before = i ? data.series[i - 1].total : null;
    const change = s.total == null || before == null ? null : s.total - before;
    return { ...s, change, pct: change != null && before > 0 ? change / before * 100 : null };
  });
  return <div className="stack">
    <div className="month-cards">{months.map(m => <button key={m.month} disabled={m.missing} aria-pressed={m.month === data.end} onClick={() => set('end', m.month)}>
      <span>{m.label}</span><strong>{m.missing ? 'No bill' : money(m.total)}</strong>
      {m.missing ? <small>Upload to fill the gap</small> : <Delta value={m.change} pct={m.pct} />}
    </button>)}</div>
    <div className="split">
      <Panel title="Bill trend"><TrendChart data={data} money={money} compact={compact} /></Panel>
      <Panel title="Month-on-month change" hint="Green is a saving, orange is an increase">
        <div style={{ height: 300 }}><ResponsiveContainer width="100%" height="100%">
          <BarChart data={months} margin={{ left: -6, right: 8 }}>
            <XAxis dataKey="label" stroke="var(--muted)" fontSize={11} tickLine={false} axisLine={false} />
            <YAxis stroke="var(--muted)" fontSize={11} tickLine={false} axisLine={false} tickFormatter={compact} />
            <ReferenceLine y={0} stroke="var(--muted)" />
            <Tooltip cursor={{ fill: 'var(--hover)' }} contentStyle={{ background: 'var(--card)', border: '1px solid var(--line)', borderRadius: 8, fontSize: 12 }} formatter={v => [signed(v, money), 'Change']} />
            <Bar dataKey="change" isAnimationActive={false} maxBarSize={44}>{months.map(m => <Cell key={m.month} fill={m.change > 0 ? '#f08a4b' : '#2fbf9f'} />)}</Bar>
          </BarChart>
        </ResponsiveContainer></div>
      </Panel>
    </div>
    <Panel title="Cost heatmap" hint="Darker cells cost more. Spot growth by reading across a row.">
      <div className="table-wrap tall"><table className="heat"><thead><tr><th>Service</th>{data.series.map(s => <th key={s.month}>{s.label}</th>)}<th>Total</th></tr></thead>
        <tbody>{[...data.services].sort((a, b) => b.total - a.total).map(s => <tr key={s.name}>
          <td><button className="link" onClick={() => set('service', s.name)}>{s.name}</button></td>
          {s.values.map((v, i) => <td key={data.period[i]} style={v > 0 ? { background: `color-mix(in srgb, var(--accent) ${Math.round(6 + v / high * 55)}%, transparent)` } : undefined}>{v == null ? '·' : money(v)}</td>)}
          <td><b>{money(s.total)}</b></td>
        </tr>)}</tbody></table></div>
    </Panel>
  </div>;
}
