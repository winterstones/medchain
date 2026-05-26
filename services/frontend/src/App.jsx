import { useState, useEffect } from 'react';
import { Header } from './components/Header';
import { DoctorPortal } from './components/DoctorPortal';
import { PharmacyPortal } from './components/PharmacyPortal';
import { Explorer } from './components/Explorer';

function App() {
  const [activeTab, setActiveTab] = useState('doctor');
  const [authToken, setAuthToken] = useState(null);
  const [transferredPrescriptionId, setTransferredPrescriptionId] = useState(null);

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
    <div className="flex flex-col min-h-screen font-sans text-rhine-charcoal">
      <Header activeTab={activeTab} setActiveTab={setActiveTab} />

      <main className="flex-1 px-4 pb-8 md:px-8 lg:px-12 max-w-[1400px] w-full mx-auto">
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
          <Explorer />
        )}
      </main>

      {/* Rhine Lab Footer Bar */}
      <footer className="mt-auto bg-rhine-dark text-white/60 border-t-2 border-rhine-accent">
        <div className="max-w-[1400px] mx-auto px-4 md:px-8 lg:px-12 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            {/* Rhine Lab infinity logo */}
            <svg width="28" height="16" viewBox="0 0 28 16" fill="none" className="text-rhine-accent">
              <path d="M7 8C7 5.24 4.76 3 2 3C2 3 0 3 0 5.5C0 8 2 8 2 8C2 8 0 8 0 10.5C0 13 2 13 2 13C4.76 13 7 10.76 7 8Z" stroke="currentColor" strokeWidth="1.5"/>
              <path d="M21 8C21 5.24 23.24 3 26 3C26 3 28 3 28 5.5C28 8 26 8 26 8C26 8 28 8 28 10.5C28 13 26 13 26 13C23.24 13 21 10.76 21 8Z" stroke="currentColor" strokeWidth="1.5"/>
              <path d="M7 8H21" stroke="currentColor" strokeWidth="1.5"/>
            </svg>
            <div>
              <span className="text-[10px] font-bold tracking-[0.2em] uppercase text-white/40">Powered by</span>
              <span className="text-xs font-bold text-rhine-accent ml-2 tracking-wider">MEDCHAIN</span>
            </div>
          </div>
          <div className="text-[10px] tracking-wider uppercase text-white/30 hidden sm:block">
            Rhine Lab · Pioneer Project · Blockchain Medical Network
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;