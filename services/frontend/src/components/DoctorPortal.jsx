import { ShieldCheck } from 'lucide-react';
import { useState, useRef } from 'react';
import { MerkleTreeViewer } from './MerkleTreeViewer';
import { AIResultViewer } from './AIResultViewer';
import { useWebSocket } from '../hooks/useWebSocket';

export function DoctorPortal({ activeTab, authToken, onUploadSuccess }) {
  const [isDragging, setIsDragging] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState(null);
  const [correlationId, setCorrelationId] = useState(null);
  const fileInputRef = useRef(null);

  const [blockchainStatus, setBlockchainStatus] = useState("Awaiting Sync");
  const [merkleRoot, setMerkleRoot] = useState("0x000...000");
  const [utxosCount, setUtxosCount] = useState(0);
  const [medications, setMedications] = useState([]);
  const [generatedPrescriptionId, setGeneratedPrescriptionId] = useState(null);
  const [metadata, setMetadata] = useState(null);

  const resetDoctorState = () => {
    setUploadStatus(null); 
    setMedications([]); 
    setGeneratedPrescriptionId(null); 
    setMetadata(null);
    setBlockchainStatus("Awaiting Sync");
  };

  const handleDragEnter = (e) => { e.preventDefault(); e.stopPropagation(); setIsDragging(true); };
  const handleDragOver = (e) => { e.preventDefault(); e.stopPropagation(); setIsDragging(true); };
  const handleDragLeave = (e) => { e.preventDefault(); e.stopPropagation(); setIsDragging(false); };
  
  const handleDrop = (e) => {
    e.preventDefault(); e.stopPropagation(); setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      setSelectedFile(e.dataTransfer.files[0]);
      resetDoctorState();
    }
  };
  
  const handleFileInput = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      setSelectedFile(e.target.files[0]);
      resetDoctorState();
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) return;
    setIsUploading(true);
    resetDoctorState();

    const formData = new FormData();
    formData.append("file", selectedFile);

    try {
      const response = await fetch("http://localhost:8000/api/v1/prescriptions/upload", {
        method: "POST",
        headers: {
          "Authorization": `Bearer ${authToken}`
        },
        body: formData,
      });

      if (response.ok) {
        const data = await response.json();
        setCorrelationId(data.correlation_id);
        setUploadStatus({ type: "success", message: "Transmission réussie. En attente d'analyse..." });
      } else {
        setUploadStatus({ type: "error", message: "Erreur lors de l'envoi au serveur." });
      }
    } catch (error) {
      setUploadStatus({ type: "error", message: "Serveur API injoignable." });
    } finally {
      setIsUploading(false);
    }
  };

  // Connection WebSocket via le custom hook
  useWebSocket({
    correlationId,
    activeTab,
    setBlockchainStatus,
    onScanned: (data) => {
      setUploadStatus({ type: "success", message: "Analyse IA terminée. Génération de la Blockchain..." });
      if (data.medications) setMedications(data.medications);
      if (data.metadata) setMetadata(data.metadata);
    },
    onMinted: (data) => {
      setMerkleRoot(data.merkle_root);
      setUtxosCount(data.utxos_count);
      setGeneratedPrescriptionId(data.prescription_id);
      setUploadStatus({ type: "success", message: "Sécurisation terminée avec succès !" });
      
      // Remonter l'ID au parent (App) pour pré-remplir le côté pharmacien si besoin
      if (onUploadSuccess) {
        onUploadSuccess(data.prescription_id);
      }
    }
  });

  return (
    <main className="grid flex-1 grid-cols-1 gap-6 lg:grid-cols-3">
      {/* Colonne Gauche: Scan */}
      <div className="relative col-span-1 p-6 overflow-hidden border rounded-lg border-brand-dimmed bg-brand-dark/80 backdrop-blur-sm shadow-neon flex flex-col">
        <h2 className="flex items-center gap-2 pb-2 mb-4 text-lg border-b text-brand-neon border-brand-dimmed/50">
          <ShieldCheck size={20} />
          SCANNER D'ORDONNANCE (ÉMISSION)
        </h2>
        <div 
          onDragEnter={handleDragEnter} onDragOver={handleDragOver} onDragLeave={handleDragLeave} onDrop={handleDrop} onClick={() => fileInputRef.current.click()}
          className={`flex flex-col items-center justify-center h-48 border-2 border-dashed rounded transition-colors duration-200 cursor-pointer ${
            isDragging ? 'border-brand-neon bg-brand-neon/10 text-brand-neon' : 'border-brand-dimmed/30 bg-brand-slate/30 text-slate-500'
          }`}
        >
          <input type="file" ref={fileInputRef} onChange={handleFileInput} className="hidden" accept="image/*,application/pdf" />
          {selectedFile ? (
            <span className="font-bold text-brand-neon text-center">Fichier prêt : {selectedFile.name}</span>
          ) : (
            <span>[ GLISSEZ-DÉPOSEZ LE FICHIER ICI ]</span>
          )}
        </div>
        
        {selectedFile && (
          <div className="flex flex-col items-center gap-4 mt-6">
            <button
              onClick={handleUpload} disabled={isUploading}
              className={`px-6 py-2 border rounded font-bold uppercase tracking-widest transition-all ${
                isUploading ? 'border-brand-dimmed text-brand-dimmed cursor-not-allowed' : 'border-brand-neon text-brand-neon hover:bg-brand-neon hover:text-brand-dark shadow-neon'
              }`}
            >
              {isUploading ? 'Transmission...' : 'Initier le scan IA'}
            </button>
            {uploadStatus && (
              <p className={`text-sm text-center ${uploadStatus.type === 'success' ? 'text-green-400' : 'text-red-400'}`}>
                {uploadStatus.message}
              </p>
            )}
            {generatedPrescriptionId && (
              <div className="p-3 mt-4 text-sm text-center border rounded bg-brand-neon/10 border-brand-neon/50">
                <p className="text-slate-400">ID Ordonnance à transmettre au patient :</p>
                <p className="font-bold select-all text-brand-neon">{generatedPrescriptionId}</p>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Colonne Droite: Status */}
      <div className="grid grid-cols-1 md:grid-cols-2 col-span-1 lg:col-span-2 gap-6">
        <div className="flex flex-col p-6 border rounded-lg border-brand-dimmed bg-brand-dark/80 backdrop-blur-sm shadow-neon">
          <h2 className="pb-2 mb-4 text-lg border-b text-brand-neon border-brand-dimmed/50">SÉCURITÉ BLOCKCHAIN</h2>
          
          {/* Explication éducative */}
          <div className="p-3 mb-4 text-xs border rounded bg-brand-slate/30 border-brand-dimmed/50 text-slate-300">
            <strong className="block mb-1 text-brand-neon">Pourquoi la Blockchain ? (Privacy by Design)</strong>
            Les données médicales ne sont jamais stockées en clair. Chaque médicament est haché cryptographiquement. Si un fraudeur modifie une seule lettre, la <strong className="text-slate-100">Racine de Merkle</strong> change intégralement, prouvant la fraude instantanément.
          </div>

          <div className="p-3 mb-6 text-xs border rounded bg-amber-900/30 border-amber-500/50 text-amber-200/80">
            <strong className="block mb-1 text-amber-400">Note sur l'Architecture (Consensus)</strong>
            Cette démo utilise un <strong>Proof of Work (PoW)</strong> pour simuler visuellement le temps de minage d'un bloc. Dans un véritable réseau de santé privé (Consortium), un <strong>Proof of Authority (PoA)</strong> serait le choix logique pour une validation instantanée et sans gaspillage énergétique.
          </div>

          {/* Pipeline Status */}
          {blockchainStatus !== "Awaiting Sync" && (
            <div className="flex justify-between items-center mb-6 text-[10px] sm:text-xs font-bold">
              {/* Step 1 */}
              <div className={`flex flex-col items-center transition-colors ${blockchainStatus === 'Processing AI/OCR...' ? 'text-brand-neon animate-pulse' : 'text-green-400'}`}>
                <div className={`w-6 h-6 rounded-full border-2 flex items-center justify-center mb-1 ${blockchainStatus === 'Processing AI/OCR...' ? 'border-brand-neon' : 'border-green-400 bg-green-400/20'}`}>1</div>
                <span>Extraction IA</span>
              </div>
              <div className={`flex-1 h-px mx-2 transition-colors ${blockchainStatus === 'Processing AI/OCR...' ? 'bg-brand-dimmed' : 'bg-green-400/50'}`}></div>
              
              {/* Step 2 */}
              <div className={`flex flex-col items-center transition-colors ${blockchainStatus === 'Processing AI/OCR...' ? 'text-slate-600' : (blockchainStatus === 'Minting UTXOs...' ? 'text-brand-neon animate-pulse' : 'text-green-400')}`}>
                <div className={`w-6 h-6 rounded-full border-2 flex items-center justify-center mb-1 ${blockchainStatus === 'Processing AI/OCR...' ? 'border-slate-600' : (blockchainStatus === 'Minting UTXOs...' ? 'border-brand-neon' : 'border-green-400 bg-green-400/20')}`}>2</div>
                <span>Création UTXOs</span>
              </div>
              <div className={`flex-1 h-px mx-2 transition-colors ${blockchainStatus === 'Synced & Verified' ? 'bg-green-400/50' : 'bg-brand-dimmed'}`}></div>
              
              {/* Step 3 */}
              <div className={`flex flex-col items-center transition-colors ${blockchainStatus === 'Synced & Verified' ? 'text-green-400' : 'text-slate-600'}`}>
                <div className={`w-6 h-6 rounded-full border-2 flex items-center justify-center mb-1 ${blockchainStatus === 'Synced & Verified' ? 'border-green-400 bg-green-400/20' : 'border-slate-600'}`}>3</div>
                <span>Validation Merkle</span>
              </div>
            </div>
          )}

          {/* État d'attente (Animation) */}
          {blockchainStatus === "Processing AI/OCR..." && (
            <div className="flex flex-col items-center justify-center p-6 border border-dashed rounded border-brand-neon/50 bg-brand-neon/5">
              <div className="w-8 h-8 mb-4 border-t-2 border-b-2 rounded-full border-brand-neon animate-spin"></div>
              <p className="font-bold text-center text-sm text-brand-neon animate-pulse">Extraction en cours...</p>
              <p className="mt-1 text-[10px] text-center text-brand-neon/70">Le LLM analyse le document...</p>
            </div>
          )}
          
          {/* État d'attente initiale */}
          {blockchainStatus === "Awaiting Sync" && (
            <div className="flex flex-col items-center justify-center p-8 border border-dashed rounded border-slate-700 bg-slate-800/30">
              <p className="text-sm text-center text-slate-500">En attente d'une ordonnance...</p>
            </div>
          )}

          {/* Action Manuelle Requise: Short ID */}
          {generatedPrescriptionId && blockchainStatus === "Synced & Verified" && (
            <div className="p-4 mb-6 border-2 border-brand-neon bg-brand-neon/10 rounded-xl text-center">
              <h3 className="text-brand-neon font-bold text-lg mb-2 flex items-center justify-center gap-2">
                <ShieldCheck className="w-5 h-5" /> 
                ACTION REQUISE : ANNOTATION PAPIER
              </h3>
              <p className="text-slate-200 text-sm mb-4">
                Veuillez écrire lisiblement le code d'identification suivant sur l'ordonnance papier avant de la remettre au patient :
              </p>
              <div className="text-4xl font-black text-white tracking-widest bg-brand-dark py-3 px-6 rounded-lg inline-block border border-brand-neon/50 shadow-[0_0_15px_rgba(45,212,191,0.3)]">
                {generatedPrescriptionId}
              </div>
              <p className="text-slate-400 text-xs mt-4">
                Ce code déterministe servira à la pharmacie pour retrouver les boîtes sécurisées sur la blockchain.
              </p>
            </div>
          )}
          
          <MerkleTreeViewer 
            blockchainStatus={blockchainStatus}
            medications={medications}
            merkleRoot={merkleRoot}
            utxosCount={utxosCount}
          />
        </div>

        <AIResultViewer metadata={metadata} medications={medications} />
      </div>
    </main>
  );
}
