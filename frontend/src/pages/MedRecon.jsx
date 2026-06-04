import React from 'react';
import { Pill, Check, AlertTriangle, ArrowRight } from 'lucide-react';

export default function MedRecon() {
  const dummyMeds = [
    { name: 'Lisinopril', dose: '10mg PO Daily', source: 'Admission', status: 'Continued' },
    { name: 'Metformin', dose: '500mg PO BID', source: 'Admission', status: 'Held (AKI)' },
    { name: 'Ceftriaxone', dose: '1g IV Daily', source: 'Hospital', status: 'Completed' },
    { name: 'Azithromycin', dose: '500mg PO x1, then 250mg', source: 'Hospital', status: 'Discharge Script' },
  ];

  return (
    <div className="p-8 h-full flex flex-col animate-fade-in">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white flex items-center gap-3">
          <Pill className="text-accent" size={32} /> Medication Reconciliation
        </h1>
        <p className="text-textMuted mt-2">Compare home medications with discharge scripts to ensure safety.</p>
      </div>

      <div className="glass-panel rounded-xl overflow-hidden shadow-2xl flex-1">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="bg-black/20 border-b border-white/10 text-sm uppercase tracking-wider text-textMuted">
              <th className="p-4 font-semibold">Medication Name</th>
              <th className="p-4 font-semibold">Dosage & Route</th>
              <th className="p-4 font-semibold">Source</th>
              <th className="p-4 font-semibold">Action / Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5 text-white">
            {dummyMeds.map((med, idx) => (
              <tr key={idx} className="hover:bg-white/5 transition-colors">
                <td className="p-4 font-medium">{med.name}</td>
                <td className="p-4 text-textMuted">{med.dose}</td>
                <td className="p-4">
                  <span className={`px-2 py-1 text-xs rounded border ${med.source === 'Admission' ? 'bg-blue-500/10 text-blue-400 border-blue-500/20' : 'bg-purple-500/10 text-purple-400 border-purple-500/20'}`}>
                    {med.source}
                  </span>
                </td>
                <td className="p-4">
                  {med.status === 'Continued' && <span className="flex items-center gap-2 text-accent"><Check size={16} /> Continued</span>}
                  {med.status === 'Held (AKI)' && <span className="flex items-center gap-2 text-red-400"><AlertTriangle size={16} /> Held (AKI)</span>}
                  {med.status === 'Completed' && <span className="flex items-center gap-2 text-textMuted"><Check size={16} /> Completed</span>}
                  {med.status === 'Discharge Script' && <span className="flex items-center gap-2 text-primary"><ArrowRight size={16} /> Discharge Script</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
