import { useState, useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import { Camera, Check, ChevronDown, Search, LogOut, Moon, ShieldCheck, Sun, UserRound } from 'lucide-react';
import { useTheme } from '../context/theme';

async function api(path, body) {
  const response = await fetch('/api/' + path, body ? {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body),
  } : {});
  const result = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401 && path !== 'login') window.location.reload();
    const detail = result.detail;
    throw new Error(Array.isArray(detail) ? detail[0].loc.at(-1) + ' – ' + detail[0].msg : detail || 'Request failed');
  }
  return result;
}

function Avatar({profile, large=false}) {
  return <span className={'inline-flex shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blue-600 to-cyan-600 text-white font-semibold overflow-hidden ' + (large ? 'w-24 h-24 text-2xl' : 'w-9 h-9 text-xs')}>
    {profile.photo ? <img className="w-full h-full object-cover" alt="Profile" src={profile.photo}/> :
      profile.name?.trim().split(/\s+/).slice(0,2).map(part=>part[0]).join('').toUpperCase() || 'CP'}
  </span>;
}

function Appearance() {
  const {theme,changeTheme}=useTheme();
  return <div className="flex gap-1 p-1 bg-finops-bg rounded-lg">
    {['dark','light'].map(t => <button key={t} type="button" aria-pressed={theme===t} onClick={()=>changeTheme(t)}
      className={'flex-1 flex items-center justify-center gap-2 rounded-md text-sm capitalize py-2 ' + (theme===t ? 'bg-finops-card shadow text-finops-text' : 'text-finops-textMuted')}>
      {t==='dark'?<Moon size={15}/>:<Sun size={15}/>} {t}</button>)}
  </div>;
}

export function AccountMenu({user}) {
  const [open,setOpen]=useState(false);
  const ref=useRef(null);
  useEffect(()=>{
    const close=e=>{ if (!ref.current?.contains(e.target) || e.key==='Escape') setOpen(false); };
    document.addEventListener('pointerdown',close);
    document.addEventListener('keydown',close);
    return ()=>{document.removeEventListener('pointerdown',close);document.removeEventListener('keydown',close);};
  },[]);
  const row="flex items-center gap-3 w-full p-2.5 text-sm rounded-lg hover:bg-finops-bg";
  return <div className="relative" ref={ref}>
    <button aria-expanded={open} aria-label="Open profile menu" className="flex items-center gap-1" onClick={()=>setOpen(!open)}>
      <Avatar profile={user.profile}/><ChevronDown size={14}/>
    </button>
    {open && <div className="absolute right-0 top-12 w-64 p-3 bg-finops-card rounded-xl border border-finops-border shadow-2xl space-y-2">
      <div className="px-2 py-2 border-b border-finops-border">
        <p className="font-semibold truncate">{user.profile.name || user.username}</p>
        <p className="text-xs text-finops-textMuted capitalize">{user.role} · CloudPulse</p>
      </div>
      <Link to="/profile" onClick={()=>setOpen(false)} className={row}><UserRound size={16}/> My profile</Link>
      {user.role==='owner' && <Link to="/access" onClick={()=>setOpen(false)} className={row}><ShieldCheck size={16}/> Team access</Link>}
      <p className="heading-sub px-2 pt-1">Appearance</p><Appearance/>
      {user.protected && <button className={row} onClick={async()=>{await api('logout',{}); window.location.assign('/');}}><LogOut size={16}/> Sign out</button>}
    </div>}
  </div>;
}

