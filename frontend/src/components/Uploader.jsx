import { useState, useRef } from 'react';
import { UploadCloud, FileType, CheckCircle, Loader2 } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

export default function Uploader({ onUploadSuccess }) {
  const [file, setFile] = useState(null);
  const [month, setMonth] = useState('');
  const [status, setStatus] = useState('IDLE'); // IDLE, UPLOADING, PROCESSING, SUCCESS, ERROR
  const [error, setError] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const inputRef = useRef(null);
  const navigate = useNavigate();

  const handleDrag = function(e) {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const processFile = (selectedFile) => {
    setFile(selectedFile);
    const match = selectedFile.name.match(/(\d{4}-\d{2})/);
    if (match) {
      setMonth(match[1]);
    }
  };

  const handleDrop = function(e) {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      processFile(e.dataTransfer.files[0]);
    }
  };

  const handleChange = function(e) {
    e.preventDefault();
    if (e.target.files && e.target.files[0]) {
      processFile(e.target.files[0]);
    }
  };

  const handleUploadAndProcess = async (e) => {
    e.preventDefault();
    if (!file) {
      setError("Please select a PDF file.");
      return;
    }

    setStatus('UPLOADING');
    setError(null);

    const formData = new FormData();
    formData.append('file', file);
    if (month) formData.append('month', month);

    try {
      const baseUrl = import.meta.env.VITE_API_BASE_URL || '';
      // 1. Upload
      const upRes = await fetch(`${baseUrl}/api/upload`, { method: 'POST', body: formData });
      const upData = await upRes.json();
      if (!upRes.ok) throw new Error(upData.detail || "Upload failed");

      const targetMonth = upData.month || month;

      // 2. Process
      setStatus('PROCESSING');
      const procData = new FormData();
      procData.append('month', targetMonth);
      const baseUrl2 = import.meta.env.VITE_API_BASE_URL || '';
      const procRes = await fetch(`${baseUrl2}/api/process`, { method: 'POST', body: procData });
      const pData = await procRes.json();
      
      if (!procRes.ok) throw new Error(pData.detail || "Processing failed");

      setStatus('SUCCESS');
      setTimeout(() => {
        onUploadSuccess(targetMonth);
        navigate('/');
      }, 1500);

    } catch (err) {
      setError(err.message);
      setStatus('ERROR');
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6 slide-up">
      <div className="text-center mb-8">
        <h2 className="text-2xl font-bold text-white mb-2">Data Ingestion</h2>
        <p className="text-finops-textMuted">Upload your monthly AWS Billing CSV or PDF statement to generate FinOps insights.</p>
      </div>

      <div className="glass-panel p-8">
        {error && (
          <div className="mb-6 p-4 bg-finops-danger/10 border border-finops-danger/30 text-finops-danger rounded-lg flex items-center justify-between">
            {error}
            <button onClick={() => {setStatus('IDLE'); setError(null);}} className="text-finops-danger hover:text-white">✕</button>
          </div>
        )}

        {status === 'SUCCESS' ? (
          <div className="py-12 flex flex-col items-center text-center animate-in fade-in zoom-in duration-300">
            <CheckCircle className="text-finops-success w-20 h-20 mb-4" />
            <h3 className="text-2xl font-bold text-white mb-2">Processing Complete!</h3>
            <p className="text-finops-textMuted">Redirecting to your dashboard...</p>
          </div>
        ) : (
          <form onSubmit={handleUploadAndProcess} onDragEnter={handleDrag}>
            
            {/* Drag & Drop Zone */}
            <div 
              className={`relative flex flex-col items-center justify-center p-12 mb-6 border-2 border-dashed rounded-xl transition-all duration-300 ${
                dragActive ? 'border-finops-primary bg-finops-primary/5' : 'border-finops-border bg-finops-bg/30 hover:border-finops-borderHighlight hover:bg-finops-bg/50'
              }`}
              onDragEnter={handleDrag}
              onDragLeave={handleDrag}
              onDragOver={handleDrag}
              onDrop={handleDrop}
            >
              <input 
                ref={inputRef}
                type="file" 
                accept=".pdf,.csv"
                onChange={handleChange}
                className="absolute inset-0 w-full h-full opacity-0 cursor-pointer disabled:cursor-not-allowed"
                disabled={status !== 'IDLE' && status !== 'ERROR'}
              />
              
              <div className="flex flex-col items-center text-center pointer-events-none">
                {file ? (
                  <>
                    <FileType className="text-finops-primary w-12 h-12 mb-4" />
                    <p className="text-finops-text font-medium mb-1">{file.name}</p>
                    <p className="text-xs text-finops-textMuted">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
                  </>
                ) : (
                  <>
                    <UploadCloud className="text-finops-textMuted w-12 h-12 mb-4 group-hover:text-finops-primary transition-colors" />
                    <p className="text-finops-text font-medium mb-1">Drag and drop your file here</p>
                    <p className="text-xs text-finops-textMuted">Support for .pdf formats up to 50MB</p>
                  </>
                )}
              </div>
            </div>

            <div className="mb-6">
              <label className="block text-sm font-medium text-finops-textMuted mb-2">Billing Month override</label>
              <input 
                type="text" 
                className="form-control bg-finops-bg/30"
                placeholder="YYYY-MM" 
                value={month}
                onChange={(e) => setMonth(e.target.value)}
                disabled={status !== 'IDLE' && status !== 'ERROR'}
              />
              <p className="text-xs text-finops-textMuted mt-2 leading-relaxed">
                We'll try to extract the month automatically from the filename. If it's incorrect, you can manually type it above.
              </p>
            </div>

            <button 
              type="submit" 
              className="btn btn-primary w-full py-4 text-base font-semibold"
              disabled={!file || (status !== 'IDLE' && status !== 'ERROR')}
            >
              {status === 'UPLOADING' && <><Loader2 className="animate-spin" /> Uploading File...</>}
              {status === 'PROCESSING' && <><Loader2 className="animate-spin" /> Deep FinOps Analysis Running...</>}
              {(status === 'IDLE' || status === 'ERROR') && 'Analyze AWS Statement'}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
