import { useState, useEffect } from 'react';

export default function useReportData(selectedMonth) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!selectedMonth) return;

    let isMounted = true;
    const fetchReportData = async () => {
      setLoading(true);
      setError(null);
      try {
        const baseUrl = import.meta.env.VITE_API_BASE_URL || '';
        const res = await fetch(`${baseUrl}/api/reports/${selectedMonth}`);
        if (!res.ok) throw new Error("Failed to load report data");
        const json = await res.json();
        if (isMounted) setData(json);
      } catch (err) {
        if (isMounted) setError(err.message);
      } finally {
        if (isMounted) setLoading(false);
      }
    };

    fetchReportData();
    return () => { isMounted = false; };
  }, [selectedMonth]);

  return { data, loading, error };
}
