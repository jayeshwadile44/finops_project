import { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { ArrowUpRight, Cloud, Layers3, Check, Target, TrendingUp } from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area } from 'recharts';

const clouds = [
  {id:'',name:'All clouds',color:'#ad93ff'},
  {id:'AWS',name:'AWS',color:'#ffad4d'},
  {id:'GCP',name:'Google Cloud',color:'#50d49f'},
  {id:'Azure',name:'Azure',color:'#58b6ff'},
];

export function Switcher({data,params,setParams,money}) {
  const selected=params.get('provider')||'';
  const options=Object.fromEntries((data?.portfolio||[]).map(v=>[v.name,v.net]));
  function select(id){
    const next=new URLSearchParams();
    for(const key of ['start','end','group'])if(params.has(key))next.set(key,params.get(key));
    if(id)next.set('provider',id);
    setParams(next);
  }
  return <div className="providers" aria-label="Cloud provider">
    {clouds.map(({id,name,color})=>{
      const Icon=id?Cloud:Layers3;
      const amount=id?options[id]:Object.values(options).reduce((a,b)=>a+b,0);
      return <button key={name} aria-pressed={selected===id} onClick={()=>select(id)} style={{'--cloud':color}} title="Switch cloud and clear workload filters">
        <span className="cloud-tile"><Icon size={19}/></span>
        <span className="min-w-0"><strong>{name}</strong><small>{amount!=null&&data?.portfolio?.length?money(amount):'No data'}</small></span>
        {selected===id&&<Check className="ml-auto" size={16}/>}
      </button>;
    })}
  </div>;
}

export function Fleet({data,money,filter}) {
  const [mode,setMode]=useState('cost');
  const {search}=useLocation();
  const rows=clouds.slice(1).filter(c=>data.clouds.some(r=>r.name===c.id));
  return <section className="cp-panel fleet">
    <div className="cp-title"><h2>Cloud comparison</h2>
      <div className="cp-switch"><button aria-pressed={mode==='cost'} onClick={()=>setMode('cost')}>Spend</button>
        <button aria-pressed={mode==='credit'} onClick={()=>setMode('credit')}>Credits</button></div>
    </div>
    <div className="fleet-list">{rows.map(c=>{
      const group=data.clouds.find(r=>r.name===c.id);
      const series=data.series.map(r=>({v:r.clouds[c.id]??null}));
      const amount=mode==='cost'?group.net:group.credits;
      const pct=mode==='cost'?(data.total.net>0?group.net/data.total.net:null):(group.cost>0?-group.credits/group.cost:null);
      return <button key={c.id} className="fleet-row" onClick={()=>filter('provider',c.id)}>
        <span><i style={{background:c.color}}/> {c.name}</span>
        <div className="h-10 min-w-0">{mode==='cost'?<ResponsiveContainer width="100%" height="100%"><AreaChart data={series}>
          <Area isAnimationActive={false} stroke={c.color} fill={c.color} fillOpacity={.14} strokeWidth={2} dataKey="v" dot={series.length===1}/>
        </AreaChart></ResponsiveContainer>:<div className="h-1 mt-5 rounded" style={{background:c.color,width:Math.min(100,Math.max(0,pct*100))+'%'}}/>}</div>
        <span className="text-right"><b>{money(amount)}</b><small>{pct===null?'—':(pct*100).toFixed(1)+'%'} {mode==='cost'?'of net':'of gross'}</small></span>
      </button>;
    })}</div>
    {data.opportunities && <Link className="cp-link" to={'/optimize'+search}><Target size={15}/> Build a savings plan <ArrowUpRight size={14}/></Link>}
  </section>;
}

function ActionCard({row,money,query,onSave}) {
  const [draft,set]=useState(row);
  const [message,notify]=useState('');
  const [busy,lock]=useState(false);
  const update=fields=>{set({...draft,...fields});notify('Unsaved');};
  const growth=row.previous>0?(row.cost/row.previous-1)*100:null;
  async function save(){
    lock(true);
    try {
      const {item,status,target,note}=draft;
      const res=await fetch('/api/actions?'+query,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({item,status,target,note})});
      if(!res.ok)throw new Error('Could not save. Refresh and check your access.');
      onSave(draft);notify('Saved');
    }catch(err){notify(err.message);}finally{lock(false);}
  }
  return <section className="cp-panel task" style={{'--cloud':clouds.find(c=>c.id===row.provider).color}}>
    <div className="cp-title"><span className="cp-label">{row.provider} / {row.project}</span>
      {growth!=null&&<span className={growth>0?'cp-orange':'cp-green'}>{growth>0?'+':''}{growth.toFixed(1)}% vs prior</span>}</div>
    <h2>{row.service} · {row.title}</h2>
    <p className="cp-sub">{row.sku} / {row.region} / {row.team} / {row.unit}</p>
    <p>{row.action}</p>
    <div className="task-cost"><span>Monthly net<b>{money(row.cost)}</b></span><span>Target<b className="cp-green">{money(row.cost*draft.target/100)}</b></span>
      <label>Reduction {draft.target}%<input aria-label={'Reduction for '+row.service} type="range" value={draft.target} min="0" max="80" onChange={e=>update({target:+e.target.value})}/></label></div>
    <textarea className="form-control" maxLength={500} value={draft.note} placeholder="Next step, owner or ticket reference" onChange={e=>update({note:e.target.value})}/>
    <div className="cp-title"><select className="cp-select" aria-label={'Status for '+row.service} value={draft.status} onChange={e=>update({status:e.target.value})}>
      {['Review','Planned','In progress','Done','Dismissed'].map(s=><option key={s}>{s}</option>)}</select>
      <span className="cp-sub" role="status">{message}</span>
      <button className="btn btn-primary" disabled={busy} onClick={save}>{busy?'Saving…':'Save action'}</button>
    </div>
  </section>;
}

