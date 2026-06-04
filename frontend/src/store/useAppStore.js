import { create } from 'zustand'

export const useAppStore = create((set, get) => ({
  // Selected patient (for legacy pages)
  selectedPatientId: null,
  setSelectedPatientId: (id) => set({ selectedPatientId: id }),

  // Full patients list (cache)
  patients: [],
  setPatients: (patients) => set({ patients }),
  updatePatient: (mrn, updates) =>
    set((state) => ({
      patients: state.patients.map((p) =>
        p.mrn === mrn ? { ...p, ...updates } : p
      ),
    })),

  // Current patient details (full object)
  currentPatient: null,
  setCurrentPatient: (patient) => set({ currentPatient: patient, selectedPatientId: patient?.mrn ?? null }),

  // Agent trace
  agentTrace: [],
  setAgentTrace: (trace) => set({ agentTrace: trace }),

  // Metrics
  metrics: null,
  setMetrics: (metrics) => set({ metrics }),
}))
