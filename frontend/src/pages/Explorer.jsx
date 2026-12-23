import { useState } from 'react';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { signed } from '../lib';
import { Bars, Delta, Panel } from '../ui';

export default function Explorer({ data, money, compact, set }) {
  const [search, setSearch] = useState('');
  const [sort, setSort] = useState('latest');
  const rows = data.services.filter(s => s.name.toLowerCase().includes(search.toLowerCase()))
    .sort((a, b) => (b[sort] ?? 0) - (a[sort] ?? 0));
  return <div className="stack">
    <div className="thirds">
      <Panel title="Accounts and projects" hint={data.end_label}><Bars rows={data.projects} money={money} onPick={v => set('project', v)} /></Panel>
      <Panel title="Teams" hint="From cost tags and labels"><Bars rows={data.teams} money={money} color="#a78bfa" onPick={v => set('team', v)} /></Panel>
      <Panel title="Service families" hint="Grouped by service name"><Bars rows={data.families} money={money} color="#2fbf9f" /></Panel>
    </div>
    {data.has_daily && <Panel title="Daily spend" hint="Only for files that contain usage dates">
      <div style={{ height: 220 }}><ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data.daily} margin={{ left: -6, right: 8 }}>
          <CartesianGrid stroke="var(--line)" vertical={false} />
          <XAxis dataKey="day" stroke="var(--muted)" fontSize={11} tickLine={false} axisLine={false} minTickGap={40} />
          <YAxis stroke="var(--muted)" fontSize={11} tickLine={false} axisLine={false} tickFormatter={compact} />
          <Tooltip contentStyle={{ background: 'var(--card)', border: '1px solid var(--line)', borderRadius: 8, fontSize: 12 }} formatter={v => [money(v), 'Spend']} />
          <Area dataKey="value" stroke="#5b8def" fill="#5b8def" fillOpacity={0.15} strokeWidth={2} isAnimationActive={false} />
        </AreaChart>
      </ResponsiveContainer></div>
    </Panel>}
    <Panel title="Services" hint="Select a service to filter every page" actions={<div className="row">
      <input className="form-control small" placeholder="Search services" aria-label="Search services" value={search} onChange={e => setSearch(e.target.value)} />
      <select aria-label="Sort" value={sort} onChange={e => setSort(e.target.value)}>
        <option value="latest">Highest this month</option><option value="change">Biggest increase</option><option value="total">Highest in period</option>
      </select></div>}>
      <div className="table-wrap tall"><table><thead><tr><th>Service</th><th>Family</th><th>Previous</th><th>{data.end_label}</th><th>Change</th><th>Period total</th><th>Share</th></tr></thead>
        <tbody>{rows.map(s => <tr key={s.name}>
          <td><button className="link" onClick={() => set('service', s.name)}>{s.name}</button></td><td>{s.family}</td>
          <td>{money(s.previous)}</td><td><b>{money(s.latest)}</b></td>
          <td>{s.change == null ? '—' : <><Delta value={s.change} pct={s.change_pct} /> {signed(s.change, money)}</>}</td>
          <td>{money(s.total)}</td><td>{s.share}%</td>
        </tr>)}</tbody></table></div>
    </Panel>
  </div>;
}
