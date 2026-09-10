import { useState, useEffect } from 'react'

export default function Dashboard({ reports, selectedMonth, onChangeMonth }) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (selectedMonth) {
      fetchReportData(selectedMonth)
    }
  }, [selectedMonth])

  const fetchReportData = async (month) => {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch(`http://localhost:8000/api/reports/${month}`)
      if (!res.ok) throw new Error("Failed to load report data")
      const json = await res.json()
      setData(json)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  if (reports.length === 0) {
    return (
      <div className="glass-panel fade-in" style={{ textAlign: 'center', padding: '60px' }}>
        <h3>No Reports Available</h3>
        <p>Please upload an AWS Invoice PDF to begin analysis.</p>
      </div>
    )
  }

  return (
    <div className="fade-in">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <h2>Billing Analysis Dashboard</h2>
        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          <span>Select Month:</span>
          <select 
            className="form-control" 
            value={selectedMonth || ''} 
            onChange={e => onChangeMonth(e.target.value)}
            style={{ width: '150px' }}
          >
            {reports.map(m => <option key={m} value={m}>{m}</option>)}
          </select>
        </div>
      </div>

      {loading && <p>Loading analytical data for {selectedMonth}...</p>}
      {error && <p style={{ color: 'var(--danger)' }}>{error}</p>}

      {!loading && data && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          
          {/* Summary Cards */}
          <div className="grid-cards">
            <div className="glass-panel">
              <h4 style={{ color: 'var(--text-secondary)' }}>Total Spend (USD)</h4>
              <p style={{ fontSize: '2.5rem', fontWeight: 'bold', color: 'var(--text-primary)', margin: '10px 0' }}>
                ${data.billing_summary.total_usd.toLocaleString(undefined, { minimumFractionDigits: 2 })}
              </p>
            </div>
            
            <div className="glass-panel">
              <h4 style={{ color: 'var(--text-secondary)' }}>Total Spend (INR)</h4>
              <p style={{ fontSize: '2.5rem', fontWeight: 'bold', color: 'var(--text-primary)', margin: '10px 0' }}>
                ₹{data.billing_summary.total_inr.toLocaleString(undefined, { minimumFractionDigits: 2 })}
              </p>
            </div>

            <div className="glass-panel">
              <h4 style={{ color: 'var(--text-secondary)' }}>Account Number</h4>
              <p style={{ fontSize: '1.5rem', fontWeight: '600', color: 'var(--text-primary)', margin: '10px 0' }}>
                {data.billing_summary.account_number}
              </p>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
            {/* Top Services */}
            <div className="glass-panel">
              <h3>Top Spending Services</h3>
              <div style={{ marginTop: '16px' }}>
                {data.top_services.slice(0, 5).map(service => (
                  <div key={service.name} style={{ marginBottom: '12px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                      <span style={{ fontWeight: '500' }}>{service.name}</span>
                      <span>${service.amount}</span>
                    </div>
                    <div style={{ width: '100%', height: '8px', background: 'rgba(255,255,255,0.1)', borderRadius: '4px', overflow: 'hidden' }}>
                      <div style={{ 
                        height: '100%', 
                        background: 'var(--primary)', 
                        width: `${service.percentage_of_total}%` 
                      }}></div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Downloads */}
            <div className="glass-panel">
              <h3>Generated Reports & Artifacts</h3>
              <p style={{ marginBottom: '20px' }}>Download the processed outputs for offline viewing or management presentations.</p>
              
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <a href={`http://localhost:8000/api/reports/${selectedMonth}/download/pdf`} className="btn btn-primary" download>
                  Download PDF Report
                </a>
                <a href={`http://localhost:8000/api/reports/${selectedMonth}/download/ppt`} className="btn btn-secondary" download>
                  Download PPTX
                </a>
                <a href={`http://localhost:8000/api/reports/${selectedMonth}/download/md`} className="btn btn-secondary" download>
                  Download Markdown
                </a>
                <a href={`http://localhost:8000/api/reports/${selectedMonth}/download/json`} className="btn btn-secondary" download>
                  Raw JSON Data
                </a>
              </div>
            </div>

          </div>

          {/* AI Recommendations */}
          <div className="glass-panel">
            <h3>Automated Recommendations</h3>
            <div style={{ marginTop: '16px' }}>
              {data.recommendations && data.recommendations.length > 0 ? (
                <ul style={{ paddingLeft: '20px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  {data.recommendations.map((rec, idx) => (
                    <li key={idx} style={{ color: 'var(--text-secondary)' }}>
                      <strong style={{ color: 'var(--text-primary)' }}>{rec.category}: </strong>
                      {rec.message} <span style={{ color: 'var(--warning)' }}>[{rec.priority} PRIORITY]</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p>No actionable recommendations for this period.</p>
              )}
            </div>
          </div>
          
          {/* History Observations */}
          <div className="glass-panel">
            <h3>Historical Comparison</h3>
            <div style={{ marginTop: '16px' }}>
              {data.month_over_month_observations && data.month_over_month_observations.length > 0 ? (
                <ul style={{ paddingLeft: '20px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {data.month_over_month_observations.map((obs, idx) => (
                    <li key={idx} style={{ color: 'var(--text-secondary)' }}>{obs}</li>
                  ))}
                </ul>
              ) : (
                <p style={{ color: 'var(--text-secondary)' }}>Not enough historical data to compare against yet. Upload another month's bill to see trends.</p>
              )}
            </div>
          </div>

          
        </div>
      )}
    </div>
  )
}
