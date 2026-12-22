import { Switcher, Fleet, Plan, Footprint } from './Portfolio';
import { useState, useEffect } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { Area, AreaChart, Bar, CartesianGrid, Cell, ComposedChart, Line, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { RefreshCw, Download, UploadCloud, ArrowUpRight, SlidersHorizontal } from 'lucide-react';

const dims = ['project','service','region','team','family','sku','unit'];
const palette = ['#659ffc','#41d7ae','#b194fc','#ffb854','#66d7f5','#ee7998','#a0adbd'];
const decimal = n=>new Intl.NumberFormat('en-US',{maximumFractionDigits:4}).format(n);
const compact = n=>new Intl.NumberFormat('en-US',{notation:'compact', maximumFractionDigits:1}).format(n);
const month = value=>new Date(value+'-01T00:00:00Z').toLocaleDateString('en-US',{month:'short',year:'2-digit',timeZone:'UTC'});
const tip = {backgroundColor:'rgb(var(--color-card))',border:'1px solid rgb(var(--color-border))',borderRadius:6,fontSize:12};
const axis = {stroke:'rgb(var(--color-text-muted))',fontSize:11,tickLine:false,axisLine:false};
const human = s=>s==='project'?'Scope':s==='sku'?'SKU':s[0].toUpperCase()+s.slice(1);
const change = (a,b)=>b>0?((a-b)/b*100).toFixed(1)+'%':'No positive baseline';

function Metric({title,value,detail,series,field,color}) {
  return <section className="cp-panel cp-metric">
    <div className="cp-label">{title}</div><b>{value}</b>
    <div className="cp-sub">{detail}</div>
    <div className="spark"><ResponsiveContainer width="100%" height="100%">
      <AreaChart data={series}><Area type="linear" dataKey={field} stroke={color} strokeWidth={2} fill={color} fillOpacity={.1} isAnimationActive={false}/></AreaChart>
    </ResponsiveContainer></div>
  </section>;
}

function Trend({data,money,usage=false}) {
  const [daily,setDaily]=useState(false);
  const units=Object.keys(data.total.usage).sort();
  const [pick,setPick]=useState('');
  const unit=units.includes(pick)?pick:units[0];
  const rows=(daily?data.daily:data.series).map(r=>({...r,amount:r.usage[unit]||0}));
  return <section className="cp-panel">
    <div className="cp-title"><h2>{usage?'Metered usage':'Spend over time'}</h2>
      <div className="cp-switch">{['Monthly','Daily'].map((v,i)=><button key={v} aria-pressed={daily===!!i} onClick={()=>setDaily(!!i)}>{v}</button>)}</div>
    </div>
    {usage?<select className="cp-select" aria-label="Usage unit" value={unit} onChange={e=>setPick(e.target.value)}>{units.map(u=><option key={u}>{u}</option>)}</select>:
      <div className="cp-key"><span><i style={{background:palette[0]}}/>Before credits</span><span><i style={{background:palette[1]}}/>Net spend</span></div>}
    <div className="h-60 mt-4"><ResponsiveContainer width="100%" height="100%">
      <ComposedChart data={rows} margin={{top:6,right:10,left:-8,bottom:0}}>
        <CartesianGrid stroke="rgb(var(--color-border))" vertical={false}/>
        <XAxis {...axis} dataKey="name" minTickGap={16} tickFormatter={v=>daily?v.slice(5):month(v)}/>
        <YAxis {...axis} tickFormatter={compact}/>
        <Tooltip contentStyle={tip} cursor={{fill:'#879ac515'}} formatter={n=>usage?decimal(n)+' '+unit:money(n)}/>
        {usage?<Bar dataKey="amount" name="Usage" fill={palette[2]} maxBarSize={45} radius={[3,3,0,0]}/>:<>
          <Bar dataKey="cost" name="Before credits" fill="#518ff0" fillOpacity={.62} maxBarSize={40} radius={[3,3,0,0]}/>
          <Line dataKey="net" name="Net spend" stroke={palette[1]} strokeWidth={2.5} dot={!daily && rows.length<26}/>
        </>}
      </ComposedChart>
    </ResponsiveContainer></div>
    {usage && <p className="cp-sub mt-2">One pricing unit per chart. Filter by SKU to compare like workloads.</p>}
  </section>;
}

function Mix({data,money,filter}) {
  const groups=data.services.filter(r=>r.net>0);
  const slices=groups.slice(0,6);
  if(groups.length>6) slices.push({name:'Other services',net:groups.slice(6).reduce((sum,r)=>sum+r.net,0)});
  const sum=groups.reduce((n,r)=>n+r.net,0);
  return <section className="cp-panel"><div className="cp-title"><h2>Service mix</h2><span className="cp-sub">Positive net spend</span></div>
    {!sum?<p>No positive costs</p>:<div className="cp-mix">
      <div className="relative h-44 min-w-0">
        <ResponsiveContainer width="100%" height="100%"><PieChart>
          <Pie data={slices} innerRadius="69%" outerRadius="94%" dataKey="net" stroke="none" paddingAngle={2} startAngle={90} endAngle={-270}>
            {slices.map((s,i)=><Cell key={s.name} fill={palette[i]}/>)}
          </Pie>
        </PieChart></ResponsiveContainer>
        <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none"><strong className="text-xl">{groups.length}</strong><span className="cp-sub">services</span></div>
      </div>
      <div>{slices.map((r,i)=><button key={r.name} className="cp-legend" disabled={i===6} title={money(r.net)} onClick={()=>filter('service',r.name)}>
        <i style={{background:palette[i]}}/><span className="truncate">{r.name}</span><b>{(100*r.net/sum).toFixed(1)}%</b>
      </button>)}</div>
    </div>}
  </section>;
}

function Explorer({data,filter,money}) {
  const [search,setSearch]=useState('');
  const [sort,setSort]=useState('net');
  const filtered=data.groups.filter(r=>r.name.toLowerCase().includes(search.toLowerCase())).sort((a,b)=>b[sort]-a[sort]);
  const group=data.group;
  return <section className="cp-panel">
    <div className="cp-title"><h2>Cost breakdown</h2>
      <div className="flex flex-wrap gap-2">
        <input className="cp-select" placeholder="Search breakdown" aria-label="Search breakdown" value={search} onChange={e=>setSearch(e.target.value)}/>
        <select className="cp-select" aria-label="Group by" value={group} onChange={e=>filter('group',e.target.value)}>{['provider',...dims].map(k=><option key={k} value={k}>By {human(k)}</option>)}</select>
        <select className="cp-select" aria-label="Sort by" value={sort} onChange={e=>setSort(e.target.value)}><option value="net">Highest net</option><option value="cost">Highest gross</option></select>
      </div>
    </div>
    <div className="cp-scroll"><table><thead><tr><th>{human(group)}</th><th>Usage</th><th>Before credits</th><th>Credits</th><th>Net cost</th><th>Share</th></tr></thead>
      <tbody>{filtered.map((r,i)=><tr key={r.name}>
        <td><button className="cp-link" onClick={()=>filter(group,r.name)}><i style={{background:palette[i%7]}}/>{r.name}</button></td>
        <td>{Object.entries(r.usage).map(([u,n])=><div key={u}>{decimal(n)} {u}</div>)}</td>
        <td>{money(r.cost)}</td><td className="cp-green">{money(r.credits)}</td><td><b>{money(r.net)}</b></td>
        <td>{data.total.net>0?(r.net/data.total.net*100).toFixed(1)+'%':'—'}</td>
      </tr>)}</tbody></table></div>
    {!filtered.length && <p>No matching groups</p>}
  </section>;
}

function Drivers({data,money,filter}) {
  const [reduction,setReduction]=useState(15);
  const [choice,setChoice]=useState('');
  const service=data.services.find(s=>s.name===choice)||data.services[0];
  const estimate=Math.max(0,service.net)*reduction/100;
  const d=data.drivers;
  const labels={volume:'Usage volume',rate:'Effective rate',credits:'Credit change',added:'New combinations',removed:'Retired combinations',other:'Unmetered / corrections'};
  const recent=data.series.slice(-2);
  return <>
    <div className="cp-grid">
      <section className="cp-panel"><h2>What changed?</h2>
        {!d?<p>Select two or more months.</p>:<>
          <p className="cp-sub my-3">{recent[0].name} to {recent[1].name} · Net change {money(recent[1].net-recent[0].net)}</p>
          {Object.entries(d.effects).map(([k,v])=><div className="cp-effect" key={k}><span>{labels[k]}</span>
            <div><div style={{width:Math.abs(v)/Math.max(.01,...Object.values(d.effects).map(Math.abs))*100+'%',background:v>0?'#fa9673':'#45c99b'}}/></div><b>{money(v)}</b></div>)}
          <p className="cp-sub mt-4">Volume uses the previous effective price. Rate is the remaining pre-credit change on matched usage. New and retired combinations include credits.</p>
        </>}
      </section>
      <section className="cp-panel space-y-4"><h2>What if usage falls?</h2>
        <select aria-label="Simulation service" className="cp-select w-full" value={service.name} onChange={e=>setChoice(e.target.value)}>{data.services.map(s=><option key={s.name}>{s.name}</option>)}</select>
        <label className="block">Reduce usage by {reduction}%<input className="block w-full mt-3 accent-blue-500" type="range" min="0" max="80" value={reduction} onChange={e=>setReduction(+e.target.value)}/></label>
        <div className="cp-label">Modeled savings · selected period</div>
        <strong className="text-3xl cp-green">{money(estimate)}</strong>
        <p>Modeled total {money(data.total.net-estimate)}</p>
        <p className="cp-sub">Assumes proportional costs and credits. Fixed commitments, tiers and minimums may change actual savings.</p>
      </section>
    </div>
    {d && <section className="cp-panel"><h2>Largest workload changes</h2><div className="cp-scroll"><table>
      <thead><tr><th>Cloud / scope / service</th><th>SKU</th><th>Region / team</th><th>Previous</th><th>Latest</th><th>Change</th></tr></thead>
      <tbody>{d.workloads.map((r,i)=><tr key={i}><td><button className="cp-link" onClick={()=>filter('project',r.project)}>{r.provider} / {r.project} / {r.service}</button></td><td>{r.sku} · {r.unit}</td><td>{r.region} / {r.team}</td><td>{money(r.before)}</td><td>{money(r.after)}</td><td className={r.change>0?'cp-orange':'cp-green'}>{money(r.change)}</td></tr>)}</tbody>
    </table></div></section>}
  </>;
}

function Import() {
  const [busy,setBusy]=useState(false);
  const [message,setMessage]=useState('');
  const navigate=useNavigate();
  return <form className="cp-panel max-w-2xl mx-auto space-y-5" onSubmit={async e=>{
    e.preventDefault();
    const form=new FormData(e.currentTarget);
    if(form.has('replace')&&!confirm('Replace all saved rows for every provider and month pair in this file?'))return;
    setBusy(true);setMessage('');
    try{
      const res=await fetch('/api/upload',{method:'POST',body:form});
      const json=await res.json().catch(()=>({}));
      if(!res.ok) throw new Error(json.detail||'Import failed. Check the file size and header.');
      navigate('/?start='+json.months[0]+'&end='+json.months.at(-1));
    }catch(err){setMessage(err.message);}finally{setBusy(false);}
  }}>
    <UploadCloud size={30} className="text-finops-accent"/>
    <h2>Import cloud billing data</h2>
    <p>Choose a FOCUS billing CSV or a CloudPulse daily CSV for AWS, Google Cloud or Azure. Include complete months per provider.</p>
    <p className="cp-sub">UTF-8 · one currency · 10 MiB · 50,000 rows maximum. For the demo, use runtime/demo/sample-2025-12.csv.</p>
    <input className="form-control" type="file" accept=".csv" name="file" required/>
    <label className="flex items-center gap-2"><input type="checkbox" name="replace" value="true"/> Replace overlapping provider months with this file</label>
    {message && <p role="alert" className="cp-orange">{message}</p>}
    <button disabled={busy} className="btn btn-primary">{busy?'Importing…':'Import and view'}</button>
  </form>;
}

export default function Board({user}) {
  const {pathname}=useLocation();
  const [params,setParams]=useSearchParams();
  const query=params.toString();
  const [state,setState]=useState({});
  const [revision,reload]=useState(0);
  const [expanded,toggle]=useState(false);
  const budgetKey='multi-limit-'+user.username+'-'+(params.get('provider')||'all');
  const [limits,setLimits]=useState({});
  const budget=limits[budgetKey]??localStorage.getItem(budgetKey)??'';
  useEffect(()=>{
    if(pathname==='/upload')return;
    const controller=new AbortController();
    fetch('/api/billing?'+query,{signal:controller.signal}).then(async res=>{
      if(res.status===401) return window.location.reload();
      const data=await res.json();
      if(!res.ok) throw new Error(data.detail||'Unable to load billing data.');
      setState({query,data});
    }).catch(err=>{if(err.name!=='AbortError')setState({query,error:err.message});});
    return ()=>controller.abort();
  },[query,revision,pathname]);
  function filter(k,v){
    const p=new URLSearchParams(params);
    if(k==='provider')dims.forEach(dim=>p.delete(dim));
    if(v)p.set(k,v);else p.delete(k);
    setParams(p);
  }
  if(pathname==='/upload') return <Import/>;
  if(state.query!==query)return <p>Loading cloud usage...</p>;
  if(state.error)return <div role="alert">{state.error} <button className="btn btn-secondary" onClick={()=>{setParams({});reload(n=>n+1);}}>Reset and retry</button></div>;
  const {data}=state;
  if(!data.months.length&&!params.get("provider"))return <section className="cp-panel space-y-4"><h2>No cloud data</h2>
    {user.role==='owner'?<Link className="btn btn-primary" to="/upload">Import billing CSV</Link>:<p>Ask the owner to assign a project.</p>}</section>;
  const money=n=>new Intl.NumberFormat('en-US',{style:'currency',currency:data.currency,maximumFractionDigits:2,minimumFractionDigits:2}).format(n);
  const {total,series}=data;
  const last=series.at(-1),prev=series.at(-2);
  const overview=pathname==='/';
  const period=series.length?series[0].name+' to '+last.name:'No months';
  return <div className="cp-board">
    <Switcher params={params} setParams={setParams} data={data} money={money}/>
    <div className="cp-filters">
      {['start','end',...dims].map((k,i)=>{
        const date=i<2;
        if(i>4&&!expanded&&!params.has(k))return null;
        return <label key={k}><span>{human(k)}</span><select value={params.get(k)||''} onChange={e=>filter(k,e.target.value)}>
          <option value="">{date?(i?'Latest':'Earliest'):'All'}</option>
          {(date?data.months:data.options[k]).map(v=><option key={v} value={v} disabled={(k==='start'&&!!params.get('end')&&v>params.get('end'))||(k==='end'&&!!params.get('start')&&v<params.get('start'))}>{v}</option>)}
        </select></label>;
      })}
      <button title="Show team, family, SKU and unit" className="cp-select" onClick={()=>toggle(!expanded)}><SlidersHorizontal size={14}/>{expanded?'Less':'More'}</button>
      <button className="cp-select" onClick={()=>setParams({})}>Reset</button>
      <button className="cp-select" title="Reload billing data" aria-label="Reload billing data" onClick={()=>{setState({});reload(n=>n+1);}}><RefreshCw size={15}/></button>
    </div>
    <div className="cp-title"><span className="cp-sub">Usage dates · UTC &nbsp; / &nbsp; {period} &nbsp; / &nbsp; {data.currency}</span>
      {user.role==='owner'&&pathname!=='/reports'&&<Link className="cp-link" to={'/reports?'+query}><Download size={14}/> Export</Link>}
    </div>
    {new Set(Object.values(data.coverage).map(v=>v.join(','))).size>1 && <p className="cp-orange">Provider coverage differs between months. Missing exports can look like spend changes.</p>}
    {!data.groups.length?<section className="cp-panel">No usage matches these filters. Try a wider range or reset.</section>:<>
    {pathname==='/optimize'&&<Plan key={query} query={query} data={data} money={money}/>}
    {overview&&<>
      <div className="cp-cards">
        <Metric title="Net spend" value={money(total.net)} detail="After all signed credits" field="net" series={series} color={palette[1]}/>
        <Metric title="Before credits" value={money(total.cost)} detail={data.services.length+' services'} field="cost" series={series} color={palette[0]}/>
        <Metric title="Credits" value={money(total.credits)} detail="Signed billing adjustments" field="credits" series={series} color={palette[2]}/>
        <Metric title={'Latest · '+last.name} value={money(last.net)} detail={prev?change(last.net,prev.net)+' vs '+prev.name:'Select another month to compare'} field="net" series={series} color={palette[3]}/>
      </div>
      <div className="cp-grid"><Trend data={data} money={money}/>{params.get('provider')?<Mix data={data} money={money} filter={filter}/>:<Fleet data={data} money={money} filter={filter}/>}</div>
      <div className="cp-grid">
        <section className="cp-panel"><div className="cp-title"><h2>Team allocation</h2><span className="cp-sub">{money(data.unallocated)} unallocated</span></div>
          {data.allocation.map(r=><button key={r.name} className="cp-effect w-full" onClick={()=>filter('team',r.name)}><span className="truncate text-left">{r.name}</span>
            <div><div style={{background:r.name==='Unallocated'?palette[3]:palette[0],width:Math.min(100,Math.max(0,r.net/Math.max(.01,total.net)*100))+'%'}}/></div>
            <b>{money(r.net)}</b></button>)}
        </section>
        <section className="cp-panel space-y-3">
          <div className="cp-title"><h2>Budget check</h2><span className="cp-sub">{last.name}</span></div>
          <label className="flex items-center gap-3 cp-sub">Monthly target ({data.currency})<input className="cp-select" type="number" placeholder="Set amount" min="0" value={budget} onChange={e=>{setLimits({...limits,[budgetKey]:e.target.value});localStorage.setItem(budgetKey,e.target.value);}}/></label>
          {+budget>0&&<p className={last.net>budget?'cp-orange':'cp-green'}>{money(Math.abs(budget-last.net))} {last.net>budget?'over target':'remaining'} · {(100*last.net/budget).toFixed(1)}% used</p>}
          <p className="cp-sub">Compares the latest selected month against your browser target, including any active filters.</p>
          {data.drivers && <Link className="cp-link" to={'/recommendations?'+query}>Explain the change <ArrowUpRight size={15}/></Link>}
        </section>
      </div>
    </>}
    {pathname==='/analysis'&&<Trend data={data} money={money}/>}
    {(overview||pathname==='/analysis')&&!params.get('provider')&&<Footprint data={data} money={money} params={params} setParams={setParams}/>}
    {pathname==='/usage'&&<>
      <Trend data={data} money={money} usage/>
      <section className="cp-panel"><h2>Usage by pricing unit</h2>
        <p className="cp-sub my-3">Select a unit to isolate matching SKUs.</p>
        <div className="flex flex-wrap gap-2">{Object.entries(total.usage).map(([u,n])=><button key={u} className="cp-select" onClick={()=>filter('unit',u)}>{decimal(n)} {u}</button>)}</div>
      </section>
    </>}
    {pathname==='/recommendations'&&<Drivers data={data} money={money} filter={filter}/>}
    {pathname==='/reports'&&<section className="cp-panel space-y-4"><h2>Export selected costs</h2>
      <p>{money(total.net)} · {period} · grouped by {data.group}. Table search only changes the preview.</p>
      <div className="flex flex-wrap gap-3">{['csv','pdf','pptx','json'].map(kind=><a className="btn btn-secondary" key={kind} download href={'/api/export/'+kind+'?'+query}><Download size={15}/> {kind.toUpperCase()}</a>)}</div></section>}
    {!['/recommendations','/optimize'].includes(pathname)&&<Explorer data={data} money={money} filter={filter}/>}
    </>}
  </div>;
}
