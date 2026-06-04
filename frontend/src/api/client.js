import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
});

// ─── Patients ───────────────────────────────────────────────────
export const getPatients = async () => {
  const response = await apiClient.get('/patients');
  return response.data.patients;
};

export const getPatient = async (patientId) => {
  const response = await apiClient.get(`/patients/${patientId}`);
  return response.data;
};

export const createPatient = async (patientData) => {
  const response = await apiClient.post('/patients', patientData);
  return response.data;
};

export const deletePatient = async (patientId) => {
  const response = await apiClient.delete(`/patients/${patientId}`);
  return response.data;
};

export const updatePatientNotes = async (patientId, notes) => {
  const response = await apiClient.patch(`/patients/${patientId}/notes`, { notes });
  return response.data;
};

// ─── Medications ─────────────────────────────────────────────────
export const addMedication = async (patientId, med) => {
  const response = await apiClient.post(`/patients/${patientId}/medications`, med);
  return response.data;
};

export const deleteMedication = async (patientId, medIndex) => {
  const response = await apiClient.delete(`/patients/${patientId}/medications/${medIndex}`);
  return response.data;
};

// ─── Treatments ──────────────────────────────────────────────────
export const addTreatment = async (patientId, treatment) => {
  const response = await apiClient.post(`/patients/${patientId}/treatments`, treatment);
  return response.data;
};

export const deleteTreatment = async (patientId, txIndex) => {
  const response = await apiClient.delete(`/patients/${patientId}/treatments/${txIndex}`);
  return response.data;
};

// ─── Missing fields ───────────────────────────────────────────────
export const resolveMissingField = async (patientId, field, value) => {
  const response = await apiClient.post(`/patients/${patientId}/resolve-missing`, { field, value });
  return response.data;
};

// ─── Documents ────────────────────────────────────────────────────
export const uploadDocument = async (patientId, file, label = 'Medical Record') => {
  const formData = new FormData();
  formData.append('file', file);
  const response = await apiClient.post(`/upload/${patientId}?label=${encodeURIComponent(label)}`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
  return response.data;
};

export const getDocuments = async (patientId) => {
  const response = await apiClient.get(`/patients/${patientId}/documents`);
  return response.data.documents;
};

export const deleteDocument = async (patientId, docIndex) => {
  const response = await apiClient.delete(`/patients/${patientId}/documents/${docIndex}`);
  return response.data;
};

// ─── Agent ────────────────────────────────────────────────────────
export const generateSummary = async (patientId, filePaths = null, useOllama = false, ollamaModel = 'llama3:latest') => {
  const body = {
    use_ollama: useOllama,
    ollama_model: ollamaModel,
  };
  if (filePaths !== null) {
    body.file_paths = filePaths;
  }
  const response = await apiClient.post(`/generate/${patientId}`, body);
  return response.data;
};

export const getOllamaModels = async () => {
  const response = await apiClient.get('/ollama/models');
  return response.data;
};

export const getSummary = async (patientId) => {
  const response = await apiClient.get(`/summary/${patientId}`);
  return response.data;
};

export const getTrace = async (patientId) => {
  const response = await apiClient.get(`/trace/${patientId}`);
  return response.data;
};

export const getMetrics = async () => {
  const response = await apiClient.get('/metrics');
  return response.data;
};