export function Login() {
  const [error,setError]=useState('');
  return <main className="grid place-items-center min-h-screen p-6">
    <form className="glass-panel p-8 space-y-5 max-w-sm w-full" onSubmit={async e=>{
      e.preventDefault();
      try {await api('login',Object.fromEntries(new FormData(e.currentTarget))); window.location.assign('/');}
      catch(err){setError(err.message);}
    }}>
      <h1 className="text-2xl font-bold">CloudPulse</h1><p className="text-finops-textMuted">Sign in to your workspace</p>
      <label className="block">Username<input className="form-control mt-2" autoComplete="username" name="username" required/></label>
      <label className="block">Password<input className="form-control mt-2" autoComplete="current-password" type="password" name="password" required/></label>
      {error && <p role="alert">{error}</p>}<button className="btn btn-primary w-full">Sign in</button>
    </form>
  </main>;
}

function Password({user,update}) {
  const [message,setMessage]=useState('');
  return <form className="glass-panel p-5 space-y-4" onSubmit={async e=>{
    e.preventDefault();
    const form=e.currentTarget;
    const fields=Object.fromEntries(new FormData(form));
    if(fields.confirm!==fields.password) return setMessage('Passwords must match.');
    try {
      await api('password',fields);
      update({...user,protected:true}); form.reset(); setMessage('Password saved. Sign in as '+user.username+'.');
    } catch(err){setMessage(err.message);}
  }}>
    <h3 className="font-semibold">{user.protected?'Change password':'Enable individual sign-in'}</h3>
    <p className="text-sm text-finops-textMuted">Username <strong>{user.username}</strong>. Use at least 12 characters. Keep your password safe. There is no email recovery.</p>
    {user.protected && <input className="form-control" name="previous" type="password" required autoComplete="current-password" placeholder="Current password"/>}
    {['password','confirm'].map((field,i)=><input className="form-control" key={field} name={field} required autoComplete="new-password" minLength={12} maxLength={128} type="password" placeholder={i?'Confirm new password':'New password'}/>)}
    <button className="btn btn-secondary">Save password</button>
    <p role="status" className="text-sm">{message}</p>
  </form>;
}

const fields={name:'Full name', email:'Email', job:'Job title', company:'Organization', team:'Team / cost center', location:'Location'};
const networks=['GitHub','LinkedIn','X','Instagram','Facebook','YouTube','Mastodon','Bluesky','Medium','Website'];

