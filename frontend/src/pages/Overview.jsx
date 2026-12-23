import { Link, useLocation } from 'react-router-dom';
import { Cell, Pie, PieChart, ResponsiveContainer } from 'recharts';
import TrendChart from '../components/TrendChart';
import { CLOUDS, CLOUD_NAMES, PALETTE, signed } from '../lib';
import { Badge, Bars, Delta, Panel, Stat } from '../ui';

export default function Overview({ data, money, compact, set, budget, setBudget }) {
  const { search } = useLocation();
  const k = data.kpis;
  const spark = data.series.map(s => ({ v: s.total }));
  const mix = data.services.filter(s => s.latest > 0);
  const slices = mix.slice(0, 6).map(s => ({ name: s.name, value: s.latest }));
  if (mix.length > 6) slices.push({ name: 'Other', value: mix.slice(6).reduce((n, s) => n + s.latest, 0) });
  const used = k.budget ? k.latest / k.budget * 100 : 0;
  const top = data.actions.filter(a => a.status !== 'Dismissed' && a.status !== 'Done').slice(0, 4);

  return <div className="stack">
    <div className="stats">
      <Stat label={'Spend · ' + data.end_label} value={money(k.latest)} tone="#5b8def" spark={spark}
        foot={<><Delta value={k.change} pct={k.change_pct} /> {k.change != null && signed(k.change, money)}</>} />
      <Stat label={`Last ${k.months} month${k.months > 1 ? 's' : ''}`} value={money(k.total)} tone="#a78bfa" spark={spark} foot={'Average ' + money(k.average)} />
      <Stat label="Next month estimate" value={k.forecast == null ? '—' : money(k.forecast)} tone="#f2a93b"
        foot={k.forecast == null ? 'Needs 3 complete months' : 'Straight-line trend'} />
      <Stat label="Savings to investigate" value={data.actions.length ? money(k.save_high) : '—'} tone="#2fbf9f"
        foot={data.actions.length ? 'Upper estimate per month' : 'Analyst access required'} />
    </div>

    <div className="split">
      <Panel title="Monthly bill by service" hint="Stacked net cost for each uploaded month">
        <TrendChart data={data} money={money} compact={compact} />
      </Panel>
      <Panel title="Service share" hint={data.end_label}>
        <div className="donut">
          <ResponsiveContainer width="100%" height={190}><PieChart>
            <Pie data={slices} dataKey="value" innerRadius={62} outerRadius={88} paddingAngle={2} stroke="none" isAnimationActive={false}>
              {slices.map((s, i) => <Cell key={s.name} fill={PALETTE[i]} />)}
            </Pie>
          </PieChart></ResponsiveContainer>
          <div><strong>{mix.length}</strong><span>services</span></div>
        </div>
        <div className="legend">{slices.map((s, i) => <button key={s.name} disabled={s.name === 'Other'} onClick={() => set('service', s.name)}>
          <i style={{ background: PALETTE[i] }} /><span>{s.name}</span><b>{(s.value / Math.max(.01, k.latest) * 100).toFixed(1)}%</b>
        </button>)}</div>
      </Panel>
    </div>

    <div className="thirds">
      <Panel title="What changed" hint={data.insights[0]}>
        <ul className="findings">{data.insights.slice(1).map(t => <li key={t}>{t}</li>)}</ul>
        {data.anomalies.slice(0, 3).map(a => <button className="alert-row" key={a.service} onClick={() => set('service', a.service)}>
          <Badge level={a.severity} /><span>{a.text}</span><b>+{money(a.extra)}</b></button>)}
      </Panel>
      <Panel title="Budget" hint={'Monthly target in ' + data.currency}>
        <input className="form-control" type="number" min="0" placeholder="Enter a monthly budget" aria-label="Monthly budget"
          value={budget} onChange={e => setBudget(e.target.value)} />
        {k.budget > 0 ? <>
          <div className="gauge"><b style={{ width: Math.min(100, used) + '%', background: used > 100 ? '#ef4444' : used > 85 ? '#f2a93b' : '#2fbf9f' }} /></div>
          <p className="big">{used.toFixed(0)}% <small>used in {data.end_label}</small></p>
          <p className="muted">{money(Math.abs(k.budget - k.latest))} {k.latest > k.budget ? 'over budget' : 'remaining'}
            {k.forecast != null && k.forecast > k.budget && ' · next month is trending over'}</p>
        </> : <p className="muted">Set a target to see a budget line on the chart and in the management deck. Saved in this browser.</p>}
      </Panel>
      {data.clouds.length > 1 ? <Panel title="By cloud" hint={data.end_label}>
        <Bars money={money} onPick={v => set('provider', Object.keys(CLOUD_NAMES).find(p => CLOUD_NAMES[p] === v))}
          rows={data.clouds.map(c => ({ name: CLOUD_NAMES[c.name], value: c.value, color: CLOUDS[c.name] }))} />
      </Panel> : <Panel title="By account / project" hint={data.end_label}>
        <Bars rows={data.projects} money={money} onPick={v => set('project', v)} />
      </Panel>}
    </div>

    {top.length > 0 && <Panel title="Where to start" hint="Highest-value reviews for your technical team"
      actions={<Link className="btn btn-secondary" to={'/actions' + search}>Open action plan</Link>}>
      <div className="table-wrap"><table><thead><tr><th>Priority</th><th>Action</th><th>Service</th><th>Account / project</th><th>Possible saving / month</th></tr></thead>
        <tbody>{top.map(a => <tr key={a.item}><td><Badge level={a.priority} /></td><td>{a.title}</td><td>{a.service}</td><td>{a.project}</td>
          <td>{money(a.save_low)} – {money(a.save_high)}</td></tr>)}</tbody></table></div>
    </Panel>}
  </div>;
}
