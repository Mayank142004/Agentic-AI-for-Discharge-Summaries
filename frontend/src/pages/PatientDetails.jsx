import React, { useEffect, useState, useCallback, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAppStore } from '../store/useAppStore';
import {
  getPatient, addMedication, deleteMedication, addTreatment, deleteTreatment,
  resolveMissingField, uploadDocument, deleteDocument, getSummary,
  generateSummary, getTrace, getOllamaModels, updatePatientNotes, getDocuments
} from '../api/client';
import {
  ArrowLeft, User, Pill, Stethoscope, FileText, UploadCloud,
  AlertTriangle, CheckCircle2, Plus, Trash2, Activity, X, ChevronDown,
  Download, Save, Play, File, Eye, Clock, Shield, Star, PenLine,
  FlaskConical, Heart, Calendar, Building2, AlertCircle, Edit3, Check
} from 'lucide-react';

// ─── Sub-components ───────────────────────────────────────────────

function Tab({ id, label, icon, active, onClick, badge }) {
  return (
    <button
      id={`tab-${id}`}
      onClick={() => onClick(id)}
      className={`flex items-center gap-2 px-4 py-3 text-sm font-semibold border-b-2 transition-all whitespace-nowrap ${
        active
          ? 'border-primary text-primary'
          : 'border-transparent text-textMuted hover:text-white hover:border-white/20'
      }`}
    >
      {icon}
      {label}
      {badge > 0 && (
        <span className={`text-xs px-1.5 py-0.5 rounded-full font-bold ${
          active ? 'bg-primary/20 text-primary' : 'bg-white/10 text-textMuted'
        }`}>{badge}</span>
      )}
    </button>
  );
}

function SectionCard({ title, icon, children, actions }) {
  return (
    <div className="glass-card rounded-xl overflow-hidden">
      <div className="flex items-center justify-between px-5 py-3.5 border-b border-white/6 bg-black/10">
        <div className="flex items-center gap-2.5 text-sm font-bold text-white">
          <span className="text-primary">{icon}</span>
          {title}
        </div>
        {actions && <div className="flex items-center gap-2">{actions}</div>}
      </div>
      <div className="p-5">{children}</div>
    </div>
  );
}

function InlineEdit({ value, onSave, placeholder = 'Click to edit...' }) {
  const [editing, setEditing] = useState(false);
  const [val, setVal] = useState(value);
  const ref = useRef();

  const save = () => { onSave(val); setEditing(false); };

  if (editing) {
    return (
      <div className="flex items-center gap-2">
        <input
          ref={ref}
          autoFocus
          className="input-field py-1 text-sm"
          value={val}
          onChange={e => setVal(e.target.value)}
          onKeyDown={e => { if (e.key === 'Enter') save(); if (e.key === 'Escape') setEditing(false); }}
        />
        <button onClick={save} className="text-accent hover:text-accentHover"><Check size={16} /></button>
        <button onClick={() => setEditing(false)} className="text-textMuted hover:text-white"><X size={16} /></button>
      </div>
    );
  }
  return (
    <div className="flex items-center gap-2 group cursor-pointer" onClick={() => setEditing(true)}>
      <span className={value ? 'text-white' : 'text-textMuted italic'}>{value || placeholder}</span>
      <Edit3 size={13} className="text-textMuted opacity-0 group-hover:opacity-100 transition-opacity" />
    </div>
  );
}

// ─── TABS ─────────────────────────────────────────────────────────

