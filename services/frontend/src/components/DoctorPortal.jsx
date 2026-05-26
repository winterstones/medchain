import { ShieldCheck, Upload, FileText } from 'lucide-react';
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
      
      if (onUploadSuccess) {
        onUploadSuccess(data.prescription_id);
      }
    }
  });

  return (
    <main className="grid flex-1 grid-cols-1 gap-6 lg:grid-cols-3 mt-6 rhine-appear">
      {/* Colonne Gauche: Scanner */}
      <div className="col-span-1 rhine-panel-accent p-6 flex flex-col">
        <h2 className="flex items-center gap-2 pb-3 mb-5 text-sm font-display font-bold uppercase tracking-[0.15em] text-rhine-charcoal border-b border-rhine-border/40">
          <div className="w-8 h-8 rounded-lg bg-rhine-accent/10 flex items-center justify-center">
            <ShieldCheck size={18} className="text-rhine-accent" />
          </div>
          Scanner d'ordonnance
        </h2>

        {/* Drop Zone */}
        <div 
          onDragEnter={handleDragEnter} onDragOver={handleDragOver} onDragLeave={handleDragLeave} onDrop={handleDrop} onClick={() => fileInputRef.current.click()}
          className={`flex flex-col items-center justify-center h-48 border-2 border-dashed rounded-lg transition-all duration-300 cursor-pointer group ${
            isDragging 
              ? 'border-rhine-accent bg-rhine-accent/5 scale-[1.01]' 
              : 'border-rhine-border hover:border-rhine-accent/40 bg-rhine-bg/50 hover:bg-rhine-accent/5'
          }`}
        >
          <input type="file" ref={fileInputRef} onChange={handleFileInput} className="hidden" accept="image/*,application/pdf" />
          {selectedFile ? (
            <div className="flex flex-col items-center gap-2">
              <div className="w-10 h-10 rounded-lg bg-rhine-accent/10 flex items-center justify-center">
                <FileText size={20} className="text-rhine-accent" />
              </div>
              <span className="font-semibold text-rhine-accent text-center text-sm">{selectedFile.name}</span>
              <span className="text-[10px] text-rhine-muted">Fichier prêt pour l'analyse</span>
            </div>
          ) : (
            <div className="flex flex-col items-center gap-2">
              <div className="w-12 h-12 rounded-xl bg-rhine-panel flex items-center justify-center group-hover:bg-rhine-accent/10 transition-colors">
                <Upload size={22} className="text-rhine-muted group-hover:text-rhine-accent transition-colors" />
              </div>
              <span className="text-sm font-medium text-rhine-steel">Glissez-déposez le fichier ici</span>
              <span className="text-[10px] text-rhine-muted">ou cliquez pour sélectionner</span>
            </div>
          )}
        </div>
        
        {selectedFile && (
          <div className="flex flex-col items-center gap-3 mt-5">
            <button
              onClick={handleUpload} disabled={isUploading}
              className={`w-full rhine-btn ${
                isUploading 
                  ? 'bg-rhine-panel text-rhine-muted cursor-not-allowed' 
                  : 'rhine-btn-primary'
              }`}
            >
              {isUploading ? 'Transmission...' : 'Initier le Scan IA'}
            </button>
            {uploadStatus && (
              <p className={`text-xs text-center font-medium ${uploadStatus.type === 'success' ? 'text-rhine-success' : 'text-rhine-danger'}`}>
                {uploadStatus.message}
              </p>
            )}
          </div>
        )}
      </div>

      {/* Colonne Droite: Status */}
      <div className="grid grid-cols-1 md:grid-cols-2 col-span-1 lg:col-span-2 gap-6">
        <div className="flex flex-col rhine-panel-accent p-6">
          <h2 className="flex items-center gap-2 pb-3 mb-5 text-sm font-display font-bold uppercase tracking-[0.15em] text-rhine-charcoal border-b border-rhine-border/40">
            <div className="w-1 h-4 bg-rhine-accent rounded-full"></div>
            Sécurité Blockchain
          </h2>
          
          {/* Explication éducative */}
          <div className="p-3 mb-4 rounded-md bg-rhine-bg border border-rhine-border/40">
            <strong className="block mb-1 text-xs text-rhine-accent font-semibold">Pourquoi la Blockchain ? (Privacy by Design)</strong>
            <p className="text-[11px] leading-relaxed text-rhine-steel">
              Les données médicales ne sont jamais stockées en clair. Chaque médicament est haché cryptographiquement. Si un fraudeur modifie une seule lettre, la <strong className="text-rhine-charcoal">Racine de Merkle</strong> change intégralement, prouvant la fraude instantanément.
            </p>
          </div>

          <div className="p-3 mb-5 rounded-md bg-amber-50 border border-amber-200/60">
            <strong className="block mb-1 text-xs text-amber-700 font-semibold">Note sur l'Architecture (Consensus)</strong>
            <p className="text-[11px] leading-relaxed text-amber-700/80">
              Cette démo utilise un <strong>Proof of Work (PoW)</strong> pour simuler visuellement le temps de minage d'un bloc. Dans un véritable réseau de santé privé (Consortium), un <strong>Proof of Authority (PoA)</strong> serait le choix logique.
            </p>
          </div>

          {/* Pipeline Status */}
          {blockchainStatus !== "Awaiting Sync" && (
            <div className="flex justify-between items-center mb-6 text-[10px] sm:text-xs font-semibold">
              {/* Step 1 */}
              <div className={`flex flex-col items-center transition-colors ${blockchainStatus === 'Processing AI/OCR...' ? 'text-rhine-accent' : 'text-rhine-success'}`}>
                <div className={`w-7 h-7 rounded-full border-2 flex items-center justify-center mb-1 font-bold ${
                  blockchainStatus === 'Processing AI/OCR...' 
                    ? 'border-rhine-accent bg-rhine-accent/10 animate-pulse-slow' 
                    : 'border-rhine-success bg-rhine-success/10'
                }`}>1</div>
                <span>Extraction IA</span>
              </div>
              <div className={`flex-1 h-px mx-2 transition-colors ${blockchainStatus === 'Processing AI/OCR...' ? 'bg-rhine-border' : 'bg-rhine-success/40'}`}></div>
              
              {/* Step 2 */}
              <div className={`flex flex-col items-center transition-colors ${
                blockchainStatus === 'Processing AI/OCR...' ? 'text-rhine-muted' : (blockchainStatus === 'Minting UTXOs...' ? 'text-rhine-accent' : 'text-rhine-success')
              }`}>
                <div className={`w-7 h-7 rounded-full border-2 flex items-center justify-center mb-1 font-bold ${
                  blockchainStatus === 'Processing AI/OCR...' ? 'border-rhine-border' : (blockchainStatus === 'Minting UTXOs...' ? 'border-rhine-accent bg-rhine-accent/10 animate-pulse-slow' : 'border-rhine-success bg-rhine-success/10')
                }`}>2</div>
                <span>Création UTXOs</span>
              </div>
              <div className={`flex-1 h-px mx-2 transition-colors ${blockchainStatus === 'Synced & Verified' ? 'bg-rhine-success/40' : 'bg-rhine-border'}`}></div>
              
              {/* Step 3 */}
              <div className={`flex flex-col items-center transition-colors ${blockchainStatus === 'Synced & Verified' ? 'text-rhine-success' : 'text-rhine-muted'}`}>
                <div className={`w-7 h-7 rounded-full border-2 flex items-center justify-center mb-1 font-bold ${
                  blockchainStatus === 'Synced & Verified' ? 'border-rhine-success bg-rhine-success/10' : 'border-rhine-border'
                }`}>3</div>
                <span>Validation Merkle</span>
              </div>
            </div>
          )}

          {/* Processing State */}
          {blockchainStatus === "Processing AI/OCR..." && (
            <div className="flex flex-col items-center justify-center p-6 rounded-lg border border-rhine-accent/20 bg-rhine-accent/5">
              <div className="w-8 h-8 mb-3 border-t-2 border-b-2 rounded-full border-rhine-accent animate-spin"></div>
              <p className="font-semibold text-center text-sm text-rhine-accent">Extraction en cours...</p>
              <p className="mt-1 text-[10px] text-center text-rhine-accent/60">Le LLM analyse le document...</p>
            </div>
          )}
          
          {/* Awaiting State */}
          {blockchainStatus === "Awaiting Sync" && (
            <div className="flex flex-col items-center justify-center p-8 rounded-lg border border-dashed border-rhine-border bg-rhine-bg/50">
              <div className="w-10 h-10 rounded-full bg-rhine-panel flex items-center justify-center mb-3">
                <FileText size={18} className="text-rhine-muted" />
              </div>
              <p className="text-sm text-center text-rhine-muted">En attente d'une ordonnance...</p>
            </div>
          )}

          {/* Action Requise: Short ID */}
          {generatedPrescriptionId && blockchainStatus === "Synced & Verified" && (
            <div className="p-5 mb-5 rounded-lg bg-rhine-accent/5 border-2 border-rhine-accent text-center">
              <h3 className="text-rhine-accent font-bold text-sm mb-2 flex items-center justify-center gap-2 uppercase tracking-wider">
                <ShieldCheck className="w-4 h-4" /> 
                Action Requise : Annotation Papier
              </h3>
              <p className="text-rhine-steel text-xs mb-4">
                Veuillez écrire lisiblement le code d'identification suivant sur l'ordonnance papier avant de la remettre au patient :
              </p>
              <div className="text-3xl font-display font-black text-rhine-charcoal tracking-widest bg-white py-3 px-6 rounded-lg inline-block border-2 border-rhine-accent shadow-rhine-accent">
                {generatedPrescriptionId}
              </div>
              <p className="text-rhine-muted text-[10px] mt-3">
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
