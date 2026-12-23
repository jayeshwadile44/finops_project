import { useEffect, useState } from 'react';
import { Link, Outlet, useLocation } from 'react-router-dom';
import { Activity, FileDown, LayoutDashboard, ListChecks, Menu, Moon, Search, ShieldCheck, Sun, UploadCloud, History } from 'lucide-react';
import { AccountMenu } from './Account';
import { useTheme } from '../context/theme';

export default function Layout({ user, health }) {
  const { pathname, search } = useLocation();
  const { theme, changeTheme } = useTheme();
  const [open, setOpen] = useState(false);
  const owner = user.role === 'owner';
  const groups = [
    ['Monitor', [['/', 'Overview', LayoutDashboard], ['/explorer', 'Cost explorer', Search], ['/history', 'Bill history', History]]],
    ['Optimize', user.role !== 'viewer' ? [['/actions', 'Action plan', ListChecks]] : []],
    ['Data', owner ? [['/upload', 'Upload bills', UploadCloud], ['/reports', 'Reports', FileDown]] : []],
    ['Admin', owner ? [['/access', 'Team access', ShieldCheck]] : []],
  ].filter(([, items]) => items.length);
  const title = groups.flatMap(g => g[1]).find(i => i[0] === pathname)?.[1] || 'Profile';

  useEffect(() => {
    const timer = setInterval(async () => {
      try {
        const res = await fetch('/api/me');
        if (res.status === 401) return window.location.replace('/');
        if (!res.ok) return;
        const next = await res.json();
        if (next.role !== user.role || JSON.stringify(next.projects) !== JSON.stringify(user.projects)) window.location.replace('/');
      } catch { /* server stopped; the next action will say so */ }
    }, 15000);
    return () => clearInterval(timer);
  }, [user]);

  return <div className="shell">
    <aside className={open ? 'open' : ''}>
      <Link to="/" className="brand" onClick={() => setOpen(false)}>
        <span><Activity size={18} /></span><div>CloudPulse<small>{health.title} FinOps</small></div>
      </Link>
      <nav>{groups.map(([name, items]) => <div key={name}>
        <p>{name}</p>
        {items.map(([path, text, icon]) => { const Icon = icon; return <Link key={path} to={{ pathname: path, search }} onClick={() => setOpen(false)}
          aria-current={pathname === path ? 'page' : undefined}><Icon size={17} />{text}</Link>; })}
      </div>)}</nav>
      <div className="side-foot"><i />{health.demo ? 'Demo data (fictional)' : 'Local workspace'}</div>
    </aside>
    {open && <button className="scrim" aria-label="Close menu" onClick={() => setOpen(false)} />}
    <div className="main">
      <header className="topbar">
        <button type="button" className="icon-btn menu-btn" aria-label="Open menu" onClick={() => setOpen(true)}><Menu size={18} /></button>
        <h1>{title}</h1>
        <div className="top-right">
          {owner && pathname !== '/upload' && <Link to="/upload" className="btn btn-primary top-upload"><UploadCloud size={15} /> Upload bill</Link>}
          <button type="button" className="theme-toggle" onClick={() => changeTheme(theme === 'dark' ? 'light' : 'dark')}
            aria-label={'Switch to ' + (theme === 'dark' ? 'light' : 'dark') + ' mode'}>
            {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}<span>{theme === 'dark' ? 'Light' : 'Dark'}</span>
          </button>
          <AccountMenu user={user} />
        </div>
      </header>
      <main><Outlet /></main>
    </div>
  </div>;
}
