import { useState, useEffect, lazy, Suspense } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
const Overview = lazy(() => import('./components/views/Overview'));
import Analysis from './components/views/Analysis';
import Recommendations from './components/views/Recommendations';
import Reports from './components/views/Reports';
import Settings from './components/views/Settings';
import Uploader from './components/Uploader';
import { ThemeProvider } from './context/ThemeContext';

import { Access, Login, Profile } from './components/Account';

function App() {
  const [user,update]=useState();
  const [failed,setFailed]=useState(false);
  useEffect(()=>{
    fetch('/api/me').then(async r=>{
      if(r.status===401) return update(null);
      if(!r.ok) throw new Error();
      update(await r.json());
    }).catch(()=>setFailed(true));
  },[]);
  if(failed) return <p role="alert">Could not connect. Check the server and reload.</p>;
  if(user===undefined) return <p>Loading CloudPulse...</p>;
  if(!user) return <Login/>;
  return <Workspace user={user} update={update}/>;
}

function Workspace({user,update}) {
  const [reports, setReports] = useState([]);
  const [selectedMonth, setSelectedMonth] = useState(null);

  const [error, setError] = useState('');
  const [revision, refresh] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    fetch('/api/reports', {signal: controller.signal})
      .then(res => {
        if (!res.ok) throw new Error('Could not load reports');
        return res.json();
      })
      .then(({months}) => {
        setReports(months);
        setSelectedMonth(current => current || months.at(-1));
        setError('');
      }).catch(err => {
        if (err.name !== 'AbortError') setError('Could not load reports. Check the server and refresh.');
      });
    return () => controller.abort();
  }, [revision]);

  return (
    <ThemeProvider username={user.username}>
      <BrowserRouter>
        {error && <p role="alert">{error}</p>}
        <Suspense fallback={<p>Loading dashboard...</p>}>
        <Routes>
          <Route path="/" element={<Layout user={user} />}>
          <Route index element={
            <Overview user={user}
              reports={reports}
              selectedMonth={selectedMonth}
              onChangeMonth={setSelectedMonth}
            />
          } />
          <Route path="analysis" element={
            <Analysis
              reports={reports}
              selectedMonth={selectedMonth}
              onChangeMonth={setSelectedMonth}
            />
          } />
          {user.role!=='viewer' && <Route path="recommendations"  element={
            <Recommendations
              reports={reports}
              selectedMonth={selectedMonth}
              onChangeMonth={setSelectedMonth}
            />
          } />
          }
          {user.role==="owner" && <Route path="reports" element={
            <Reports
              reports={reports}
              selectedMonth={selectedMonth}
              onChangeMonth={setSelectedMonth}
            />
          } />
          }
          {user.role==="owner" && <Route path="upload" element={
            <Uploader
              onUploadSuccess={(month) => {
                refresh(n => n+1);
                setSelectedMonth(month);
              }}
            />
          } />
          }
          <Route path="profile" element={<Profile user={user} update={update}/>} />
          {user.role==="owner" && <Route path="access" element={<Access user={user} update={update}/>} />}
          <Route path="settings" element={<Settings />} />
          <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
        </Suspense>
      </BrowserRouter>
    </ThemeProvider>
  );
}

export default App;
