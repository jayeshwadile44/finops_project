import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import useReportData from '../../hooks/useReportData';
import { DollarSign, TrendingUp, AlertCircle, Activity, Lightbulb } from 'lucide-react';

const COLORS = ['#2563EB', '#06B6D4', '#8B5CF6', '#10B981', '#F59E0B', '#EF4444', '#EC4899', '#6366F1'];

export default function Overview({ reports, selectedMonth, onChangeMonth }) {
  const { data, loading, error } = useReportData(selectedMonth);

  if (reports.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center p-12 glass-panel mt-10">
        <Activity size={48} className="text-finops-borderHighlight mb-4" />
        <h3 className="text-xl font-semibold mb-2">No Data Available</h3>
        <p className="text-finops-textMuted">Please navigate to 'Upload Bill' to upload an AWS Invoice PDF and begin.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header Controls */}
      <div className="flex flex-col md:flex-row justify-between items-center gap-4 bg-finops-card p-4 rounded-xl border border-finops-border shadow-sm">
        <h2 className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-cyan-300">
          Executive Summary
        </h2>
        <div className="flex items-center gap-3">
          <label className="text-sm text-finops-textMuted font-medium">Billing Period:</label>
          <select 
            className="form-control py-1.5 w-40 text-sm" 
            value={selectedMonth || ''} 
            onChange={e => onChangeMonth(e.target.value)}
          >
            {reports.map(m => <option key={m} value={m}>{m}</option>)}
          </select>
        </div>
      </div>

      {loading && <div className="p-8 text-center animate-pulse text-finops-primary">Analyzing billing data...</div>}
      {error && <div className="p-4 bg-finops-danger/10 border border-finops-danger/30 text-finops-danger rounded-lg">Error: {error}</div>}

      {!loading && data && (
        <>
          {/* KPI Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 slide-up" style={{ animationDelay: '0.1s' }}>
            <div className="glass-panel p-5 relative overflow-hidden group">
              <div className="absolute -right-4 -top-4 w-24 h-24 bg-finops-primary/10 rounded-full blur-xl group-hover:bg-finops-primary/20 transition-all"></div>
              <p className="heading-sub">Total Spend (USD)</p>
              <h3 className="text-3xl font-bold text-white flex items-center gap-2">
                ${data.billing_summary.total_usd.toLocaleString(undefined, { minimumFractionDigits: 2 })}
              </h3>
            </div>
            
            <div className="glass-panel p-5 relative overflow-hidden group">
              <div className="absolute -right-4 -top-4 w-24 h-24 bg-finops-success/10 rounded-full blur-xl group-hover:bg-finops-success/20 transition-all"></div>
              <p className="heading-sub">Total Spend (INR)</p>
              <h3 className="text-3xl font-bold text-white flex items-center gap-2">
                ₹{data.billing_summary.total_inr.toLocaleString(undefined, { minimumFractionDigits: 2 })}
              </h3>
            </div>

            <div className="glass-panel p-5 relative overflow-hidden group">
              <div className="absolute -right-4 -top-4 w-24 h-24 bg-finops-warning/10 rounded-full blur-xl group-hover:bg-finops-warning/20 transition-all"></div>
              <p className="heading-sub">Cost Trends</p>
              <div className="flex items-end gap-2">
                <TrendingUp size={28} className="text-finops-warning" />
                <span className="text-sm text-finops-textMuted mb-1 line-clamp-1">
                  View Observations
                </span>
              </div>
            </div>

            <div className="glass-panel p-5 relative overflow-hidden group">
              <div className="absolute -right-4 -top-4 w-24 h-24 bg-finops-accent/10 rounded-full blur-xl group-hover:bg-finops-accent/20 transition-all"></div>
              <p className="heading-sub">Account Number</p>
              <h3 className="text-2xl font-bold text-white mt-1">
                {data.billing_summary.account_number}
              </h3>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 slide-up" style={{ animationDelay: '0.2s' }}>
            
            {/* Top Services Chart */}
            <div className="glass-panel p-6 lg:col-span-2">
              <h3 className="text-lg font-semibold mb-4 text-white">Top Spending Services</h3>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.top_services.slice(0, 7)} margin={{ top: 10, right: 10, left: -20, bottom: 25 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#2A3653" vertical={false} />
                    <XAxis 
                      dataKey="service_name" 
                      stroke="#94A3B8" 
                      fontSize={12} 
                      tickMargin={10}
                      angle={-25}
                      textAnchor="end"
                      height={50}
                    />
                    <YAxis stroke="#94A3B8" fontSize={12} tickFormatter={(val) => `$${val}`} />
                    <Tooltip 
                      cursor={{fill: 'rgba(255,255,255,0.05)'}}
                      contentStyle={{ backgroundColor: 'var(--color-card)', borderColor: 'var(--color-border)', borderRadius: '8px' }}
                      itemStyle={{ color: 'var(--color-text)' }}
                    />
                    <Bar dataKey="total_usd" fill="url(#colorUv)" radius={[4, 4, 0, 0]}>
                      {data.top_services.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* AI Insights Panel */}
            <div className="glass-panel p-6 flex flex-col">
              <div className="flex items-center gap-2 mb-4">
                <Lightbulb size={20} className="text-finops-accent" />
                <h3 className="text-lg font-semibold text-white">FinOps Insights</h3>
              </div>
              
              <div className="flex-1 overflow-y-auto pr-2 space-y-4">
                {data.month_over_month_observations && data.month_over_month_observations.length > 0 ? (
                  data.month_over_month_observations.map((obs, idx) => (
                    <div key={idx} className="bg-finops-bg/50 border border-finops-border p-3 rounded-lg text-sm text-finops-text">
                      <p className="leading-relaxed">{obs}</p>
                    </div>
                  ))
                ) : (
                  <div className="text-center py-8 text-finops-textMuted text-sm">
                    Upload consecutive months to see AI-driven historical comparison insights.
                  </div>
                )}

                {data.recommendations && data.recommendations.length > 0 && (
                  <div className="mt-4 pt-4 border-t border-finops-border">
                    <p className="text-xs font-semibold text-finops-textMuted uppercase mb-3">Top Actionable Item</p>
                    <div className="flex gap-3">
                      <AlertCircle className="text-finops-warning shrink-0" size={18} />
                      <p className="text-sm text-finops-text">
                        {data.recommendations[0].message}
                      </p>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
