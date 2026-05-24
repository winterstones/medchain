import { useState, useEffect } from 'react';
import { Header } from './components/Header';
import { DoctorPortal } from './components/DoctorPortal';
import { PharmacyPortal } from './components/PharmacyPortal';
import { Explorer } from './components/Explorer';

function App() {
  const [activeTab, setActiveTab] = useState('doctor'); // 'doctor' ou 'pharmacist'
  const [authToken, setAuthToken] = useState(null);
  const [transferredPrescriptionId, setTransferredPrescriptionId] = useState(null);

  // --- FETCH MOCK TOKEN ON MOUNT ---
  useEffect(() => {
    fetch("http://localhost:8000/api/v1/auth/mock-token")
      .then(res => res.json())
      .then(data => setAuthToken(data.access_token))
      .catch(err => console.error("Erreur Auth:", err));
  }, []);

  const handleUploadSuccess = (prescriptionId) => {
    setTransferredPrescriptionId(prescriptionId);
  };

  return (
    <div className="flex flex-col min-h-screen p-6 font-mono text-slate-200">
      <Header activeTab={activeTab} setActiveTab={setActiveTab} />

      {activeTab === 'doctor' && (
        <DoctorPortal 
          activeTab={activeTab} 
          authToken={authToken} 
          onUploadSuccess={handleUploadSuccess}
        />
      )}

      {activeTab === 'pharmacist' && (
        <PharmacyPortal 
          initialPrescriptionId={transferredPrescriptionId}
          authToken={authToken}
          activeTab={activeTab}
        />
      )}

      {activeTab === 'explorer' && (
        <div className="flex-1 overflow-hidden bg-brand-slate/20 rounded-xl border border-brand-dimmed p-6">
          <Explorer />
        </div>
      )}
    </div>
  );
}

export default App;