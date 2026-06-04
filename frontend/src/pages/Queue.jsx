import React, { useEffect, useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAppStore } from '../store/useAppStore';
import { getPatients, createPatient, deletePatient } from '../api/client';
import {
  User, Clock, ShieldAlert, CheckCircle2, ChevronRight, Activity,
  Plus, Search, Filter, Trash2, X, AlertCircle, Building2, Stethoscope, Calendar
} from 'lucide-react';

const WARDS = ['Cardiology', 'Neurology', 'Oncology', 'Orthopedics', 'ICU', 'General Medicine', 'Pediatrics', 'Obstetrics'];

function StatusBadge({ status }) {
  const cfg = {
    'Pending Summary': { cls: 'badge-pending', icon: <Clock size={12} /> },
    'Processing':      { cls: 'badge-processing', icon: <Activity size={12} className="animate-spin" /> },
    'Draft Ready':     { cls: 'badge-ready', icon: <CheckCircle2 size={12} /> },
    'Flagged':         { cls: 'badge-flagged', icon: <ShieldAlert size={12} /> },
    'Finalized':       { cls: 'badge-ready', icon: <CheckCircle2 size={12} /> },
  };
  const { cls = 'badge-pending', icon = null } = cfg[status] ?? {};
  return <span className={cls}>{icon} {status}</span>;
}