export function Plan({data,money,query}) {
  const [items,setItems]=useState(data.opportunities||[]);
  const [status,setStatus]=useState('');
  const [sort,setSort]=useState('cost');
  const [limit,show]=useState(8);
  const active=items.filter(i=>['Planned','In progress'].includes(i.status));
  const savings=active.reduce((s,r)=>s+r.cost*r.target/100,0);
  const visible=items.filter(i=>!status||i.status===status);
  if(sort==='growth') visible.sort((a,b)=>(b.cost-(b.previous??b.cost))-(a.cost-(a.previous??a.cost)));
  const latest=data.series.at(-1);
  return <>
    <section className="cp-panel plan-head">
      <div><span className="cp-label">My savings plan · {latest.name}</span><h2>{money(savings)} <small>monthly target</small></h2>
        <p className="cp-sub">{active.length} active actions · {items.filter(i=>i.status==='Done').length} completed</p></div>
      <div><span className="cp-label">After planned changes</span><h2>{money(latest.net-savings)}</h2>
        <p className="cp-sub">Baseline {money(latest.net)}</p></div>
      <div><span className="cp-label">12-month projection</span><h2 className="cp-green">{money(savings*12)}</h2>
        <p className="cp-sub">Assumes constant usage and pricing</p></div>
    </section>
    <p className="cp-sub">Review prompts use billed cost, not resource telemetry. Set your own reduction, choose Planned or In progress and save to include it. Targets are estimates, not verified savings.</p>
    <div className="cp-title"><h2 className="flex gap-2 items-center"><TrendingUp size={18}/> Workload reviews ({visible.length})</h2>
      <div className="flex gap-2"><select className="cp-select" aria-label="Filter status" value={status} onChange={e=>setStatus(e.target.value)}>
        <option value="">All statuses</option>{['Review','Planned','In progress','Done','Dismissed'].map(s=><option key={s}>{s}</option>)}</select>
        <select className="cp-select" aria-label="Priority" value={sort} onChange={e=>setSort(e.target.value)}><option value="cost">Highest spend</option><option value="growth">Largest increase</option></select></div>
    </div>
    <div className="task-grid">{visible.slice(0,limit).map(r=><ActionCard key={r.item} row={r} money={money} query={query}
      onSave={updated=>setItems(old=>old.map(v=>v.item===updated.item?updated:v))}/>)}</div>
    {!visible.length&&<p>No positive-cost workloads match this month and status.</p>}
    {limit<visible.length&&<button className="btn btn-secondary" onClick={()=>show(limit+8)}>Show more</button>}
  </>;
}


export function Footprint({data,money,params,setParams}) {
  const sorted=data.families.map(r=>({...r,total:Object.values(r.clouds).reduce((sum,v)=>sum+v,0)})).sort((a,b)=>b.total-a.total);
  const high=Math.max(.01,...sorted.flatMap(r=>Object.values(r.clouds)));
  return <section className="cp-panel">
    <div className="cp-title"><h2>Cross-cloud footprint</h2><span className="cp-sub">Net spend by service family ? Select a cell to drill down</span></div>
    <div className="cp-scroll"><table className="footprint">
      <thead><tr><th>Family</th>{clouds.slice(1).map(c=><th key={c.id}>{c.name}</th>)}<th>Total</th></tr></thead>
      <tbody>{sorted.map(r=><tr key={r.name}><td>{r.name}</td>
        {clouds.slice(1).map(c=><td key={c.id}>
          {r.clouds[c.id]==null?'—':<button className="thermal" style={{background:c.color+Math.round(15+70*Math.max(0,r.clouds[c.id])/high).toString(16).padStart(2,'0')}} onClick={()=>{
            const p=new URLSearchParams(params);p.set('family',r.name);p.set('provider',c.id);setParams(p);
          }}>{money(r.clouds[c.id])}</button>}
        </td>)}<td><b>{money(r.total)}</b></td></tr>)}</tbody>
    </table></div>
    <p className="cp-sub mt-3">Families use service name matching. Costs reflect different workloads and do not compare equivalent resource prices.</p>
  </section>;
}
