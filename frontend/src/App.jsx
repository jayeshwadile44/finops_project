import { useState, useEffect, lazy, Suspense } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import { ThemeProvider } from './context/ThemeContext';
import { Access, Login, Profile } from './components/Account';

const Workspace = lazy(() => import('./components/Workspace'));

function App() {
  const [user, update] = useState();
  const [health, setHealth] = useState();
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    fetch('/api/health').then(r => r.json()).then(info => {
      document.documentElement.style.setProperty('--accent', info.accent);
      setHealth(info);
    }).catch(() => setFailed(true));
    fetch('/api/me').then(async r => {
      if (r.status === 401) return update(null);
      if (!r.ok) throw new Error();
      update(await r.json());
    }).catch(() => setFailed(true));
  }, []);
  if (failed) return <p role="alert" className="boot">Could not connect. Check that the server is running, then reload.</p>;
  if (user === undefined || !health) return <p className="boot">Loading CloudPulse…</p>;
  if (!user) return <ThemeProvider username="signin"><Login /></ThemeProvider>;
  const pages = ['/', '/explorer', '/history'];
  if (user.role !== 'viewer') pages.push('/actions');
  if (user.role === 'owner') pages.push('/upload', '/reports');
  const page = <Suspense fallback={<p className="muted">Loading…</p>}><Workspace user={user} health={health} /></Suspense>;
  return <ThemeProvider username={user.username}>
    <BrowserRouter>
      <Routes>
        <Route element={<Layout user={user} health={health} />}>
          {pages.map(path => <Route key={path} path={path} element={page} />)}
          <Route path="/profile" element={<Profile user={user} update={update} />} />
          {user.role === 'owner' && <Route path="/access" element={<Access user={user} update={update} />} />}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </ThemeProvider>;
}

export default App;
