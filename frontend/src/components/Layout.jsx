import { AccountMenu } from './Account';
import { Outlet, Link, useLocation } from 'react-router-dom';
import {
  BarChart3,
  UploadCloud,
  PieChart,
  Lightbulb,
  Download,
  Settings,
  Activity
} from 'lucide-react';
import { useState, useEffect } from 'react';

export default function Layout({user}) {
  const location = useLocation();
  const [healthInfo, setHealthInfo] = useState(null);

  useEffect(() => {
    const fetchHealth = async () => {
      try {
        const res = await fetch('/api/health');
        if (!res.ok) throw new Error("Offline");
        if (res.ok) {
          const data = await res.json();
          setHealthInfo(data);
        }
      } catch (e) {
        setHealthInfo(null);
        console.error("Backend not reachable", e);
      }
    };
    fetchHealth();

    // Poll every 10 seconds
    const interval = setInterval(async () => {
      fetchHealth();
      try {
        const res = await fetch('/api/me');
        if(res.status===401) return window.location.replace('/');
        if(!res.ok) return;
        const next=await res.json();
        if(next.username!==user.username || next.role!==user.role || JSON.stringify(next.services)!==JSON.stringify(user.services)) window.location.replace('/');
      } catch { /* health indicator reports connectivity */ }
    }, 15000);
    return () => clearInterval(interval);
  }, [user]);

  const navigation = [
    { name: 'Dashboard', path: '/', icon: BarChart3 },
    { name: 'Analysis', path: '/analysis', icon: PieChart },
    { name: 'Recommendations', path: '/recommendations', icon: Lightbulb },
    { name: 'Upload Bill', path: '/upload', icon: UploadCloud },
    { name: 'Reports', path: '/reports', icon: Download },
  ].filter(item => user.role === 'owner' ||
    !['/upload','/reports'].includes(item.path) && (user.role==='analyst' || item.path!=='/recommendations'));

  return (
    <div className="flex h-screen bg-finops-bg overflow-hidden flex-col md:flex-row">

      {/* Sidebar Navigation */}
      <aside className="w-full md:w-64 bg-finops-card border-r border-finops-border flex-shrink-0 flex flex-col">
        {/* Logo Area */}
        <div className="h-16 flex items-center px-6 border-b border-finops-border">
          <a href="/" aria-label="CloudPulse - refresh dashboard" className="flex items-center gap-2 text-finops-text font-bold text-lg">
            <div className="w-8 h-8 rounded bg-gradient-to-br from-finops-primary to-finops-accent flex items-center justify-center shadow-glow">
              <Activity size={18} className="text-white" />
            </div>
            CloudPulse
          </a>
        </div>

        {/* Nav Links */}
        <nav className="flex overflow-x-auto md:block md:py-6 p-2 md:flex-1 md:space-y-1 whitespace-nowrap">
          {navigation.map((item) => {
            const isActive = location.pathname === item.path;
            const Icon = item.icon;
            return (
              <Link
                key={item.name}
                to={item.path}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all duration-200 ${
                  isActive
                  ? 'bg-finops-primary/10 text-finops-primary border border-finops-primary/20 shadow-[inset_0px_0px_10px_rgba(37,99,235,0.1)]'
                  : 'text-finops-textMuted hover:text-finops-text hover:bg-finops-border/50'
                }`}
              >
                <Icon size={18} className={isActive ? 'text-finops-primary' : 'text-finops-textMuted'} />
                <span className="font-medium text-sm">{item.name}</span>
              </Link>
            )
          })}
        </nav>

        {/* Bottom Status / Settings area */}
        <div className="absolute right-2 top-2 md:static md:p-4 md:border-t border-finops-border">
          <Link to="/settings" className={`flex items-center gap-3 px-3 py-2 text-sm transition-colors w-full rounded-lg ${location.pathname === '/settings' ? 'bg-finops-primary/10 text-finops-primary border border-finops-primary/20' : 'text-finops-textMuted hover:text-finops-text hover:bg-finops-border/50'}`}>
            <Settings size={18} className={location.pathname === '/settings' ? 'text-finops-primary' : ''} />
            Settings
          </Link>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Topbar */}
        <header className="h-16 glass-panel overflow-visible border-x-0 border-t-0 rounded-none flex items-center justify-between px-6 z-10 flex-shrink-0">
          <h1 className="text-lg font-semibold text-finops-text capitalize">
            {location.pathname === '/' ? 'Dashboard Overview' : location.pathname === '/access' ? 'Team access' : location.pathname.substring(1).replace('-', ' ')}
          </h1>

          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-finops-bg border border-finops-border">
              <div className={`w-2.5 h-2.5 rounded-full ${healthInfo ? 'bg-finops-success shadow-[0_0_8px_rgba(16,185,129,0.5)]' : 'bg-finops-danger'} animate-pulse`}></div>
              <span className="text-xs font-medium text-finops-textMuted">
                {healthInfo ? 'Connected' : 'Offline'}
              </span>
            </div>

            <AccountMenu user={user}/>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 overflow-y-auto p-4 md:p-8">
          <div className="max-w-[1500px] mx-auto space-y-6 fade-in">
            {healthInfo?.demo && <p className="text-xs text-finops-accent">Demo workspace &middot; Synthetic statements only</p>}
            {user.role !== 'owner' && <div className="text-sm text-finops-textMuted break-words">Assigned services &middot; {user.services.join(', ')}</div>}
            <Outlet />
          </div>
        </main>
      </div>

    </div>
  );
}