function AddPatientModal({ onClose, onCreated }) {
  const [form, setForm] = useState({
    name: '', age: '', gender: 'Male', dob: '', ward: 'Cardiology',
    bed: '', admissionDate: new Date().toISOString().slice(0, 10),
    attendingPhysician: '', diagnoses: '', allergies: '',
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.name || !form.age || !form.dob) {
      setError('Name, age, and date of birth are required.');
      return;
    }
    setSaving(true);
    setError('');
    try {
      const patient = await createPatient({
        ...form,
        age: parseInt(form.age, 10),
        diagnoses: form.diagnoses.split('\n').map(s => s.trim()).filter(Boolean),
        allergies: form.allergies.split(',').map(s => s.trim()).filter(Boolean),
      });
      onCreated(patient);
      onClose();
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to create patient.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4" style={{background:'rgba(0,0,0,0.65)', backdropFilter:'blur(6px)'}}>
      <div className="glass-panel rounded-2xl w-full max-w-2xl animate-slide-up overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-8 py-5 border-b border-white/8">
          <div>
            <h2 className="text-xl font-bold text-white">Add New Patient</h2>
            <p className="text-textMuted text-sm mt-0.5">Enter patient admission details below</p>
          </div>
          <button onClick={onClose} className="w-9 h-9 rounded-lg bg-white/5 hover:bg-white/10 flex items-center justify-center text-textMuted hover:text-white transition-colors">
            <X size={18} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-8 space-y-5 max-h-[70vh] overflow-y-auto">
          {error && (
            <div className="flex items-center gap-2 bg-red-500/10 border border-red-500/20 text-red-400 rounded-lg p-3 text-sm">
              <AlertCircle size={16} /> {error}
            </div>
          )}

          <div className="grid grid-cols-2 gap-4">
            <div className="col-span-2">
              <label className="section-header block mb-2">Full Name *</label>
              <input className="input-field" placeholder="e.g. John Doe" value={form.name} onChange={e => set('name', e.target.value)} required />
            </div>

            <div>
              <label className="section-header block mb-2">Age *</label>
              <input type="number" min="0" max="130" className="input-field" placeholder="Years" value={form.age} onChange={e => set('age', e.target.value)} required />
            </div>
            <div>
              <label className="section-header block mb-2">Gender</label>
              <select className="input-field" value={form.gender} onChange={e => set('gender', e.target.value)}>
                <option>Male</option><option>Female</option><option>Other</option>
              </select>
            </div>

            <div>
              <label className="section-header block mb-2">Date of Birth *</label>
              <input type="date" className="input-field" value={form.dob} onChange={e => set('dob', e.target.value)} required />
            </div>
            <div>
              <label className="section-header block mb-2">Admission Date</label>
              <input type="date" className="input-field" value={form.admissionDate} onChange={e => set('admissionDate', e.target.value)} />
            </div>

            <div>
              <label className="section-header block mb-2">Ward</label>
              <select className="input-field" value={form.ward} onChange={e => set('ward', e.target.value)}>
                {WARDS.map(w => <option key={w}>{w}</option>)}
              </select>
            </div>
            <div>
              <label className="section-header block mb-2">Bed</label>
              <input className="input-field" placeholder="e.g. C-204" value={form.bed} onChange={e => set('bed', e.target.value)} />
            </div>

            <div className="col-span-2">
              <label className="section-header block mb-2">Attending Physician</label>
              <input className="input-field" placeholder="e.g. Dr. Sarah Chen" value={form.attendingPhysician} onChange={e => set('attendingPhysician', e.target.value)} />
            </div>

            <div className="col-span-2">
              <label className="section-header block mb-2">Initial Diagnoses (one per line)</label>
              <textarea className="input-field" rows={3} placeholder="Hypertension&#10;Type 2 Diabetes Mellitus" value={form.diagnoses} onChange={e => set('diagnoses', e.target.value)} />
            </div>

            <div className="col-span-2">
              <label className="section-header block mb-2">Allergies (comma separated)</label>
              <input className="input-field" placeholder="e.g. Penicillin, Sulfa drugs" value={form.allergies} onChange={e => set('allergies', e.target.value)} />
            </div>
          </div>

          <div className="flex items-center gap-3 pt-2">
            <button type="button" onClick={onClose} className="btn-ghost flex-1">Cancel</button>
            <button type="submit" disabled={saving} className="btn-primary flex-1 justify-center">
              {saving ? <><Activity size={16} className="animate-spin" /> Creating...</> : <><Plus size={16} /> Add Patient</>}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default function Queue() {
  const [patients, setPatients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [filterStatus, setFilterStatus] = useState('All');
  const [filterWard, setFilterWard] = useState('All');
  const [showAddModal, setShowAddModal] = useState(false);
  const [deletingId, setDeletingId] = useState(null);

  const navigate = useNavigate();
  const setCurrentPatient = useAppStore(s => s.setCurrentPatient);
  const setSelectedPatientId = useAppStore(s => s.setSelectedPatientId);

  const fetchPatients = useCallback(async () => {
    try {
      setLoading(true);
      const data = await getPatients();
      setPatients(data);
    } catch (err) {
      console.error('Failed to load patients', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchPatients(); }, [fetchPatients]);

  const handlePatientClick = (patient) => {
    setCurrentPatient(patient);
    setSelectedPatientId(patient.mrn);
    navigate(`/patient/${patient.mrn}`);
  };

  const handleDelete = async (e, mrn) => {
    e.stopPropagation();
    if (!window.confirm('Delete this patient? This cannot be undone.')) return;
    setDeletingId(mrn);
    try {
      await deletePatient(mrn);
      setPatients(ps => ps.filter(p => p.mrn !== mrn));
    } catch (err) {
      console.error(err);
    } finally {
      setDeletingId(null);
    }
  };

  const statuses = ['All', 'Pending Summary', 'Processing', 'Draft Ready', 'Flagged', 'Finalized'];
  const wards = ['All', ...Array.from(new Set(patients.map(p => p.ward)))];

  const filtered = patients.filter(p => {
    const matchSearch = p.name.toLowerCase().includes(search.toLowerCase()) ||
      p.mrn.toLowerCase().includes(search.toLowerCase()) ||
      p.ward.toLowerCase().includes(search.toLowerCase());
    const matchStatus = filterStatus === 'All' || p.status === filterStatus;
    const matchWard = filterWard === 'All' || p.ward === filterWard;
    return matchSearch && matchStatus && matchWard;
  });

  const stats = {
    total: patients.length,
    pending: patients.filter(p => p.status === 'Pending Summary').length,
    ready: patients.filter(p => p.status === 'Draft Ready').length,
    flagged: patients.filter(p => p.status === 'Flagged').length,
  };

  return (
    <div className="p-8 max-w-6xl mx-auto animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-white/60">
            Patient Queue
          </h1>
          <p className="text-textMuted mt-1.5">Manage and review discharge summaries for admitted patients.</p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="btn-primary"
          id="add-patient-btn"
        >
          <Plus size={18} /> Add Patient
        </button>
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-4 gap-4 mb-8">
        {[
          { label: 'Total Patients', value: stats.total, color: 'text-white', bg: 'bg-white/5' },
          { label: 'Pending Summary', value: stats.pending, color: 'text-amber-400', bg: 'bg-amber-500/8' },
          { label: 'Drafts Ready', value: stats.ready, color: 'text-accent', bg: 'bg-accent/8' },
          { label: 'Flagged', value: stats.flagged, color: 'text-red-400', bg: 'bg-red-500/8' },
        ].map(({ label, value, color, bg }) => (
          <div key={label} className={`glass-card rounded-xl p-5 ${bg}`}>
            <p className="section-header mb-2">{label}</p>
            <p className={`text-3xl font-bold ${color}`}>{value}</p>
          </div>
        ))}
      </div>

      {/* Search & Filters */}
      <div className="flex items-center gap-3 mb-6">
        <div className="relative flex-1">
          <Search size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-textMuted" />
          <input
            className="input-field pl-10"
            placeholder="Search by name, MRN, or ward..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            id="patient-search"
          />
        </div>

        <div className="flex items-center gap-2">
          <Filter size={14} className="text-textMuted" />
          {statuses.map(s => (
            <button
              key={s}
              onClick={() => setFilterStatus(s)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                filterStatus === s
                  ? 'bg-primary/20 text-primary border border-primary/30'
                  : 'text-textMuted hover:text-white hover:bg-white/5'
              }`}
            >{s}</button>
          ))}
        </div>

        <select
          className="input-field w-auto"
          value={filterWard}
          onChange={e => setFilterWard(e.target.value)}
        >
          {wards.map(w => <option key={w} value={w}>{w}</option>)}
        </select>
      </div>

      {/* Patient List */}
      {loading ? (
        <div className="flex items-center justify-center h-64">
          <div className="flex flex-col items-center gap-4">
            <div className="w-10 h-10 border-4 border-primary/30 border-t-primary rounded-full animate-spin" />
            <span className="text-textMuted font-medium">Loading patient data...</span>
          </div>
        </div>
      ) : filtered.length === 0 ? (
        <div className="flex flex-col items-center justify-center h-48 text-textMuted">
          <User size={48} className="mb-4 opacity-20" />
          <p className="font-medium">No patients found</p>
          <p className="text-sm mt-1">Try adjusting your search or filters, or add a new patient.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {filtered.map((patient, idx) => (
            <div
              key={patient.mrn}
              id={`patient-card-${patient.mrn}`}
              onClick={() => handlePatientClick(patient)}
              className="glass-card rounded-xl p-5 flex items-center gap-5 cursor-pointer hover:bg-white/5 hover:-translate-y-0.5 hover:border-white/12 transition-all duration-250 group"
              style={{ animationDelay: `${idx * 0.05}s` }}
            >
              {/* Avatar */}
              <div className="w-12 h-12 rounded-full bg-gradient-to-br from-primary/20 to-accent/20 flex items-center justify-center text-white font-bold text-lg flex-shrink-0 group-hover:from-primary/30 group-hover:to-accent/30 transition-all">
                {patient.name.split(' ').map(n => n[0]).join('').slice(0, 2)}
              </div>

              {/* Info */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-3 mb-1.5">
                  <h3 className="text-base font-bold text-white">{patient.name}</h3>
                  <span className="text-xs mono text-textMuted bg-black/30 px-2 py-0.5 rounded border border-white/5">
                    MRN: {patient.mrn}
                  </span>
                  {patient.missingFields?.length > 0 && (
                    <span className="flex items-center gap-1 text-xs text-amber-400 bg-amber-500/10 border border-amber-500/20 px-2 py-0.5 rounded-full">
                      <AlertCircle size={11} /> {patient.missingFields.length} missing
                    </span>
                  )}
                </div>
                <div className="flex flex-wrap items-center gap-x-5 gap-y-1 text-sm text-textMuted">
                  <span className="flex items-center gap-1.5">
                    <Building2 size={13} /> {patient.ward} · {patient.bed || 'No bed'}
                  </span>
                  <span className="flex items-center gap-1.5">
                    <Calendar size={13} /> Admitted {patient.daysAdmitted}d ago
                  </span>
                  <span className="flex items-center gap-1.5">
                    <Stethoscope size={13} /> {patient.attendingPhysician || 'Unassigned'}
                  </span>
                  {patient.diagnoses?.length > 0 && (
                    <span className="text-textMuted truncate max-w-xs">
                      {patient.diagnoses[0]}{patient.diagnoses.length > 1 ? ` +${patient.diagnoses.length - 1}` : ''}
                    </span>
                  )}
                </div>
              </div>

              {/* Status + Actions */}
              <div className="flex items-center gap-4 flex-shrink-0">
                <StatusBadge status={patient.status} />
                <button
                  onClick={(e) => handleDelete(e, patient.mrn)}
                  disabled={deletingId === patient.mrn}
                  className="w-8 h-8 rounded-lg bg-white/0 hover:bg-red-500/15 flex items-center justify-center text-textMuted hover:text-red-400 transition-all opacity-0 group-hover:opacity-100"
                  title="Delete patient"
                >
                  {deletingId === patient.mrn ? <Activity size={14} className="animate-spin" /> : <Trash2 size={14} />}
                </button>
                <div className="w-8 h-8 rounded-lg bg-white/5 flex items-center justify-center text-textMuted group-hover:bg-primary/20 group-hover:text-primary transition-all">
                  <ChevronRight size={16} />
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {showAddModal && (
        <AddPatientModal
          onClose={() => setShowAddModal(false)}
          onCreated={(p) => setPatients(prev => [...prev, p])}
        />
      )}
    </div>
  );
}
