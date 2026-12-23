import { useState } from 'react';
import { ChevronDown, Copy } from 'lucide-react';
import { Badge, Panel, Segmented, Stat } from '../ui';

const STATUSES = ['Open', 'Planned', 'In progress', 'Done', 'Dismissed'];

function Item({ action, money, query, reload }) {
  const [open, setOpen] = useState(false);
  const [draft, setDraft] = useState(action);
  const [message, setMessage] = useState('');
  const edit = fields => { setDraft({ ...draft, ...fields }); setMessage('Not saved yet'); };
  async function save() {
    const { item, status, target, assignee, due, note } = draft;
    const res = await fetch('/api/actions?' + query, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ item, status, target, assignee, due, note }),
    }).catch(() => null);
    if (!res?.ok) return setMessage('Could not save. Reload and try again.');
    setMessage('Saved');
    reload();
  }
  return <article className={'action ' + action.priority.toLowerCase()}>
    <button type="button" className="action-head" aria-expanded={open} onClick={() => setOpen(!open)}>
      <Badge level={action.priority} />
      <span><strong>{action.title}</strong><small>{action.provider} · {action.project} · {action.service}</small></span>
      <span className="action-num"><small>Monthly cost</small>{money(action.cost)}</span>
      <span className="action-num save"><small>Could save</small>{money(action.save_low)} – {money(action.save_high)}</span>
      <Badge level={action.status} />
      <ChevronDown size={16} className={open ? 'turn' : ''} />
    </button>
    {open && <div className="action-body">
      <div>
        <p><b>Issue.</b> {action.issue}</p>
        <p><b>Why it costs.</b> {action.why}</p>
        <b>How to reduce it</b>
        <ol>{action.steps.map(s => <li key={s}>{s}</li>)}</ol>
        <p><b>Verify.</b> {action.verify}</p>
        {action.command && <div className="command"><code>{action.command}</code>
          <button type="button" className="icon-btn" aria-label="Copy command" onClick={() => navigator.clipboard.writeText(action.command)}><Copy size={14} /></button></div>}
        <p className="muted">Effort: {action.effort} · Risk: {action.risk} · Suggested owner: {action.owner_role}</p>
      </div>
      <div className="action-form">
        <label>Status<select value={draft.status} onChange={e => edit({ status: e.target.value })}>{STATUSES.map(s => <option key={s}>{s}</option>)}</select></label>
        <label>Target reduction: {draft.target}% = {money(action.cost * draft.target / 100)}
          <input type="range" min="0" max="80" value={draft.target} onChange={e => edit({ target: +e.target.value })} /></label>
        <label>Assignee<input className="form-control" maxLength={80} value={draft.assignee} onChange={e => edit({ assignee: e.target.value })} /></label>
        <label>Due date<input className="form-control" type="date" value={draft.due} onChange={e => edit({ due: e.target.value })} /></label>
        <label>Notes<textarea className="form-control" maxLength={500} value={draft.note} onChange={e => edit({ note: e.target.value })} /></label>
        <div className="row"><button type="button" className="btn btn-primary" onClick={save}>Save</button><span role="status" className="muted">{message}</span></div>
      </div>
    </div>}
  </article>;
}

export default function Actions({ data, money, query, reload }) {
  const [priority, setPriority] = useState('');
  const [status, setStatus] = useState('');
  const [limit, setLimit] = useState(15);
  const rows = data.actions.filter(a => (!priority || a.priority === priority) && (!status || a.status === status));
  const k = data.kpis;
  return <div className="stack">
    <div className="stats">
      <Stat label="Actions" value={data.actions.length} tone="#5b8def" foot={data.actions.filter(a => a.priority === 'High').length + ' high priority'} />
      <Stat label="Possible saving / month" value={money(k.save_high)} tone="#2fbf9f" foot={'Lower estimate ' + money(k.save_low)} />
      <Stat label="Planned by your team" value={money(k.planned)} tone="#a78bfa" foot="From Planned and In progress" />
      <Stat label="Completed" value={k.done} tone="#f2a93b" foot={'Yearly potential ' + money(k.save_high * 12)} />
    </div>
    <p className="muted">Based on billed cost in {data.end_label}, not on resource monitoring. Confirm utilisation before changing anything. CloudPulse never touches your cloud.</p>
    <Panel title={`Action list (${rows.length})`} actions={<div className="row">
      <Segmented label="Priority" value={priority} onChange={setPriority} options={[['', 'All'], ['High', 'High'], ['Medium', 'Medium'], ['Low', 'Low']]} />
      <select aria-label="Status" value={status} onChange={e => setStatus(e.target.value)}><option value="">Any status</option>{STATUSES.map(s => <option key={s}>{s}</option>)}</select>
    </div>}>
      <div className="stack tight">{rows.slice(0, limit).map(a => <Item key={a.item + data.end} action={a} money={money} query={query} reload={reload} />)}</div>
      {!rows.length && <p className="muted">No actions match.</p>}
      {rows.length > limit && <button className="btn btn-secondary" onClick={() => setLimit(limit + 15)}>Show more</button>}
    </Panel>
  </div>;
}
