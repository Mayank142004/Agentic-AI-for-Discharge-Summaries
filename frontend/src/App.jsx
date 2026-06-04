import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Queue from './pages/Queue';
import PatientDetails from './pages/PatientDetails';
import UploadViewer from './pages/UploadViewer';
import SummaryDraft from './pages/SummaryDraft';
import MedRecon from './pages/MedRecon';
import AgentTrace from './pages/AgentTrace';
import LearningDashboard from './pages/LearningDashboard';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Queue />} />
          <Route path="patient/:patientId" element={<PatientDetails />} />
          <Route path="upload" element={<UploadViewer />} />
          <Route path="draft" element={<SummaryDraft />} />
          <Route path="med-recon" element={<MedRecon />} />
          <Route path="trace" element={<AgentTrace />} />
          <Route path="learning" element={<LearningDashboard />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