export function Profile({user,update}) {
  const [draft,set]=useState(user.profile);
  const [message,notify]=useState('');
  const [github,setGithub]=useState('');
  const [preview,setPreview]=useState(null);
  const [importError,setImportError]=useState('');
  function photo(file) {
    if(!file) return;
    if(file.size>2097152 || !['image/jpeg','image/png','image/webp'].includes(file.type)) return notify('Choose a JPEG, PNG or WebP up to 2 MiB.');
    const reader=new FileReader();
    reader.onload=()=>{set(old=>({...old,photo:reader.result}));notify('Photo ready. Save changes to apply.');};
    reader.readAsDataURL(file);
  }
  async function lookup(){
    setPreview(null);setImportError('');
    if(!/^[a-z0-9-]{1,39}$/i.test(github)) return setImportError('Enter a GitHub username.');
    try {
      const res=await fetch('https://api.github.com/users/'+github,{credentials:'omit',referrerPolicy:'no-referrer'});
      if(!res.ok) throw new Error();
      setPreview(await res.json());
    }catch{setImportError('Public profile unavailable. Enter your details manually.');}
  }
  return <div className="grid lg:grid-cols-[300px_1fr] gap-6 max-w-6xl mx-auto">
    <aside className="space-y-5">
      <div className="glass-panel p-6 text-center space-y-3">
        <Avatar profile={draft} large/>
        <h2 className="font-bold text-xl truncate">{draft.name || user.username}</h2>
        <span className="badge badge-info capitalize">{user.role}</span>
        <div><label className="btn btn-secondary cursor-pointer"><Camera size={16}/> Upload photo
          <input type="file" className="sr-only" accept="image/png,image/jpeg,image/webp" onChange={e=>photo(e.target.files[0])}/></label></div>
        {draft.photo && <button className="text-xs" onClick={()=>set({...draft,photo:''})}>Remove photo</button>}
        <p className="text-xs text-finops-textMuted">JPG, PNG or WebP · 2 MiB max</p>
        <div className="flex flex-wrap justify-center gap-2">
          {networks.filter(site=>user.profile.links?.[site]).map(site=>
            <a key={site} href={user.profile.links[site]} target="_blank" rel="noopener noreferrer" className="text-sm text-finops-accent hover:underline">{site}</a>)}
        </div>
        <div className="pt-4 border-t border-finops-border"><p className="heading-sub">Appearance</p><Appearance/></div>
      </div>
      <Password user={user} update={update}/>
    </aside>
    <form className="space-y-5" onSubmit={async e=>{
      e.preventDefault();
      try{
        const links=Object.fromEntries(Object.entries(draft.links||{}).filter(([,url])=>url.trim()));
        const profile=await api('me',{...draft,links});
        set(profile);update({...user,profile});notify('Profile saved.');
      }catch(err){notify(err.message);}
    }}>
      <section className="glass-panel p-6 space-y-5">
        <div className="flex flex-wrap gap-3 items-center justify-between"><h2 className="font-semibold text-xl">Personal details</h2>
          <button className="btn btn-primary"><Check size={16}/> Save changes</button></div>
        {message && <p role="status" className="text-sm">{message}</p>}
        <div className="grid sm:grid-cols-2 gap-4">{Object.entries(fields).map(([key,label])=>
          <label key={key} className="text-sm">{label}<input className="form-control mt-2" maxLength={key==='email'?180:80} type={key==='email'?'email':'text'} value={draft[key]||''} onChange={e=>set({...draft,[key]:e.target.value})}/></label>)}</div>
        <label className="block text-sm">About me<textarea className="form-control mt-2" maxLength={400} value={draft.bio||''} onChange={e=>set({...draft,bio:e.target.value})}/></label>
      </section>
      <section className="glass-panel p-6 space-y-4">
        <h2 className="text-lg font-semibold">Social profiles</h2>
        <p className="text-sm text-finops-textMuted">Links are saved locally. Preview sends the username to GitHub to fetch public details. Other networks are links only.</p>
        <div className="flex flex-wrap gap-2">
          <input className="form-control flex-1 min-w-40" placeholder="GitHub username" value={github} onChange={e=>{setGithub(e.target.value);setPreview(null);}}/>
          <button type="button" className="btn btn-secondary" onClick={lookup}><Search size={16}/> Preview</button>
        </div>
        {importError && <p role="alert">{importError}</p>}
        {preview && <div className="bg-finops-bg p-4 text-sm rounded-lg space-y-2">
          <strong>@{preview.login}</strong><p>{[preview.name,preview.company,preview.location,preview.bio].filter(Boolean).join(' · ')}</p>
          <button type="button" className="btn btn-secondary" onClick={()=>{
            set({...draft,name:draft.name||preview.name||'',company:draft.company||preview.company||'',location:draft.location||preview.location||'',bio:draft.bio||preview.bio||'',links:{...draft.links,GitHub:preview.html_url}});
            setPreview(null);notify('Review your imported details, then save changes.');
          }}>Fill empty fields and set GitHub link</button>
        </div>}
        <div className="grid sm:grid-cols-2 gap-4">{networks.map(site=><label key={site} className="text-sm">{site}
          <input className="form-control mt-2" placeholder="https://" type="url" pattern="https?://.+" value={draft.links?.[site]||''} onChange={e=>set({...draft,links:{...draft.links,[site]:e.target.value}})}/>
        </label>)}</div>
      </section>
    </form>
  </div>;
}


