import { useCallback, useEffect, useState } from 'react';
import { Link, useLocation, useSearchParams } from 'react-router-dom';
import { AlertTriangle, UploadCloud, X } from 'lucide-react';
import { CLOUD_NAMES, formatters } from '../lib';
import { Segmented } from '../ui';
import Overview from '../pages/Overview';
import Explorer from '../pages/Explorer';
import BillHistory from '../pages/History';
import Actions from '../pages/Actions';
import Upload from '../pages/Upload';
import Reports from '../pages/Reports';

const pages = { '/': Overview, '/explorer': Explorer, '/history': BillHistory, '/actions': Actions, '/reports': Reports };
const FILTERS = [['project', 'Account / project'], ['service', 'Service'], ['team', 'Team'], ['region', 'Region']];

export default function Workspace({ user, health }) {
  const { pathname } = useLocation();
  const [params, setParams] = useSearchParams();
  const budgetKey = 'cloudpulse-budget-' + user.username + '-' + (params.get('provider') || 'all');
  const [budgets, setBudgets] = useState({});
  const budget = budgets[budgetKey] ?? localStorage.getItem(budgetKey) ?? '';
  const query = new URLSearchParams(params);
  if (+budget > 0) query.set('budget', budget);
  const request = query.toString();
  const [state, setState] = useState({});
  const [revision, setRevision] = useState(0);
  const reload = useCallback(() => setRevision(n => n + 1), []);

  useEffect(() => {
    if (pathname === '/upload') return;
    const controller = new AbortController();
    fetch('/api/dashboard?' + request, { signal: controller.signal }).then(async res => {
      if (res.status === 401) return window.location.reload();
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Unable to load costs.');
      setState({ data });
    }).catch(err => { if (err.name !== 'AbortError') setState({ error: err.message }); });
    return () => controller.abort();
  }, [request, revision, pathname]);

  function set(key, value) {
    const next = new URLSearchParams(params);
    if (key === 'provider') FILTERS.forEach(([k]) => next.delete(k));
    if (value) next.set(key, value); else next.delete(key);
    setParams(next);
  }

  if (pathname === '/upload') return <Upload health={health} />;
  if (state.error) return <div role="alert" className="notice">{state.error} <button className="btn btn-secondary" onClick={() => { setParams({}); setState({}); reload(); }}>Reset and retry</button></div>;
  const { data } = state;
  if (!data) return <p className="muted">Loading costs…</p>;
  if (!data.months.length) return <div className="panel-card welcome">
    <UploadCloud size={36} />
    <h2>Upload your first bill</h2>
    <p>{user.role === 'owner' ? 'Drop in the monthly files from your cloud console. Add several months to see trends.' : 'No costs are assigned to you yet. Ask the workspace owner.'}</p>
    {user.role === 'owner' && <Link className="btn btn-primary" to="/upload">Upload bills</Link>}
  </div>;

  const active = Object.entries(data.filters);
  const Page = pages[pathname];
  const fmt = formatters(data.currency);
  const setBudget = value => { setBudgets({ ...budgets, [budgetKey]: value }); localStorage.setItem(budgetKey, value); };

  return <>
    <div className="toolbar">
      {health.providers.length > 1 && <Segmented label="Cloud" value={params.get('provider') || ''} onChange={v => set('provider', v)}
        options={[['', 'All clouds'], ...health.providers.map(p => [p, CLOUD_NAMES[p]])]} />}
      {!data.empty && FILTERS.filter(([k]) => data.options[k].length > 1).map(([k, name]) =>
        <select key={k} aria-label={name} value={params.get(k) || ''} onChange={e => set(k, e.target.value)}>
          <option value="">{name}: All</option>
          {data.options[k].map(v => <option key={v}>{v}</option>)}
        </select>)}
      <span className="grow" />
      <select aria-label="Report month" value={data.end || ''} onChange={e => set('end', e.target.value)}>
        {[...data.months].reverse().map(m => <option key={m} value={m}>Month: {m}</option>)}
      </select>
      <Segmented label="History window" value={data.window} onChange={v => set('window', v)} options={[[3, '3M'], [6, '6M'], [12, '12M']]} />
    </div>
    {active.length > 0 && <div className="chips">{active.map(([k, v]) =>
      <button key={k} onClick={() => set(k, '')}>{k}: {v} <X size={12} /></button>)}</div>}
    {data.warnings?.map(w => <p key={w} className="notice"><AlertTriangle size={15} />{w}</p>)}
    {data.empty ? <div className="panel-card">No costs match these filters.</div> :
      <Page data={data} {...fmt} set={set} user={user} query={request} reload={reload} budget={budget} setBudget={setBudget} />}
  </>;
}
