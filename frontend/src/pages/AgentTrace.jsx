import React, { useEffect } from 'react';
import { useAppStore } from '../store/useAppStore';
import { Activity, ShieldAlert, Cpu } from 'lucide-react';

export default function AgentTrace() {
  const agentTrace = useAppStore(state => state.agentTrace);
  const selectedPatientId = useAppStore(state => state.selectedPatientId);

  return (
    <div className="p-8 h-full flex flex-col animate-fade-in">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white flex items-center gap-3">
          <Cpu className="text-primary" size={32} /> Agent Trace & Observability
        </h1>
        <p className="text-textMuted mt-2">Detailed logs of the AI's reasoning, tool usage, and clinical rule validations.</p>
      </div>

      <div className="glass-panel rounded-xl flex-1 overflow-hidden flex flex-col">
        <div className="p-4 border-b border-white/10 bg-black/10 flex justify-between items-center">
          <span className="text-sm font-medium text-white">
            Current Target: {selectedPatientId ? selectedPatientId.toUpperCase() : 'None'}
          </span>
          <span className="text-xs text-textMuted">{agentTrace.length} Steps Recorded</span>
        </div>
        
        <div className="flex-1 overflow-y-auto p-6 font-mono text-sm space-y-4">
          {agentTrace.length === 0 ? (
            <div className="h-full flex items-center justify-center text-textMuted">
              No trace data available. Run the agent in the Upload & Viewer page.
            </div>
          ) : (
            agentTrace.map((step, idx) => (
              <div key={idx} className="bg-surface/50 rounded border border-white/5 p-4 animate-slide-up" style={{ animationDelay: `${idx * 0.05}s` }}>
                <div className="flex items-center gap-3 mb-2">
                  <span className="bg-primary/20 text-primary px-2 py-0.5 rounded text-xs font-bold">STEP {idx + 1}</span>
                  <span className="text-white font-semibold">{step.action || step.tool_name}</span>
                </div>
                
                {step.reasoning && (
                  <div className="mb-2 text-textMuted border-l-2 border-white/10 pl-3 py-1">
                    {step.reasoning}
                  </div>
                )}
                
                {step.tool_input && (
                  <div className="bg-black/30 p-3 rounded overflow-x-auto text-xs text-blue-300 mt-2">
                    {JSON.stringify(step.tool_input, null, 2)}
                  </div>
                )}
                
                {step.tool_output && (
                  <div className="bg-black/30 p-3 rounded overflow-x-auto text-xs text-emerald-300 mt-2">
                    {typeof step.tool_output === 'string' 
                      ? (step.tool_output.length > 200 ? step.tool_output.substring(0, 200) + '...' : step.tool_output)
                      : JSON.stringify(step.tool_output)}
                  </div>
                )}
                
                {step.flags_raised && step.flags_raised.length > 0 && (
                  <div className="mt-3 space-y-1">
                    {step.flags_raised.map((flag, fIdx) => (
                      <div key={fIdx} className="flex items-center gap-2 text-red-400 bg-red-500/10 px-3 py-1.5 rounded text-xs font-semibold">
                        <ShieldAlert size={14} /> FLAG RAISED: {flag}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