export function Access({user,update}) {
  const [team,setTeam]=useState({members:[],catalog:[]});
  const [edit,setEdit]=useState(null);
  const [status,setStatus]=useState('');
  const [revision,refresh]=useState(0);
  useEffect(()=>{
    if(user.protected) api('members').then(setTeam).catch(e=>setStatus(e.message));
  },[revision,user.protected]);
  if(!user.protected) return <div className="max-w-lg mx-auto space-y-4">
    <h2 className="text-xl font-semibold">Secure this workspace first</h2>
    <p>Set the owner password to end automatic local access and start granting individual permissions.</p>
    <Password user={user} update={update}/>
  </div>;
  async function submit(e){
    e.preventDefault();
    const form=e.currentTarget;
    const fields=new FormData(form);
    const grant={role:fields.get('role'),projects:fields.getAll('projects')};
    if(!grant.projects.length) return setStatus('Choose at least one service.');
    try{
      if(edit) await api('members/'+edit.username,grant);
      else await api('members',{...grant,username:fields.get('username'),password:fields.get('password')});
      setStatus('Access saved.');form.reset();setEdit(null);refresh(n=>n+1);
    } catch(err){setStatus(err.message);}
  }
  return <div className="grid lg:grid-cols-2 gap-5 max-w-6xl mx-auto">
    <section className="glass-panel p-6 space-y-5">
      <h2 className="font-semibold text-xl">Workspace access</h2>
      <p className="text-sm text-finops-textMuted">Viewers see assigned costs and trends. Analysts also see cost drivers and savings plans. Only you can import billing data, export full reports and manage access.</p>
      <div className="flex justify-between"><strong>owner</strong><span className="badge badge-success">All clouds</span></div>
      {team.members.map(m=><div className="border-t border-finops-border pt-4 space-y-2" key={m.username}>
        <div className="flex items-center justify-between"><strong>{m.username}</strong><span className="badge badge-info capitalize">{m.role}</span></div>
        <p className="text-sm text-finops-textMuted">{m.projects.join(', ')}</p>
        <div className="flex gap-4"><button className="btn btn-secondary" onClick={()=>{setEdit(m);setStatus('');}}>Edit access</button>
        <button className="text-sm text-finops-danger" onClick={async()=>{
          if(!confirm('Remove '+m.username+' and delete their local profile?'))return;
          try{await api('members/'+m.username+'/revoke',{});refresh(n=>n+1);setEdit(null);setStatus('Access revoked.');}
          catch(err){setStatus(err.message);}
        }}>Remove</button></div>
      </div>)}
    </section>
    <form key={edit?.username||'new'} className="glass-panel p-6 space-y-4" onSubmit={submit}>
      <h2 className="text-xl font-semibold">{edit?'Edit '+edit.username:'Add member'}</h2>
      {!edit && <>
        <label className="block text-sm">Username<input name="username" required pattern="[a-z0-9][a-z0-9_.\-]{0,39}" placeholder="e.g. storage-team" className="form-control mt-2" autoComplete="off"/></label>
        <label className="block text-sm">Initial password<input name="password" type="password" required minLength={12} maxLength={128} placeholder="12 or more characters" autoComplete="new-password" className="form-control mt-2"/></label>
      </>}
      <label className="block text-sm">Role<select className="form-control mt-2" name="role" defaultValue={edit?.role||'viewer'}><option value="viewer">Viewer</option><option value="analyst">Analyst</option></select></label>
      <fieldset className="space-y-2 text-sm"><legend className="heading-sub">Allowed accounts, projects and subscriptions</legend>
        {team.catalog.length===0 && <p>Upload a billing export to populate the service list.</p>}
        {team.catalog.map(s=><label className="flex items-center gap-2" key={s}><input type="checkbox" name="projects" value={s} defaultChecked={edit?.projects.includes(s)}/>{s}</label>)}
      </fieldset>
      <button className="btn btn-primary">{edit?'Update permissions':'Create account'}</button>
      {edit && <button type="button" className="btn btn-secondary ml-3" onClick={()=>setEdit(null)}>Cancel</button>}
      <p className="text-sm" role="status">{status}</p>
    </form>
  </div>;
}
