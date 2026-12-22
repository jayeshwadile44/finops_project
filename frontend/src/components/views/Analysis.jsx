import useReportData from '../../hooks/useReportData';
import { Layers } from 'lucide-react';

export default function Analysis({ reports, selectedMonth, onChangeMonth }) {
  const { data, loading, error } = useReportData(selectedMonth);

  return (
    <div className="space-y-6 slide-up">
      <div className="flex flex-col md:flex-row justify-between items-center gap-4 bg-finops-card p-4 rounded-xl border border-finops-border shadow-sm">
        <h2 className="text-xl font-bold text-finops-text flex items-center gap-2">
          <Layers className="text-finops-primary" /> Cost Analysis Details
        </h2>
        <div className="flex items-center gap-3">
          <label className="text-sm text-finops-textMuted font-medium">Billing Period:</label>
          <select aria-label="Billing period"
            className="form-control py-1.5 w-40 text-sm"
            value={selectedMonth || ''}
            onChange={e => onChangeMonth(e.target.value)}
          >
            {reports.map(m => <option key={m} value={m}>{m}</option>)}
          </select>
        </div>
      </div>

      {!reports.length && <p>No reports yet. Choose Upload Bill to analyze a statement.</p>}
      {loading && <div className="p-8 text-center animate-pulse text-finops-primary">Loading service breakdown...</div>}
      {error && <div className="p-4 bg-finops-danger/10 border text-finops-danger rounded-lg">Error: {error}</div>}

      {!loading && data && data.top_services && (
        <div className="glass-panel overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-finops-bg/80 border-b border-finops-border text-finops-textMuted font-semibold">
                <tr>
                  <th className="px-6 py-4 rounded-tl-xl whitespace-nowrap">Service Name</th>
                  <th className="px-6 py-4 text-right whitespace-nowrap">Cost (USD)</th>
                  <th className="px-6 py-4 text-right whitespace-nowrap">% of Total Spend</th>
                  <th className="px-6 py-4 rounded-tr-xl">Impact Graph</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-finops-border/50">
                {[...data.top_services, ...data.zero_cost_services].map((service, idx) => (
                  <tr key={idx} className="hover:bg-white/[0.02] transition-colors">
                    <td className="px-6 py-4 font-medium text-finops-text">{service.service_name}</td>
                    <td className="px-6 py-4 text-right font-mono">${service.total_usd.toLocaleString(undefined, {minimumFractionDigits: 2})}</td>
                    <td className="px-6 py-4 text-right">
                      <span className="badge badge-info">{service.percentage_of_total}%</span>
                    </td>
                    <td className="px-6 py-4 w-1/4">
                      <div className="h-2 w-full bg-finops-bg rounded-full overflow-hidden">
                        <div
                          className="h-full bg-gradient-to-r from-finops-primary to-finops-accent rounded-full"
                          style={{ width: `${service.percentage_of_total}%` }}
                        ></div>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
