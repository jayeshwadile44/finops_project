import { useState } from 'react';
import { Download, FileSpreadsheet, Presentation } from 'lucide-react';
import { Panel } from '../ui';

export default function Reports({ data, money, query }) {
  const [company, setCompany] = useState('');
  const [note, setNote] = useState('');
  const link = kind => {
    const p = new URLSearchParams(query);
    if (company) p.set('company', company);
    if (note) p.set('note', note);
    return `/api/export/${kind}?${p}`;
  };
  return <div className="stack">
    <p className="muted">Reports use the month, history window and filters selected above: {data.kpis.first} to {data.end_label}, {money(data.kpis.total)}.</p>
    <Panel title="Report details" hint="Optional">
      <div className="two">
        <label>Company or department<input className="form-control" maxLength={80} value={company} onChange={e => setCompany(e.target.value)} placeholder="e.g. Retail Technology" /></label>
        <label>Note for management<input className="form-control" maxLength={300} value={note} onChange={e => setNote(e.target.value)} placeholder="e.g. Data migration ran this month" /></label>
      </div>
    </Panel>
    <div className="split even">
      <section className="panel-card report">
        <Presentation size={32} />
        <h2>Management review</h2>
        <p>PowerPoint for the monthly meeting.</p>
        <ul><li>Executive summary and {data.window}-month billing trend</li><li>Where money goes and what changed</li>
          <li>Business impact, run rate and budget</li><li>Decisions and plan for next month</li></ul>
        <a className="btn btn-primary" download href={link('pptx')}><Download size={15} /> Download PowerPoint</a>
      </section>
      <section className="panel-card report">
        <FileSpreadsheet size={32} />
        <h2>Engineering action workbook</h2>
        <p>Excel for the technical team.</p>
        <ul><li>Action items with priority, owner, due date and status</li><li>Step-by-step fixes and starting commands</li>
          <li>Month-by-service table with live formulas</li><li>Anomalies and every cost line</li></ul>
        <a className="btn btn-primary" download href={link('xlsx')}><Download size={15} /> Download Excel</a>
      </section>
    </div>
    <Panel title="Other formats">
      <div className="row wrap">{['pdf', 'csv', 'json'].map(k => <a key={k} className="btn btn-secondary" download href={link(k)}><Download size={15} /> {k.toUpperCase()}</a>)}</div>
    </Panel>
  </div>;
}
