import React, { useEffect, useState } from 'react';
import { useAppStore } from '../store/useAppStore';
import { getSummary } from '../api/client';
import { FileText, Save, Download, AlertTriangle, PenTool, Hash } from 'lucide-react';

export default function SummaryDraft() {
  const selectedPatientId = useAppStore(state => state.selectedPatientId);
  const [draft, setDraft] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    const fetchDraft = async () => {
      if (!selectedPatientId) return;
      try {
        setLoading(true);
        const data = await getSummary(selectedPatientId);
        setDraft(data.draft);
      } catch (error) {
        console.error("Failed to load draft", error);
        setDraft("# No draft found.\nPlease upload documents and generate a summary first.");
      } finally {
        setLoading(false);
      }
    };
    fetchDraft();
  }, [selectedPatientId]);

  const handleSave = () => {
    setSaving(true);
    setTimeout(() => setSaving(false), 1000); // Mock save
  };

  if (!selectedPatientId) {
    return (
      <div className="p-8 flex items-center justify-center h-full">
        <div className="text-center text-textMuted">
          <AlertTriangle size={48} className="mx-auto mb-4 text-amber-500/50" />
          <h2 className="text-xl font-bold text-white mb-2">No Patient Selected</h2>
          <p>Please select a patient from the queue to view their draft.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="p-8 h-full flex flex-col animate-fade-in">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-white">Discharge Summary Draft</h1>
          <p className="text-textMuted mt-2">Review, edit, and finalize the generated summary.</p>
        </div>
        <div className="flex items-center gap-4">
          <button 
            onClick={handleSave}
            disabled={saving}
            className="flex items-center gap-2 px-6 py-2.5 bg-surface hover:bg-surface/80 border border-white/10 text-white rounded-lg font-medium transition-all"
          >
            {saving ? <PenTool size={18} className="animate-pulse text-primary" /> : <Save size={18} />}
            {saving ? 'Saving...' : 'Save Draft'}
          </button>
          <button className="flex items-center gap-2 px-6 py-2.5 bg-accent hover:bg-emerald-400 text-white rounded-lg font-medium shadow-[0_0_20px_rgba(16,185,129,0.3)] transition-all">
            <Download size={18} /> Finalize & Export
          </button>
        </div>
      </div>
      
      <div className="flex gap-6 flex-1 min-h-0">
        {/* Left Panel: Structured Data */}
        <div className="w-[30%] glass-panel rounded-xl flex flex-col overflow-hidden">
           <div className="p-4 border-b border-white/10 bg-black/10 flex items-center gap-2">
            <Hash size={18} className="text-primary" />
            <h2 className="text-sm font-bold text-white uppercase tracking-wider">Structured Data</h2>
          </div>
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            <div className="bg-surface/50 rounded-lg p-4 border border-white/5">
              <h3 className="text-xs text-textMuted uppercase mb-1">Patient Info</h3>
              <p className="font-medium text-white">{selectedPatientId.toUpperCase()}</p>
            </div>
            
            <div className="bg-surface/50 rounded-lg p-4 border border-white/5">
              <h3 className="text-xs text-textMuted uppercase mb-1">Alerts / Flags</h3>
              <div className="flex items-center gap-2 mt-2">
                 <span className="px-2 py-1 text-xs font-semibold bg-red-500/10 text-red-400 border border-red-500/20 rounded">
                    Qtc Prolongation Risk
                 </span>
              </div>
            </div>

            <div className="bg-surface/50 rounded-lg p-4 border border-white/5">
              <h3 className="text-xs text-textMuted uppercase mb-1">Key Diagnoses</h3>
              <ul className="list-disc pl-4 text-sm text-white mt-2 space-y-1">
                <li>Non-ST elevation myocardial infarction (NSTEMI)</li>
                <li>Pneumonia, right lower lobe</li>
                <li>Hypertension</li>
              </ul>
            </div>
          </div>
        </div>

        {/* Right Panel: Editable Markdown */}
        <div className="flex-1 glass-panel rounded-xl flex flex-col overflow-hidden">
          <div className="p-4 border-b border-white/10 bg-black/10 flex items-center gap-2">
            <FileText size={18} className="text-accent" />
            <h2 className="text-sm font-bold text-white uppercase tracking-wider">Editor</h2>
          </div>
          <div className="flex-1 p-0">
            {loading ? (
              <div className="h-full flex items-center justify-center">
                <div className="animate-spin text-primary">
                  <PenTool size={32} />
                </div>
              </div>
            ) : (
              <textarea
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                className="w-full h-full p-6 bg-transparent text-white focus:outline-none resize-none font-mono text-sm leading-relaxed"
                placeholder="Draft content will appear here..."
              />
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