function OverviewTab({ patient, onFieldResolved }) {
  const [resolving, setResolving] = useState(null);
  const [fieldValues, setFieldValues] = useState({});

  const handleResolve = async (field) => {
    const value = fieldValues[field];
    if (!value) return;
    setResolving(field);
    try {
      await resolveMissingField(patient.mrn, field, value);
      onFieldResolved(field);
    } finally {
      setResolving(null);
      setFieldValues(v => { const n = {...v}; delete n[field]; return n; });
    }
  };

  return (
    <div className="space-y-5">
      {/* Demographics */}
      <SectionCard title="Patient Demographics" icon={<User size={15} />}>
        <div className="grid grid-cols-3 gap-4">
          {[
            { label: 'Age / Gender', value: `${patient.age ?? '—'} / ${patient.gender ?? '—'}` },
            { label: 'Date of Birth', value: patient.dob || '—' },
            { label: 'Ward / Bed', value: `${patient.ward} · ${patient.bed || 'N/A'}` },
            { label: 'Admission Date', value: patient.admissionDate || '—' },
            { label: 'Days Admitted', value: `${patient.daysAdmitted} days` },
            { label: 'Attending Physician', value: patient.attendingPhysician || '—' },
          ].map(({ label, value }) => (
            <div key={label} className="bg-black/20 rounded-lg p-3">
              <p className="section-header mb-1">{label}</p>
              <p className="text-white font-medium text-sm">{value}</p>
            </div>
          ))}
        </div>
      </SectionCard>

      {/* Diagnoses */}
      <SectionCard title="Diagnoses" icon={<Heart size={15} />}>
        {patient.diagnoses?.length > 0 ? (
          <ul className="space-y-2">
            {patient.diagnoses.map((d, i) => (
              <li key={i} className="flex items-start gap-2.5 text-sm">
                <span className="w-5 h-5 rounded-full bg-primary/15 text-primary flex items-center justify-center text-xs font-bold flex-shrink-0 mt-0.5">{i + 1}</span>
                <span className="text-white">{d}</span>
              </li>
            ))}
          </ul>
        ) : <p className="text-textMuted text-sm italic">No diagnoses recorded.</p>}
      </SectionCard>

      {/* Allergies */}
      <SectionCard title="Allergies" icon={<Shield size={15} />}>
        {patient.allergies?.length > 0 ? (
          <div className="flex flex-wrap gap-2">
            {patient.allergies.map((a, i) => (
              <span key={i} className="px-3 py-1 rounded-full text-xs font-semibold bg-red-500/10 text-red-400 border border-red-500/20">
                ⚠ {a}
              </span>
            ))}
          </div>
        ) : <p className="text-textMuted text-sm italic">No known allergies.</p>}
      </SectionCard>

      {/* Future Treatment & Discharge Advice */}
      {patient.futureTreatment && (
        <SectionCard title="Future Treatment Plan" icon={<Calendar size={15} />}>
          <p className="text-sm text-white leading-relaxed whitespace-pre-wrap">{patient.futureTreatment}</p>
        </SectionCard>
      )}

      {patient.dischargeAdvice && (
        <SectionCard title="Discharge Advice" icon={<FileText size={15} />}>
          <p className="text-sm text-white leading-relaxed whitespace-pre-wrap">{patient.dischargeAdvice}</p>
        </SectionCard>
      )}

      {/* Missing Data */}
      {patient.missingFields?.length > 0 && (
        <div className="rounded-xl border border-amber-500/25 bg-amber-500/5 overflow-hidden">
          <div className="flex items-center gap-2.5 px-5 py-3 border-b border-amber-500/15">
            <AlertCircle size={15} className="text-amber-400" />
            <span className="text-sm font-bold text-amber-400">Missing Data Fields — Action Required</span>
          </div>
          <div className="p-5 space-y-3">
            {patient.missingFields.map((field) => (
              <div key={field} className="flex items-center gap-3">
                <div className="flex-1">
                  <p className="text-sm font-medium text-amber-300">{field}</p>
                </div>
                <input
                  className="input-field w-48 py-1.5 text-sm"
                  placeholder="Enter value..."
                  value={fieldValues[field] ?? ''}
                  onChange={e => setFieldValues(v => ({ ...v, [field]: e.target.value }))}
                  onKeyDown={e => e.key === 'Enter' && handleResolve(field)}
                />
                <button
                  onClick={() => handleResolve(field)}
                  disabled={!fieldValues[field] || resolving === field}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold bg-accent/20 text-accent border border-accent/30 rounded-lg hover:bg-accent/30 disabled:opacity-50 transition-all"
                >
                  {resolving === field ? <Activity size={12} className="animate-spin" /> : <Check size={12} />}
                  Resolve
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function MedicationsTab({ patient, onReload }) {
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ name: '', dose: '', frequency: '', route: 'Oral', status: 'active' });
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(null);
  const [toastMessage, setToastMessage] = useState(null);

  const handleEditClick = () => {
    setToastMessage("Access Denied: Medications can only be edited by an authorized Doctor.");
    setTimeout(() => setToastMessage(null), 4000);
  };

  const setF = (k, v) => setForm(f => ({ ...f, [k]: v }));

  const handleAdd = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await addMedication(patient.mrn, form);
      setForm({ name: '', dose: '', frequency: '', route: 'Oral', status: 'active' });
      setShowForm(false);
      onReload();
    } finally { setSaving(false); }
  };

  const handleDelete = async (idx) => {
    setDeleting(idx);
    try { await deleteMedication(patient.mrn, idx); onReload(); }
    finally { setDeleting(null); }
  };

  const statusColors = {
    active: 'bg-accent/10 text-accent border-accent/25',
    discontinued: 'bg-red-500/10 text-red-400 border-red-500/25',
    prn: 'bg-amber-500/10 text-amber-400 border-amber-500/25',
  };

  return (
    <div className="space-y-4 relative">
      {/* Toast Notification for Access Restrictions */}
      {toastMessage && (
        <div className="absolute top-0 right-0 z-50 bg-red-500/90 text-white px-4 py-2 rounded-lg text-sm font-semibold shadow-lg shadow-red-500/20 flex items-center gap-2 animate-in fade-in slide-in-from-top-2">
          <Shield size={14} /> {toastMessage}
        </div>
      )}

      {/* Medication Table */}
      <SectionCard
        title="Current Medications"
        icon={<Pill size={15} />}
        actions={
          <button onClick={() => setShowForm(s => !s)} className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold bg-primary/15 text-primary border border-primary/25 rounded-lg hover:bg-primary/25 transition-all">
            <Plus size={13} /> Add Medication
          </button>
        }
      >
        {showForm && (
          <form onSubmit={handleAdd} className="mb-4 p-4 bg-black/20 rounded-xl border border-white/8 space-y-3 animate-slide-up">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="section-header block mb-1.5">Drug Name *</label>
                <input required className="input-field" placeholder="e.g. Aspirin" value={form.name} onChange={e => setF('name', e.target.value)} />
              </div>
              <div>
                <label className="section-header block mb-1.5">Dose *</label>
                <input required className="input-field" placeholder="e.g. 81mg" value={form.dose} onChange={e => setF('dose', e.target.value)} />
              </div>
              <div>
                <label className="section-header block mb-1.5">Frequency *</label>
                <input required className="input-field" placeholder="e.g. Once daily" value={form.frequency} onChange={e => setF('frequency', e.target.value)} />
              </div>
              <div>
                <label className="section-header block mb-1.5">Route</label>
                <select className="input-field" value={form.route} onChange={e => setF('route', e.target.value)}>
                  {['Oral','IV','IM','Subcutaneous','Topical','Inhaled','Rectal','Sublingual'].map(r => <option key={r}>{r}</option>)}
                </select>
              </div>
              <div>
                <label className="section-header block mb-1.5">Status</label>
                <select className="input-field" value={form.status} onChange={e => setF('status', e.target.value)}>
                  <option value="active">Active</option>
                  <option value="prn">PRN</option>
                  <option value="discontinued">Discontinued</option>
                </select>
              </div>
            </div>
            <div className="flex gap-2">
              <button type="button" onClick={() => setShowForm(false)} className="btn-ghost text-xs px-4 py-2">Cancel</button>
              <button type="submit" disabled={saving} className="btn-primary text-xs px-4 py-2">
                {saving ? <Activity size={14} className="animate-spin" /> : <Plus size={14} />} Add
              </button>
            </div>
          </form>
        )}

        {patient.medications?.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-white/8">
                  {['Drug', 'Dose', 'Frequency', 'Route', 'Status', ''].map(h => (
                    <th key={h} className="text-left section-header py-2 pr-4 last:pr-0">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {patient.medications.map((med, i) => (
                  <tr key={i} className="border-b border-white/4 last:border-0 hover:bg-white/3 transition-colors">
                    <td className="py-3 pr-4 font-semibold text-white">{med.name}</td>
                    <td className="py-3 pr-4 mono text-textSub">{med.dose}</td>
                    <td className="py-3 pr-4 text-textSub">{med.frequency}</td>
                    <td className="py-3 pr-4 text-textSub">{med.route}</td>
                    <td className="py-3 pr-4">
                      <span className={`px-2 py-0.5 rounded-full text-xs font-semibold border ${statusColors[med.status] || statusColors.active}`}>
                        {med.status}
                      </span>
                    </td>
                    <td className="py-3 flex gap-2 justify-end">
                      <button onClick={handleEditClick} className="text-textMuted hover:text-white transition-colors" title="Edit">
                        <Edit3 size={14} />
                      </button>
                      <button onClick={() => handleDelete(i)} disabled={deleting === i} className="text-textMuted hover:text-red-400 transition-colors" title="Delete">
                        {deleting === i ? <Activity size={14} className="animate-spin" /> : <Trash2 size={14} />}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-textMuted text-sm italic text-center py-4">No medications recorded. Add one above.</p>
        )}
      </SectionCard>
    </div>
  );
}

function TreatmentsTab({ patient, onReload }) {
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ type: 'Procedure', name: '', date: new Date().toISOString().slice(0,10), notes: '' });
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(null);

  const setF = (k, v) => setForm(f => ({ ...f, [k]: v }));

  const handleAdd = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await addTreatment(patient.mrn, form);
      setForm({ type: 'Procedure', name: '', date: new Date().toISOString().slice(0,10), notes: '' });
      setShowForm(false);
      onReload();
    } finally { setSaving(false); }
  };

  const handleDelete = async (idx) => {
    setDeleting(idx);
    try { await deleteTreatment(patient.mrn, idx); onReload(); }
    finally { setDeleting(null); }
  };

  const typeColors = {
    'Procedure': 'bg-primary/10 text-primary border-primary/25',
    'Therapy':   'bg-purple-500/10 text-purple-400 border-purple-500/25',
    'Monitoring': 'bg-accent/10 text-accent border-accent/25',
    'Diet':       'bg-amber-500/10 text-amber-400 border-amber-500/25',
    'Surgery':    'bg-red-500/10 text-red-400 border-red-500/25',
  };

  return (
    <div className="space-y-4">
      <SectionCard
        title="Treatments & Procedures"
        icon={<Stethoscope size={15} />}
        actions={
          <button onClick={() => setShowForm(s => !s)} className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold bg-primary/15 text-primary border border-primary/25 rounded-lg hover:bg-primary/25 transition-all">
            <Plus size={13} /> Add Treatment
          </button>
        }
      >
        {showForm && (
          <form onSubmit={handleAdd} className="mb-4 p-4 bg-black/20 rounded-xl border border-white/8 space-y-3 animate-slide-up">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="section-header block mb-1.5">Type</label>
                <select className="input-field" value={form.type} onChange={e => setF('type', e.target.value)}>
                  {['Procedure','Therapy','Monitoring','Diet','Surgery','Medication Adjustment'].map(t => <option key={t}>{t}</option>)}
                </select>
              </div>
              <div>
                <label className="section-header block mb-1.5">Name *</label>
                <input required className="input-field" placeholder="e.g. Coronary angiography" value={form.name} onChange={e => setF('name', e.target.value)} />
              </div>
              <div>
                <label className="section-header block mb-1.5">Date</label>
                <input type="date" className="input-field" value={form.date} onChange={e => setF('date', e.target.value)} />
              </div>
              <div>
                <label className="section-header block mb-1.5">Notes</label>
                <input className="input-field" placeholder="Optional details..." value={form.notes} onChange={e => setF('notes', e.target.value)} />
              </div>
            </div>
            <div className="flex gap-2">
              <button type="button" onClick={() => setShowForm(false)} className="btn-ghost text-xs px-4 py-2">Cancel</button>
              <button type="submit" disabled={saving} className="btn-primary text-xs px-4 py-2">
                {saving ? <Activity size={14} className="animate-spin" /> : <Plus size={14} />} Add
              </button>
            </div>
          </form>
        )}

        {patient.treatments?.length > 0 ? (
          <div className="space-y-3">
            {patient.treatments.map((tx, i) => (
              <div key={i} className="flex items-start gap-4 p-4 bg-black/15 rounded-lg border border-white/5 group">
                <span className={`px-2.5 py-1 rounded-full text-xs font-semibold border flex-shrink-0 ${typeColors[tx.type] || typeColors['Procedure']}`}>
                  {tx.type}
                </span>
                <div className="flex-1 min-w-0">
                  <p className="font-semibold text-white text-sm">{tx.name}</p>
                  {tx.notes && <p className="text-textMuted text-xs mt-0.5">{tx.notes}</p>}
                  <p className="text-textMuted text-xs mt-1 flex items-center gap-1"><Calendar size={11} /> {tx.date}</p>
                </div>
                <button onClick={() => handleDelete(i)} disabled={deleting === i} className="text-textMuted hover:text-red-400 opacity-0 group-hover:opacity-100 transition-all">
                  {deleting === i ? <Activity size={14} className="animate-spin" /> : <Trash2 size={14} />}
                </button>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-textMuted text-sm italic text-center py-4">No treatments recorded. Add one above.</p>
        )}
      </SectionCard>
    </div>
  );
}

function DocumentsTab({ patient, onReload }) {
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [label, setLabel] = useState('Medical Record');
  const [deleting, setDeleting] = useState(null);
  const [error, setError] = useState('');
  const fileInputRef = useRef();

  const LABELS = ['Medical Record', 'Admission Note', 'ICU Chart', 'Drug Chart', 'Lab Report', 'Discharge Summary', 'Imaging Report', 'Consent Form', 'Other'];

  const handleFiles = async (files) => {
    if (!files?.length) return;
    setUploading(true);
    setError('');
    try {
      for (const file of files) {
        await uploadDocument(patient.mrn, file, label);
      }
      onReload();
    } catch (err) {
      setError(err?.response?.data?.detail || 'Upload failed.');
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    handleFiles(e.dataTransfer.files);
  };

  const handleDelete = async (idx) => {
    setDeleting(idx);
    try { await deleteDocument(patient.mrn, idx); onReload(); }
    finally { setDeleting(null); }
  };

  const formatSize = (bytes) => bytes < 1024*1024 ? `${(bytes/1024).toFixed(0)} KB` : `${(bytes/1024/1024).toFixed(1)} MB`;

  const docTypeIcon = (label) => {
    if (label?.includes('Lab')) return <FlaskConical size={16} className="text-accent" />;
    if (label?.includes('ICU')) return <Activity size={16} className="text-red-400" />;
    if (label?.includes('Drug')) return <Pill size={16} className="text-amber-400" />;
    if (label?.includes('Discharge')) return <FileText size={16} className="text-primary" />;
    return <File size={16} className="text-textMuted" />;
  };

  return (
    <div className="space-y-5">
      {/* Upload Zone */}
      <SectionCard title="Upload Documents" icon={<UploadCloud size={15} />}>
        <div className="flex items-center gap-3 mb-4">
          <label className="section-header">Document Label</label>
          <select className="input-field w-auto" value={label} onChange={e => setLabel(e.target.value)}>
            {LABELS.map(l => <option key={l}>{l}</option>)}
          </select>
        </div>

        <div
          onDragOver={e => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          className={`border-2 border-dashed rounded-xl p-10 flex flex-col items-center justify-center text-center cursor-pointer transition-all ${
            dragging ? 'border-primary/60 bg-primary/8' : 'border-white/15 hover:border-primary/40 hover:bg-white/2'
          }`}
        >
          <input ref={fileInputRef} type="file" className="hidden" accept=".pdf,.png,.jpg,.jpeg,.doc,.docx" multiple onChange={e => handleFiles(e.target.files)} />
          <div className={`w-14 h-14 rounded-full flex items-center justify-center mb-4 transition-all ${dragging ? 'bg-primary/20 text-primary' : 'bg-white/5 text-textMuted'}`}>
            {uploading ? <Activity size={28} className="animate-spin text-primary" /> : <UploadCloud size={28} />}
          </div>
          <p className="text-white font-semibold mb-1">{uploading ? 'Uploading...' : 'Drag & drop or click to upload'}</p>
          <p className="text-textMuted text-sm">PDF, images, Word docs (max 50MB)</p>
        </div>
        {error && <p className="text-red-400 text-sm mt-2 text-center">{error}</p>}
      </SectionCard>

      {/* Documents List */}
      <SectionCard title={`Uploaded Documents (${patient.documents?.length ?? 0})`} icon={<FileText size={15} />}>
        {patient.documents?.length > 0 ? (
          <div className="space-y-2">
            {patient.documents.map((doc, i) => (
              <div key={i} className="flex items-center gap-4 p-3 bg-black/15 rounded-lg border border-white/5 group hover:bg-white/3 transition-colors">
                <div className="w-9 h-9 rounded-lg bg-white/5 flex items-center justify-center flex-shrink-0">
                  {docTypeIcon(doc.label)}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-white text-sm font-medium truncate">{doc.original_name}</p>
                  <p className="text-textMuted text-xs">{doc.label} · {formatSize(doc.size || 0)}</p>
                </div>
                <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                  <a
                    href={`http://localhost:8000${doc.url}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="w-8 h-8 rounded-lg bg-white/5 hover:bg-primary/20 flex items-center justify-center text-textMuted hover:text-primary transition-all"
                    title="View document"
                  >
                    <Eye size={14} />
                  </a>
                  <a
                    href={`http://localhost:8000${doc.url}`}
                    download
                    className="w-8 h-8 rounded-lg bg-white/5 hover:bg-accent/20 flex items-center justify-center text-textMuted hover:text-accent transition-all"
                    title="Download"
                  >
                    <Download size={14} />
                  </a>
                  <button
                    onClick={() => handleDelete(i)}
                    disabled={deleting === i}
                    className="w-8 h-8 rounded-lg bg-white/5 hover:bg-red-500/20 flex items-center justify-center text-textMuted hover:text-red-400 transition-all"
                    title="Delete"
                  >
                    {deleting === i ? <Activity size={14} className="animate-spin" /> : <Trash2 size={14} />}
                  </button>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-8 text-textMuted">
            <FileText size={40} className="mx-auto mb-3 opacity-20" />
            <p className="text-sm">No documents uploaded yet.</p>
          </div>
        )}
      </SectionCard>
    </div>
  );
}

function DischargeSummaryTab({ patient }) {
  const [draft, setDraft] = useState('');
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [trace, setTrace] = useState([]);
  const [useOllama, setUseOllama] = useState(false);
  const [ollamaModel, setOllamaModel] = useState('');
  const [models, setModels] = useState([]);
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  const [view, setView] = useState('editor'); // 'editor' | 'trace'

  useEffect(() => {
    getOllamaModels().then(r => { setModels(r.models || []); if (r.models?.length) setOllamaModel(r.models[0]); }).catch(() => {});
    if (patient.hasSummary) {
      setLoading(true);
      getSummary(patient.mrn).then(r => setDraft(r.draft || '')).catch(() => {}).finally(() => setLoading(false));
      getTrace(patient.mrn).then(r => setTrace(r.trace || [])).catch(() => {});
    }
  }, [patient.mrn, patient.hasSummary]);

  const handleGenerate = async () => {
    const docs = patient.documents || [];
    if (docs.length === 0) {
      setError('Please upload at least one document first (Documents tab).');
      return;
    }
    setGenerating(true);
    setError('');
    try {
      // Send null — backend auto-resolves file paths from patient's stored documents
      await generateSummary(patient.mrn, null, useOllama, ollamaModel);
      const [sumRes, traceRes] = await Promise.all([
        getSummary(patient.mrn),
        getTrace(patient.mrn).catch(() => ({ trace: [] }))
      ]);
      setDraft(sumRes.draft || '');
      setTrace(traceRes.trace || []);
    } catch (err) {
      setError(err?.response?.data?.detail || 'Generation failed.');
    } finally {
      setGenerating(false);
    }
  };

  const handleSave = () => {
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <div className="space-y-5">
      {/* Controls */}
      <div className="glass-card rounded-xl p-5">
        <div className="flex items-center justify-between flex-wrap gap-4">
          <div>
            <p className="font-bold text-white mb-1">AI-Powered Discharge Summary</p>
            <p className="text-textMuted text-sm">The agent reads uploaded documents, plans, and synthesizes a structured discharge summary.</p>
          </div>
          <div className="flex items-center gap-3">
            {/* Mode toggle */}
            <div className="flex bg-black/40 rounded-lg p-0.5 border border-white/8">
              <button onClick={() => setUseOllama(false)} className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-all ${!useOllama ? 'bg-primary text-white' : 'text-textMuted hover:text-white'}`}>
                Simulation
              </button>
              <button onClick={() => setUseOllama(true)} className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-all ${useOllama ? 'bg-primary text-white' : 'text-textMuted hover:text-white'}`}>
                Local Ollama
              </button>
            </div>

            {useOllama && models.length > 0 && (
              <select className="input-field w-auto text-xs" value={ollamaModel} onChange={e => setOllamaModel(e.target.value)}>
                {models.map(m => <option key={m}>{m}</option>)}
              </select>
            )}

            <button
              onClick={handleGenerate}
              disabled={generating}
              className="btn-primary"
            >
              {generating ? <Activity size={16} className="animate-spin" /> : <Play size={16} />}
              {generating ? 'Processing...' : 'Generate Summary'}
            </button>
          </div>
        </div>
        {error && <p className="text-red-400 text-sm mt-3">{error}</p>}
      </div>

      {/* Draft editor + trace */}
      <div className="flex gap-5 min-h-0">
        {/* Editor */}
        <div className="flex-1 glass-card rounded-xl flex flex-col overflow-hidden" style={{minHeight: '500px'}}>
          <div className="flex items-center justify-between px-5 py-3 border-b border-white/6 bg-black/10">
            <div className="flex items-center gap-2">
              <button onClick={() => setView('editor')} className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${view === 'editor' ? 'bg-primary/15 text-primary' : 'text-textMuted hover:text-white'}`}>
                <FileText size={13} className="inline mr-1.5" />Editor
              </button>
              <button onClick={() => setView('trace')} className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${view === 'trace' ? 'bg-primary/15 text-primary' : 'text-textMuted hover:text-white'}`}>
                <Activity size={13} className="inline mr-1.5" />Agent Trace ({trace.length})
              </button>
            </div>
            {view === 'editor' && draft && (
              <div className="flex gap-2">
                <button onClick={handleSave} className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg border transition-all ${saved ? 'bg-accent/15 text-accent border-accent/25' : 'bg-white/5 text-textMuted border-white/8 hover:text-white'}`}>
                  {saved ? <CheckCircle2 size={13} /> : <Save size={13} />} {saved ? 'Saved!' : 'Save'}
                </button>
                <button className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold bg-accent/15 text-accent border border-accent/25 rounded-lg hover:bg-accent/25 transition-all">
                  <Download size={13} /> Export PDF
                </button>
              </div>
            )}
          </div>

          <div className="flex-1 overflow-y-auto">
            {view === 'editor' ? (
              loading ? (
                <div className="flex items-center justify-center h-full text-textMuted gap-2">
                  <Activity size={16} className="animate-spin" /> Loading draft...
                </div>
              ) : generating ? (
                <div className="flex flex-col items-center justify-center h-full gap-4">
                  <div className="w-12 h-12 rounded-full border-4 border-primary/20 border-t-primary animate-spin" />
                  <div className="text-center">
                    <p className="text-white font-semibold">Agent is reading documents...</p>
                    <p className="text-textMuted text-sm mt-1">This may take a moment. Using {useOllama ? ollamaModel : 'simulation'} mode.</p>
                  </div>
                </div>
              ) : draft ? (
                <textarea
                  value={draft}
                  onChange={e => setDraft(e.target.value)}
                  className="w-full h-full p-6 bg-transparent text-white focus:outline-none resize-none mono text-sm leading-relaxed"
                />
              ) : (
                <div className="flex flex-col items-center justify-center h-full text-textMuted gap-3">
                  <FileText size={48} className="opacity-20" />
                  <p className="text-sm">No summary generated yet. Upload documents and click Generate.</p>
                </div>
              )
            ) : (
              // Trace view
              <div className="p-5 space-y-3 mono text-xs">
                {trace.length === 0 ? (
                  <p className="text-textMuted text-center py-8">No trace available. Generate a summary first.</p>
                ) : trace.map((t, idx) => (
                  <div key={idx} className="flex gap-3 p-3 rounded-lg bg-surface/40 border border-white/5 animate-slide-up" style={{animationDelay: `${idx * 0.04}s`}}>
                    <span className="text-primary font-bold w-6 flex-shrink-0">[{idx+1}]</span>
                    <div className="space-y-1 flex-1 min-w-0">
                      <p className="text-white font-semibold">{t.action || t.tool_name || 'Agent Step'}</p>
                      {t.reasoning && <p className="text-textMuted">{t.reasoning}</p>}
                      {t.tool_input && <p className="text-accent/70 bg-black/20 p-2 rounded mt-1 truncate">{JSON.stringify(t.tool_input)}</p>}
                      {t.flags_raised?.length > 0 && (
                        <p className="text-red-400 bg-red-500/8 p-2 rounded mt-1">⚑ {t.flags_raised.join(', ')}</p>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function NotesTab({ patient }) {
  const [notes, setNotes] = useState(patient.notes || '');
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  const handleSave = async () => {
    setSaving(true);
    try {
      await updatePatientNotes(patient.mrn, notes);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } finally { setSaving(false); }
  };

  return (
    <SectionCard
      title="Clinical Notes"
      icon={<PenLine size={15} />}
      actions={
        <button onClick={handleSave} disabled={saving} className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg border transition-all ${saved ? 'bg-accent/15 text-accent border-accent/25' : 'btn-ghost'}`}>
          {saving ? <Activity size={13} className="animate-spin" /> : saved ? <CheckCircle2 size={13} /> : <Save size={13} />}
          {saved ? 'Saved!' : 'Save Notes'}
        </button>
      }
    >
      <textarea
        value={notes}
        onChange={e => setNotes(e.target.value)}
        rows={18}
        className="w-full bg-black/20 rounded-lg border border-white/8 text-white p-4 text-sm leading-relaxed resize-none focus:outline-none focus:border-primary/40 transition-colors"
        placeholder="Enter clinical notes, observations, follow-up instructions..."
      />
    </SectionCard>
  );
}

// ─── Main Component ────────────────────────────────────────────────

export default function PatientDetails() {
  const { patientId } = useParams();
  const navigate = useNavigate();
  const [patient, setPatient] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');

  const loadPatient = useCallback(async () => {
    try {
      const data = await getPatient(patientId);
      setPatient(data);
    } catch (err) {
      console.error('Failed to load patient', err);
    } finally {
      setLoading(false);
    }
  }, [patientId]);

  useEffect(() => { loadPatient(); }, [loadPatient]);

  // Poll for updates if a document is currently being parsed in the background
  useEffect(() => {
    let interval;
    if (patient?.isParsing) {
      interval = setInterval(() => {
        loadPatient();
      }, 3000);
    }
    return () => clearInterval(interval);
  }, [patient?.isParsing, loadPatient]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="flex flex-col items-center gap-4">
          <div className="w-10 h-10 border-4 border-primary/30 border-t-primary rounded-full animate-spin" />
          <span className="text-textMuted">Loading patient details...</span>
        </div>
      </div>
    );
  }

  if (!patient) {
    return (
      <div className="flex items-center justify-center h-full text-textMuted">
        <div className="text-center">
          <AlertTriangle size={48} className="mx-auto mb-4 opacity-30" />
          <p className="font-semibold text-white">Patient not found</p>
          <button onClick={() => navigate('/')} className="btn-ghost mt-4">← Back to Queue</button>
        </div>
      </div>
    );
  }

  const handleFieldResolved = (field) => {
    setPatient(p => ({ ...p, missingFields: p.missingFields.filter(f => f !== field) }));
  };

  const tabs = [
    { id: 'overview', label: 'Overview', icon: <User size={15} />, badge: patient.missingFields?.length },
    { id: 'medications', label: 'Medications', icon: <Pill size={15} />, badge: patient.medications?.length },
    { id: 'treatments', label: 'Treatments', icon: <Stethoscope size={15} />, badge: patient.treatments?.length },
    { id: 'documents', label: 'Documents', icon: <UploadCloud size={15} />, badge: patient.documents?.length },
    { id: 'summary', label: 'Discharge Summary', icon: <FileText size={15} />, badge: 0 },
    { id: 'notes', label: 'Clinical Notes', icon: <PenLine size={15} />, badge: 0 },
  ];

  const statusMap = {
    'Pending Summary': { cls: 'badge-pending', dot: 'bg-amber-400' },
    'Draft Ready':     { cls: 'badge-ready',   dot: 'bg-accent' },
    'Flagged':         { cls: 'badge-flagged',  dot: 'bg-red-400' },
    'Processing':      { cls: 'badge-processing', dot: 'bg-primary' },
    'Finalized':       { cls: 'badge-ready',    dot: 'bg-accent' },
  };
  const sm = statusMap[patient.status] ?? statusMap['Pending Summary'];

  return (
    <div className="flex flex-col h-full animate-fade-in">
      {/* Patient Header Banner */}
      <div className="glass-panel border-b border-white/6 px-8 py-5 flex-shrink-0" style={{background: 'linear-gradient(135deg, rgba(79,142,247,0.06) 0%, rgba(17,24,39,0.85) 100%)'}}>
        <div className="flex items-center gap-5">
          <button
            onClick={() => navigate('/')}
            className="w-9 h-9 rounded-lg bg-white/5 hover:bg-white/10 flex items-center justify-center text-textMuted hover:text-white transition-colors flex-shrink-0"
          >
            <ArrowLeft size={18} />
          </button>

          {/* Avatar */}
          <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-primary to-accent flex items-center justify-center text-white font-bold text-xl flex-shrink-0 shadow-lg shadow-primary/20">
            {patient.name.split(' ').map(n => n[0]).join('').slice(0, 2)}
          </div>

          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-3 mb-1">
              <h1 className="text-2xl font-bold text-white">{patient.name}</h1>
              <span className={sm.cls}><span className={`w-1.5 h-1.5 rounded-full ${sm.dot} inline-block`} /> {patient.status}</span>
              {patient.missingFields?.length > 0 && (
                <span className="flex items-center gap-1 text-xs text-amber-400 bg-amber-500/10 border border-amber-500/20 px-2 py-0.5 rounded-full">
                  <AlertCircle size={11} /> {patient.missingFields.length} fields missing
                </span>
              )}
            </div>
            <div className="flex flex-wrap items-center gap-x-5 gap-y-1 text-sm text-textMuted">
              <span className="mono text-xs bg-black/30 px-2 py-0.5 rounded border border-white/5">MRN: {patient.mrn}</span>
              <span className="flex items-center gap-1.5"><User size={13} /> {patient.age}y · {patient.gender}</span>
              <span className="flex items-center gap-1.5"><Building2 size={13} /> {patient.ward} · {patient.bed || 'No bed'}</span>
              <span className="flex items-center gap-1.5"><Stethoscope size={13} /> {patient.attendingPhysician || 'Unassigned'}</span>
              <span className="flex items-center gap-1.5"><Clock size={13} /> {patient.daysAdmitted} days admitted</span>
            </div>
          </div>

          {/* Quick action buttons */}
          <div className="flex items-center gap-2 flex-shrink-0">
            <button
              onClick={() => setActiveTab('documents')}
              className="btn-ghost text-xs"
            >
              <UploadCloud size={14} /> Upload Doc
            </button>
            <button
              onClick={() => setActiveTab('summary')}
              className="btn-primary text-xs"
            >
              <FileText size={14} /> View Summary
            </button>
          </div>
        </div>
      </div>

      {patient.isParsing && (
        <div className="bg-primary/10 border-b border-primary/20 px-8 py-2.5 flex items-center gap-3 shadow-inner">
          <Activity size={16} className="text-primary animate-spin" />
          <span className="text-sm font-semibold text-primary">AI is currently extracting medical details from uploaded documents. Tabs will auto-update shortly.</span>
        </div>
      )}

      {/* Tab Bar */}
      <div className="flex items-center gap-1 px-8 border-b border-white/6 bg-black/15 flex-shrink-0 overflow-x-auto">
        {tabs.map(tab => (
          <Tab
            key={tab.id}
            id={tab.id}
            label={tab.label}
            icon={tab.icon}
            active={activeTab === tab.id}
            onClick={setActiveTab}
            badge={tab.badge}
          />
        ))}
      </div>

      {/* Tab Content */}
      <div className="flex-1 overflow-y-auto p-8">
        <div className="max-w-5xl mx-auto animate-fade-in" key={activeTab}>
          {activeTab === 'overview' && (
            <OverviewTab patient={patient} onFieldResolved={handleFieldResolved} />
          )}
          {activeTab === 'medications' && (
            <MedicationsTab patient={patient} onReload={loadPatient} />
          )}
          {activeTab === 'treatments' && (
            <TreatmentsTab patient={patient} onReload={loadPatient} />
          )}
          {activeTab === 'documents' && (
            <DocumentsTab patient={patient} onReload={loadPatient} />
          )}
          {activeTab === 'summary' && (
            <DischargeSummaryTab patient={patient} />
          )}
          {activeTab === 'notes' && (
            <NotesTab patient={patient} />
          )}
        </div>
      </div>
    </div>
  );
}
