import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, Trash2, UploadCloud, XCircle } from 'lucide-react';
import { CLOUD_NAMES, formatters } from '../lib';
import { Panel } from '../ui';

const GUIDE = {
  AWS: ['Monthly AWS bill (PDF)', 'Billing and Cost Management → Bills → download the monthly PDF. A Cost Explorer CSV grouped by service also works.'],
  GCP: ['Google Cloud Cost table (CSV)', 'Billing → Cost table → choose the invoice month → Download CSV. Keep project, service, SKU and cost columns.'],
  Azure: ['Azure cost and usage details (CSV)', 'Cost Management → Invoices or Exports → download the usage details CSV for the month.'],
};

export default function Upload({ health }) {
  const [results, setResults] = useState([]);
  const [busy, setBusy] = useState(false);
  const [replace, setReplace] = useState(false);
  const [month, setMonth] = useState('');
  const [drag, setDrag] = useState(false);
  const [list, setList] = useState([]);
  const load = useCallback(() => fetch('/api/imports').then(r => r.ok ? r.json() : { imports: [] }).then(d => setList(d.imports)).catch(() => {}), []);
  useEffect(() => { load(); }, [load]);

  async function send(files) {
    if (!files.length || busy) return;
    setBusy(true);
    setResults([]);
    // Oldest first by name, one at a time, so each file reports its own result.
    for (const file of [...files].sort((a, b) => a.name.localeCompare(b.name))) {
      const body = new FormData();
      body.append('file', file);
      body.append('replace', replace);
      body.append('month', month);
      let result;
      try {
        const res = await fetch('/api/upload', { method: 'POST', body });
        const json = await res.json().catch(() => ({}));
        result = res.ok ? { ok: true, name: file.name, ...json }
          : { ok: false, name: file.name, detail: typeof json.detail === 'string' ? json.detail : 'Upload failed. Check the file size and format.' };
      } catch {
        result = { ok: false, name: file.name, detail: 'The server is not reachable.' };
      }
      setResults(old => [...old, result]);
    }
    setBusy(false);
    load();
  }

  async function remove(row) {
    if (!confirm(`Remove ${row.provider} ${row.month} from this workspace?`)) return;
    await fetch('/api/imports/remove', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ provider: row.provider, month: row.month, source: row.source }) });
    load();
  }

  const accept = health.providers.includes('AWS') ? '.pdf,.csv' : '.csv';
  return <div className="stack">
    <label className={'drop' + (drag ? ' over' : '')} onDragOver={e => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
      onDrop={e => { e.preventDefault(); setDrag(false); send(e.dataTransfer.files); }}>
      <UploadCloud size={38} />
      <strong>{busy ? 'Reading your files…' : 'Drop billing files here, or click to choose'}</strong>
      <span>Select several months at once. {accept === '.csv' ? 'CSV' : 'PDF or CSV'}, up to 25 MB each.</span>
      <input type="file" accept={accept} multiple disabled={busy} onChange={e => { send(e.target.files); e.target.value = ''; }} />
    </label>
    <div className="row wrap">
      <label className="row"><input type="checkbox" checked={replace} onChange={e => setReplace(e.target.checked)} /> Replace existing months</label>
      {health.providers.some(p => p !== 'AWS') && <label className="row">Month for files without dates
        <input className="form-control small" type="month" value={month} onChange={e => setMonth(e.target.value)} /></label>}
    </div>
    {results.length > 0 && <Panel title="Upload results" actions={results.some(r => r.ok) && <Link className="btn btn-primary" to="/">View dashboard</Link>}>
      {results.map((r, i) => <div key={i} className={'result ' + (r.ok ? 'ok' : 'fail')}>
        {r.ok ? <CheckCircle2 size={17} /> : <XCircle size={17} />}<b>{r.name}</b>
        <span>{r.ok ? `${r.format} · ${r.providers.join(', ')} · ${r.months.join(', ')} · ${formatters(r.currency).money(r.total)}` : r.detail}</span>
      </div>)}
    </Panel>}
    <div className="thirds">{health.providers.map(p => <Panel key={p} title={CLOUD_NAMES[p]} hint={GUIDE[p][0]}><p className="muted">{GUIDE[p][1]}</p></Panel>)}</div>
    <Panel title="Uploaded months" hint="Six or more months gives the fullest management review">
      {!list.length ? <p className="muted">Nothing uploaded yet.</p> : <div className="table-wrap tall"><table>
        <thead><tr><th>Month</th><th>Cloud</th><th>Account</th><th>File</th><th>Total</th><th>Remove</th></tr></thead>
        <tbody>{list.map(r => <tr key={r.provider + r.month + r.source}><td>{r.month}</td><td>{r.provider}</td><td>{r.source || '—'}</td><td>{r.filename}</td>
          <td>{formatters(r.currency).money(r.total)}</td>
          <td><button className="icon-btn" aria-label={`Remove ${r.provider} ${r.month}`} onClick={() => remove(r)}><Trash2 size={14} /></button></td></tr>)}</tbody>
      </table></div>}
    </Panel>
  </div>;
}
