import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAppStore } from '../store/useAppStore';
import { uploadDocument, generateSummary, getTrace, getOllamaModels } from '../api/client';
import { UploadCloud, File, Activity, CheckCircle2, Play, FileText, ChevronRight } from 'lucide-react';

export default function UploadViewer() {
  const selectedPatientId = useAppStore(state => state.selectedPatientId);
  const setAgentTrace = useAppStore(state => state.setAgentTrace);
  const navigate = useNavigate();
  
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [localTrace, setLocalTrace] = useState([]);
  const [error, setError] = useState(null);

  const [useOllama, setUseOllama] = useState(false);
  const [ollamaModel, setOllamaModel] = useState('');
  const [models, setModels] = useState([]);

  useEffect(() => {
    const fetchModels = async () => {
      try {
        const res = await getOllamaModels();
        if (res.models && res.models.length > 0) {
          setModels(res.models);
          setOllamaModel(res.models[0]);
        }
      } catch (err) {
        console.error("Failed to fetch Ollama models:", err);
      }
    };
    fetchModels();
  }, []);

  // If no patient selected, redirect to queue
  useEffect(() => {
    if (!selectedPatientId) {
      navigate('/');
    }
  }, [selectedPatientId, navigate]);

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
    }
  };

  const handleUploadAndGenerate = async () => {
    if (!file) return;
    
    try {
      setUploading(true);
      setError(null);
      
      // 1. Upload
      const uploadRes = await uploadDocument(selectedPatientId, file);
      
      setUploading(false);
      setGenerating(true);
      
      // We simulate real-time trace updates by adding a mock starting trace
      setLocalTrace([{ step: 1, action: "Initializing DscribeAgent", status: "success" }]);
      
      // 2. Generate
      const genRes = await generateSummary(selectedPatientId, [uploadRes.filename], useOllama, ollamaModel);
      
      // 3. Fetch full trace
      const traceRes = await getTrace(selectedPatientId);
      setLocalTrace(traceRes.trace);
      setAgentTrace(traceRes.trace);
      
      setGenerating(false);
      
    } catch (err) {
      console.error(err);
      setError("An error occurred during processing.");
      setUploading(false);
      setGenerating(false);
    }
  };

  const handleGoToDraft = () => {
    navigate('/draft');
  };

  if (!selectedPatientId) return null;

  return (
    <div className="p-8 h-full flex flex-col animate-fade-in">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-white">Source Documents</h1>
          <p className="text-textMuted mt-2">Patient: {selectedPatientId.toUpperCase()}</p>
        </div>
        {localTrace.length > 5 && !generating && (
          <button 
            onClick={handleGoToDraft}
            className="flex items-center gap-2 px-6 py-2.5 bg-primary hover:bg-primaryHover text-white rounded-lg font-medium shadow-[0_0_20px_rgba(59,130,246,0.3)] transition-all"
          >
            Review Draft <ChevronRight size={18} />
          </button>
        )}
      </div>
      
      <div className="flex gap-6 flex-1 min-h-0">
        {/* Left Panel: Upload & Viewer */}
        <div className="w-1/2 flex flex-col gap-6">
          <div className="glass-panel rounded-xl p-6 flex-shrink-0">
            <h2 className="text-lg font-semibold mb-4 text-white flex items-center gap-2">
              <UploadCloud size={20} className="text-primary" /> Upload Medical Record
            </h2>
            
            <div className="border-2 border-dashed border-white/20 hover:border-primary/50 transition-colors rounded-xl p-8 flex flex-col items-center justify-center text-center bg-black/10">
              <input 
                type="file" 
                id="file-upload" 
                className="hidden" 
                accept=".pdf"
                onChange={handleFileChange}
              />
              <label htmlFor="file-upload" className="cursor-pointer flex flex-col items-center">
                <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mb-4 text-primary">
                  <UploadCloud size={32} />
                </div>
                <span className="text-white font-medium mb-1">Click to upload or drag and drop</span>
                <span className="text-sm text-textMuted mb-6">PDF documents only (max 50MB)</span>
              </label>
              
              {file && (
                <div className="flex items-center gap-3 bg-surface p-3 rounded-lg border border-white/10 w-full max-w-sm">
                  <File className="text-accent" size={24} />
                  <div className="flex-1 text-left truncate">
                    <p className="text-sm font-medium text-white truncate">{file.name}</p>
                    <p className="text-xs text-textMuted">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
                  </div>
                  <CheckCircle2 className="text-accent" size={20} />
                </div>
              )}
            </div>

            {/* Ollama Configuration Panel */}
            <div className="mt-6 p-4 rounded-xl border border-white/10 bg-white/5 space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-white font-medium text-sm">Execution Mode</span>
                <div className="flex bg-black/30 rounded-lg p-0.5 border border-white/5">
                  <button
                    onClick={() => setUseOllama(false)}
                    className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-all ${
                      !useOllama
                        ? 'bg-primary text-white shadow-md'
                        : 'text-textMuted hover:text-white'
                    }`}
                  >
                    Simulation
                  </button>
                  <button
                    onClick={() => setUseOllama(true)}
                    className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-all ${
                      useOllama
                        ? 'bg-primary text-white shadow-md'
                        : 'text-textMuted hover:text-white'
                    }`}
                  >
                    Local Ollama LLM
                  </button>
                </div>
              </div>

              {useOllama && (
                <div className="space-y-1.5 animate-fade-in">
                  <label className="text-xs text-textMuted font-medium block">Select Ollama Model</label>
                  {models.length > 0 ? (
                    <select
                      value={ollamaModel}
                      onChange={(e) => setOllamaModel(e.target.value)}
                      className="w-full bg-black/40 border border-white/10 text-white rounded-lg p-2.5 text-sm focus:border-primary/50 focus:outline-none cursor-pointer"
                    >
                      {models.map((model) => (
                        <option key={model} value={model} className="bg-surface">
                          {model}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <div className="text-xs text-amber-400 bg-amber-500/10 p-2.5 rounded-lg border border-amber-500/20">
                      No models found or Ollama is offline. The system will fall back to simulation mode.
                    </div>
                  )}
                </div>
              )}
            </div>

            {file && (
              <button 
                onClick={handleUploadAndGenerate}
                disabled={uploading || generating}
                className="w-full mt-6 py-3 bg-gradient-to-r from-primary to-accent hover:opacity-90 text-white rounded-lg font-medium shadow-lg flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              >
                {uploading ? (
                  <><Activity className="animate-spin" size={20} /> Uploading...</>
                ) : generating ? (
                  <><Activity className="animate-spin" size={20} /> Agent Processing...</>
                ) : (
                  <><Play size={20} /> Start Agent Processing</>
                )}
              </button>
            )}
            {error && <p className="text-red-400 text-sm mt-3 text-center">{error}</p>}
          </div>

          {/* Dummy Viewer */}
          {file && (
            <div className="glass-panel rounded-xl p-6 flex-1 flex flex-col min-h-0">
               <h2 className="text-lg font-semibold mb-4 text-white flex items-center gap-2">
                <FileText size={20} className="text-accent" /> Document Preview
              </h2>
              <div className="flex-1 bg-black/20 rounded-lg border border-white/10 flex items-center justify-center">
                <span className="text-textMuted">PDF Preview</span>
              </div>
            </div>
          )}
        </div>

        {/* Right Panel: Step Trace */}
        <div className="w-1/2 glass-panel rounded-xl flex flex-col overflow-hidden">
          <div className="p-6 border-b border-white/10 bg-black/10">
            <h2 className="text-lg font-semibold text-white flex items-center gap-2">
              <Activity size={20} className="text-primary" /> Step Trace Panel
            </h2>
            <p className="text-sm text-textMuted mt-1">Real-time log of agent actions and reasoning.</p>
          </div>
          
          <div className="flex-1 overflow-y-auto p-6 space-y-4 font-mono text-sm">
            {localTrace.length === 0 ? (
              <div className="h-full flex items-center justify-center text-textMuted">
                Waiting for agent execution...
              </div>
            ) : (
              localTrace.map((t, idx) => (
                <div key={idx} className="flex gap-4 p-3 rounded-lg bg-surface/50 border border-white/5 animate-slide-up" style={{ animationDelay: `${idx * 0.1}s` }}>
                  <div className="text-primary mt-0.5">[{idx + 1}]</div>
                  <div className="flex-1 space-y-1">
                    <div className="text-white font-semibold">
                      {t.action || t.tool_name || "Agent Step"}
                    </div>
                    {t.reasoning && (
                      <div className="text-textMuted">{t.reasoning}</div>
                    )}
                    {t.tool_input && (
                      <div className="text-accent/80 text-xs mt-2 bg-black/20 p-2 rounded">
                        {JSON.stringify(t.tool_input)}
                      </div>
                    )}
                    {t.flags_raised && t.flags_raised.length > 0 && (
                      <div className="text-red-400 text-xs mt-2 bg-red-500/10 p-2 rounded">
                        FLAG: {t.flags_raised.join(', ')}
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
            
            {generating && (
              <div className="flex items-center gap-3 p-3 text-primary animate-pulse">
                <Activity size={16} className="animate-spin" />
                <span>Agent is reading and extracting data...</span>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
