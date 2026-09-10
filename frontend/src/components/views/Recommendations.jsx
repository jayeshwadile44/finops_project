import useReportData from '../../hooks/useReportData';
import { Target, Zap, AlertTriangle, Info } from 'lucide-react';

export default function Recommendations({ reports, selectedMonth, onChangeMonth }) {
  const { data, loading, error } = useReportData(selectedMonth);

  const getPriorityIcon = (priority) => {
    switch (priority?.toUpperCase()) {
      case 'HIGH': return <AlertTriangle className="text-finops-danger" size={24} />;
      case 'MEDIUM': return <Zap className="text-finops-warning" size={24} />;
      case 'LOW':
      default: return <Info className="text-finops-primary" size={24} />;
    }
  };

  const getPriorityBadgeClass = (priority) => {
    switch (priority?.toUpperCase()) {
      case 'HIGH': return 'badge-danger';
      case 'MEDIUM': return 'badge-warning';
      default: return 'badge-info';
    }
  };

  return (
    <div className="space-y-6 slide-up">
      <div className="flex flex-col md:flex-row justify-between items-center gap-4 bg-finops-card p-4 rounded-xl border border-finops-border shadow-sm">
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <Target className="text-finops-accent" /> Optimization Recommendations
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

      {loading && <div className="p-8 text-center animate-pulse text-finops-primary">Analyzing recommendations...</div>}
      {error && <div className="p-4 bg-finops-danger/10 border text-finops-danger rounded-lg">Error: {error}</div>}

      {!loading && data && (
        <>
          {data.recommendations && data.recommendations.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {data.recommendations.map((rec, idx) => (
                <div key={idx} className="glass-panel p-5 flex gap-4 hover:border-finops-borderHighlight transition-all">
                  <div className="mt-1">
                    {getPriorityIcon(rec.priority)}
                  </div>
                  <div className="flex-1">
                    <div className="flex justify-between items-start mb-2">
                      <h4 className="font-semibold text-finops-text text-lg">{rec.category}</h4>
                      <span className={`badge ${getPriorityBadgeClass(rec.priority)} capitalize`}>
                        {rec.priority} Priority
                      </span>
                    </div>
                    <p className="text-finops-textMuted text-sm leading-relaxed">
                      {rec.message}
                    </p>
                    <div className="mt-4 pt-4 border-t border-finops-border/50 flex gap-2">
                      <button className="btn btn-secondary py-1.5 px-3 text-xs">View Affected Resources</button>
                      <button className="btn btn-primary py-1.5 px-3 text-xs">Acknowledge</button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="glass-panel p-12 text-center flex flex-col items-center">
              <div className="w-16 h-16 bg-finops-success/10 text-finops-success rounded-full flex items-center justify-center mb-4">
                <Target size={32} />
              </div>
              <h3 className="text-xl font-bold text-white mb-2">Highly Optimized!</h3>
              <p className="text-finops-textMuted max-w-md">We didn't find any actionable cost optimization recommendations for this billing period.</p>
            </div>
          )}
        </>
      )}
    </div>
  );
}
