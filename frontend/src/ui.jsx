import { ArrowDownRight, ArrowUpRight, Minus } from 'lucide-react';
import { Area, AreaChart, ResponsiveContainer } from 'recharts';

export function Panel({ title, hint, actions, children, className = '' }) {
  return <section className={'panel-card ' + className}>
    {(title || actions) && <header className="panel-head">
      <div><h2>{title}</h2>{hint && <p>{hint}</p>}</div>{actions}
    </header>}
    {children}
  </section>;
}

export function Delta({ pct, value, good = 'down' }) {
  if (value == null) return <span className="delta flat"><Minus size={13} /> No earlier month</span>;
  const up = value > 0;
  const tone = value === 0 ? 'flat' : (up === (good === 'up') ? 'good' : 'bad');
  const Icon = value === 0 ? Minus : up ? ArrowUpRight : ArrowDownRight;
  return <span className={'delta ' + tone}><Icon size={13} />{pct == null ? 'new' : Math.abs(pct).toFixed(1) + '%'}</span>;
}

export function Stat({ label, value, foot, tone, spark }) {
  return <section className="panel-card stat" style={{ '--tone': tone }}>
    <span className="stat-label">{label}</span>
    <strong>{value}</strong>
    <span className="stat-foot">{foot}</span>
    {spark && <div className="stat-spark"><ResponsiveContainer width="100%" height="100%">
      <AreaChart data={spark}><Area dataKey="v" stroke={tone} fill={tone} fillOpacity={0.12} strokeWidth={2} isAnimationActive={false} /></AreaChart>
    </ResponsiveContainer></div>}
  </section>;
}

export function Bars({ rows, money, color = 'var(--accent)', onPick, empty = 'Nothing to show' }) {
  const top = Math.max(0.01, ...rows.map(r => Math.abs(r.value)));
  if (!rows.length) return <p className="muted">{empty}</p>;
  return <div className="bars">{rows.slice(0, 8).map(r => <button key={r.name} type="button" onClick={() => onPick?.(r.name)} disabled={!onPick}>
    <span title={r.name}>{r.name}</span>
    <i><b style={{ width: Math.abs(r.value) / top * 100 + '%', background: r.color || color }} /></i>
    <em>{money(r.value)}</em>
  </button>)}</div>;
}

export function Segmented({ value, options, onChange, label }) {
  return <div className="segmented" role="group" aria-label={label}>
    {options.map(([v, text]) => <button type="button" key={v} aria-pressed={String(value) === String(v)} onClick={() => onChange(v)}>{text}</button>)}
  </div>;
}

export const Badge = ({ level }) => <span className={'pill ' + level.toLowerCase().replace(' ', '-')}>{level}</span>;
