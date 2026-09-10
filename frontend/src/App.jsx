import { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import Overview from './components/views/Overview';
import Analysis from './components/views/Analysis';
import Recommendations from './components/views/Recommendations';
import Reports from './components/views/Reports';
import Settings from './components/views/Settings';
import Uploader from './components/Uploader';
import { ThemeProvider } from './context/ThemeContext';

function App() {
  const [reports, setReports] = useState([]);
  const [selectedMonth, setSelectedMonth] = useState(null);

  const fetchReports = async () => {
    try {
      const res = await fetch('/api/reports');
      if (res.ok) {
        const data = await res.json();
        setReports(data.months);
        if (data.months.length > 0 && !selectedMonth) {
          // Default to latest
          setSelectedMonth(data.months[data.months.length - 1]);
        }
      }
    } catch (e) {
      console.error("Failed to fetch reports", e);
    }
  };

  useEffect(() => {
    fetchReports();
  }, []);

  return (
    <ThemeProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Layout />}>
          <Route index element={
            <Overview 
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
          <Route path="recommendations" element={
            <Recommendations 
              reports={reports} 
              selectedMonth={selectedMonth} 
              onChangeMonth={setSelectedMonth} 
            />
          } />
          <Route path="reports" element={
            <Reports 
              reports={reports} 
              selectedMonth={selectedMonth} 
              onChangeMonth={setSelectedMonth} 
            />
          } />
          <Route path="upload" element={
            <Uploader 
              onUploadSuccess={(month) => {
                fetchReports();
                setSelectedMonth(month);
              }} 
            />
          } />
          <Route path="settings" element={<Settings />} />
          <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  );
}

export default App;
