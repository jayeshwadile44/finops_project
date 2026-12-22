import { useState, useEffect, lazy, Suspense } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
const Board = lazy(() => import('./components/Board'));
import Settings from './components/views/Settings';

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
  const pages=['/', '/analysis','/usage'];
  if(user.role!=='viewer') pages.push('/recommendations','/optimize');
  if(user.role==='owner') pages.push('/reports','/upload');
  return <ThemeProvider username={user.username}>
    <BrowserRouter>
      <Routes>
        <Route element={<Layout user={user}/>}>
          {pages.map(path=><Route key={path} path={path} element={<Suspense fallback={<p>Loading costs...</p>}><Board user={user}/></Suspense>}/>)}
          <Route path="/profile" element={<Profile user={user} update={update}/>}/>
          {user.role==='owner' && <Route path="/access" element={<Access user={user} update={update}/>}/>}
          <Route path="/settings" element={<Settings/>}/>
          <Route path="*" element={<Navigate to="/" replace/>}/>
        </Route>
      </Routes>
    </BrowserRouter>
  </ThemeProvider>;
}

export default App;
