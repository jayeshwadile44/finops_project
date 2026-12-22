import { useState } from 'react';
import useReportData from '../../hooks/useReportData';
import { Download, FileText, FileSpreadsheet, FileCode, Presentation, Loader2, AlertCircle } from 'lucide-react';

export default function Reports({ reports, selectedMonth, onChangeMonth }) {
  const { data, loading, error } = useReportData(selectedMonth);
  const [downloading, setDownloading] = useState(null);
  const [downloadError, setDownloadError] = useState(null);

  const handleDownload = async (type) => {
    setDownloading(type);
    setDownloadError(null);
    try {
      // Use standard fetch to handle errors rather than standard anchor
      const url = `/api/reports/${selectedMonth}/download/${type}`;

      const response = await fetch(url);

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `Failed to download ${type.toUpperCase()}`);
      }

      // Extract filename from Content-Disposition if present, or fallback
      let filename = `aws_finops_${selectedMonth}`;
      const contentDisposition = response.headers.get('Content-Disposition');
      if (contentDisposition && contentDisposition.includes('filename=')) {
        filename = contentDisposition.split('filename=')[1].replace(/["']/g, '');
      } else {
        const ext = type === 'ppt' ? 'pptx' : type;
        filename += `.${ext}`;
      }

      // Convert stream to Blob and trigger download
      const blob = await response.blob();
      const blobUrl = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = blobUrl;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(blobUrl);

    } catch (err) {
      console.error('Download error:', err);
      setDownloadError(err.message);
      // Auto-clear error after 4 seconds
      setTimeout(() => setDownloadError(null), 4000);
    } finally {
      setDownloading(null);
    }
  };

  return (
    <div className="space-y-6 slide-up">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row justify-between items-center gap-4 bg-finops-card p-4 rounded-xl border border-finops-border shadow-sm">
        <h2 className="text-xl font-bold text-finops-text flex items-center gap-2">
          <Download className="text-finops-success" /> Generated Reports & Artifacts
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

      {/* Global Error Banner for Downloads */}
      {downloadError && (
        <div className="bg-finops-danger/20 border border-finops-danger text-finops-danger px-4 py-3 rounded-lg flex items-center gap-3 fade-in">
          <AlertCircle size={20} />
          <span className="font-medium">{downloadError}</span>
        </div>
      )}

      {!reports.length && <p>No reports yet. Choose Upload Bill to analyze a statement.</p>}
      {loading && <div className="p-8 text-center animate-pulse text-finops-primary">Fetching report manifests...</div>}
      {error && <div className="p-4 bg-finops-danger/10 border text-finops-danger rounded-lg">Error: {error}</div>}

      {!loading && data && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mt-6">

          <div className="glass-panel p-6 flex flex-col items-center text-center group hover:-translate-y-1 transition-transform">
            <div className="w-16 h-16 rounded-full bg-red-500/10 flex items-center justify-center text-red-500 mb-4 group-hover:scale-110 transition-transform">
              <FileText size={32} />
            </div>
            <h3 className="text-lg font-bold text-finops-text mb-2">Management PDF</h3>
            <p className="text-sm text-finops-textMuted mb-6 flex-1">Executive summary formatted for management review with high-level charts.</p>
            <button
              onClick={() => handleDownload('pdf')}
              disabled={downloading !== null}
              className="btn btn-primary w-full disabled:opacity-50"
            >
              {downloading === 'pdf' ? <><Loader2 size={16} className="animate-spin" /> Fetching...</> : <><Download size={16} /> Download PDF</>}
            </button>
          </div>

          <div className="glass-panel p-6 flex flex-col items-center text-center group hover:-translate-y-1 transition-transform">
            <div className="w-16 h-16 rounded-full bg-orange-500/10 flex items-center justify-center text-orange-500 mb-4 group-hover:scale-110 transition-transform">
              <Presentation size={32} />
            </div>
            <h3 className="text-lg font-bold text-finops-text mb-2">Presentation Deck</h3>
            <p className="text-sm text-finops-textMuted mb-6 flex-1">A PowerPoint presentation ready for the monthly FinOps steering committee.</p>
            <button
              onClick={() => handleDownload('ppt')}
              disabled={downloading !== null}
              className="btn btn-secondary w-full disabled:opacity-50"
            >
              {downloading === 'ppt' ? <><Loader2 size={16} className="animate-spin" /> Fetching...</> : <><Download size={16} /> Download PPTX</>}
            </button>
          </div>

          <div className="glass-panel p-6 flex flex-col items-center text-center group hover:-translate-y-1 transition-transform">
            <div className="w-16 h-16 rounded-full bg-blue-500/10 flex items-center justify-center text-blue-500 mb-4 group-hover:scale-110 transition-transform">
              <FileSpreadsheet size={32} />
            </div>
            <h3 className="text-lg font-bold text-finops-text mb-2">Markdown Report</h3>
            <p className="text-sm text-finops-textMuted mb-6 flex-1">Detailed text-based report suitable for keeping in internal wikis or repositories.</p>
            <button
              onClick={() => handleDownload('md')}
              disabled={downloading !== null}
              className="btn btn-secondary w-full disabled:opacity-50"
            >
              {downloading === 'md' ? <><Loader2 size={16} className="animate-spin" /> Fetching...</> : <><Download size={16} /> Download Markdown</>}
            </button>
          </div>

          <div className="glass-panel p-6 flex flex-col items-center text-center group hover:-translate-y-1 transition-transform">
            <div className="w-16 h-16 rounded-full bg-gray-500/10 flex items-center justify-center text-gray-400 mb-4 group-hover:scale-110 transition-transform">
              <FileCode size={32} />
            </div>
            <h3 className="text-lg font-bold text-finops-text mb-2">Raw Analysis Data</h3>
            <p className="text-sm text-finops-textMuted mb-6 flex-1">Full dataset in JSON format for custom integrations or extended querying.</p>
            <button
              onClick={() => handleDownload('json')}
              disabled={downloading !== null}
              className="btn btn-secondary w-full disabled:opacity-50"
            >
              {downloading === 'json' ? <><Loader2 size={16} className="animate-spin" /> Fetching...</> : <><Download size={16} /> Download JSON</>}
            </button>
          </div>

        </div>
      )}
    </div>
  );
}
