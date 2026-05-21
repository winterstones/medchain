import { ShieldCheck, Activity, Hexagon } from 'lucide-react';
import { useState, useRef, useEffect } from 'react';

function App() {
  const [isDragging, setIsDragging] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState(null);
  const [correlationId, setCorrelationId] = useState(null);
  const fileInputRef = useRef(null);

  // UI States for Blockchain Status
  const [blockchainStatus, setBlockchainStatus] = useState("Awaiting Sync");
  const [merkleRoot, setMerkleRoot] = useState("0x000...000");
  const [utxosCount, setUtxosCount] = useState(0);
  const [medications, setMedications] = useState([]);
  const [rawText, setRawText] = useState("");

  const handleDragEnter = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true); // Maintenir l'état actif
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault(); // Empêche le navigateur d'ouvrir le fichier
    e.stopPropagation();
    setIsDragging(false);

    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      const droppedFile = e.dataTransfer.files[0];
      console.log("Fichier récupéré :", droppedFile);
      setSelectedFile(droppedFile);
      setUploadStatus(null); // Réinitialiser le statut
      setMedications([]);
      setRawText("");
    }
  };

  const handleFileInput = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      const file = e.target.files[0];
      console.log("Fichier récupéré (clic) :", file);
      setSelectedFile(file);
      setUploadStatus(null);
      setMedications([]);
      setRawText("");
    }
  };

  const triggerFileInput = () => {
    fileInputRef.current.click();
  };

  const handleUpload = async () => {
    if (!selectedFile) return;

    setIsUploading(true);
    setUploadStatus(null);
    setMedications([]);
    setRawText("");

    const formData = new FormData();
    formData.append("file", selectedFile);

    try {
      const response = await fetch("http://localhost:8000/api/v1/prescriptions/upload", {
        method: "POST",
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

  // WebSocket Listener
  useEffect(() => {
    if (!correlationId) return;

    const ws = new WebSocket(`ws://localhost:8000/ws/status/${correlationId}`);

    ws.onopen = () => {
      console.log("WebSocket connecté pour le suivi du scan !");
      setBlockchainStatus("Processing AI/OCR...");
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      console.log("RabbitMQ Event -> WS:", data);

      if (data.event === "prescription.scanned.success") {
        setBlockchainStatus("Minting UTXOs...");
        setUploadStatus({ type: "success", message: "Analyse IA terminée. Génération de la Blockchain en cours..." });
        if (data.medications) {
          setMedications(data.medications);
        }
        if (data.raw_text) {
          setRawText(data.raw_text);
        }
      } else if (data.event === "utxo.token.issued") {
        setBlockchainStatus("Synced & Verified");
        setMerkleRoot(data.merkle_root);
        setUtxosCount(data.utxos_count);
        setUploadStatus({ type: "success", message: "Sécurisation terminée avec succès !" });
        ws.close(); // Ferme la socket, le travail est fini !
      }
    };

    return () => ws.close(); // Nettoyage lors du démontage du composant
  }, [correlationId]);

  return (
    <div className="flex flex-col min-h-screen p-6 font-mono">
      {/* HUD Header */}
      <header className="flex items-center justify-between pb-4 mb-8 border-b border-brand-dimmed">
        <div className="flex items-center gap-3">
          <Hexagon className="text-brand-neon animate-pulse" size={32} />
          <div>
            <h1 className="text-2xl font-bold tracking-widest uppercase text-slate-100">MedChain</h1>
            <p className="text-xs tracking-widest uppercase text-brand-neon opacity-80">Secured Control Room // UTXO Engine</p>
          </div>
        </div>
        
        <div className="flex items-center gap-2 px-3 py-1 text-xs border rounded border-brand-dimmed bg-brand-slate/50 shadow-neon">
          <Activity className="text-green-400" size={16} />
          <span className="text-green-400">SYSTEM ONLINE!!</span>
        </div>
      </header>

      {/* Main Grid */}
      <main className="grid flex-1 grid-cols-1 gap-6 md:grid-cols-3">
        {/* Module d'Emission (Placeholder) */}
        <div className="relative col-span-2 p-6 overflow-hidden border rounded-lg border-brand-dimmed bg-brand-dark/80 backdrop-blur-sm shadow-neon">
          <div className="absolute top-0 left-0 w-full h-1 opacity-50 bg-gradient-to-r from-transparent via-brand-neon to-transparent"></div>
          <h2 className="flex items-center gap-2 pb-2 mb-4 text-lg border-b text-brand-neon border-brand-dimmed/50">
            <ShieldCheck size={20} />
            SCANNER D'ORDONNANCE EN ATTENTE
          </h2>
          <div 
            onDragEnter={handleDragEnter}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            onClick={triggerFileInput}
            className={`flex flex-col items-center justify-center h-64 border-2 border-dashed rounded transition-colors duration-200 cursor-pointer ${
              isDragging ? 'border-brand-neon bg-brand-neon/10 text-brand-neon' : 'border-brand-dimmed/30 bg-brand-slate/30 text-slate-500'
            }`}
          >
            <input 
              type="file" 
              ref={fileInputRef} 
              onChange={handleFileInput} 
              className="hidden" 
              accept="image/*,application/pdf" 
            />
            {selectedFile ? (
              <span className="font-bold text-brand-neon">Fichier prêt : {selectedFile.name}</span>
            ) : (
              <span>[ GLISSEZ-DÉPOSEZ L'ORDONNANCE OU CLIQUEZ ICI !!!!]</span>
            )}
          </div>
          
          {/* Actions d'upload */}
          {selectedFile && (
            <div className="flex flex-col items-center gap-4 mt-6">
              <button
                onClick={handleUpload}
                disabled={isUploading}
                className={`px-6 py-2 border rounded font-bold uppercase tracking-widest transition-all ${
                  isUploading
                    ? 'border-brand-dimmed text-brand-dimmed cursor-not-allowed'
                    : 'border-brand-neon text-brand-neon hover:bg-brand-neon hover:text-brand-dark shadow-neon'
                }`}
              >
                {isUploading ? 'Transmission...' : 'Initier le scan'}
              </button>
              {uploadStatus && (
                <p className={`text-sm ${uploadStatus.type === 'success' ? 'text-green-400' : 'text-red-400'}`}>
                  {uploadStatus.message}
                </p>
              )}
            </div>
          )}
        </div>

        {/* Colonne de droite (Blockchain + IA) */}
        <div className="flex flex-col gap-6">
          {/* Module Status Blockchain */}
          <div className="flex flex-col p-6 border rounded-lg border-brand-dimmed bg-brand-dark/80 backdrop-blur-sm shadow-neon">
            <h2 className="pb-2 mb-4 text-lg border-b text-brand-neon border-brand-dimmed/50">
              STATUT BLOCKCHAIN
            </h2>
            <div className="flex flex-col flex-1 gap-4 text-sm">
              <div className="flex justify-between">
                <span className="text-slate-400">Node Status:</span>
                <span className={blockchainStatus === "Synced & Verified" ? "text-green-400 font-bold" : "text-brand-neon animate-pulse"}>{blockchainStatus}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Last Merkle Root:</span>
                <span className="font-mono text-slate-500 truncate max-w-[150px]" title={merkleRoot}>{merkleRoot}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Active UTXOs:</span>
                <span className="font-bold text-brand-neon">{utxosCount}</span>
              </div>
            </div>
          </div>

          {/* Module d'Analyse IA */}
          <div className="flex flex-col p-6 border rounded-lg border-brand-dimmed bg-brand-dark/80 backdrop-blur-sm shadow-neon">
            <h2 className="pb-2 mb-4 text-lg border-b text-brand-neon border-brand-dimmed/50">
              RÉSULTATS DE L'IA
            </h2>
            
            {/* Nouveau bloc pour afficher le texte OCR */}
            {rawText && (
              <div className="mb-4">
                <h3 className="mb-2 text-xs font-bold text-slate-400">TEXTE BRUT (OCR) :</h3>
                <div className="p-3 text-xs overflow-y-auto border rounded max-h-32 bg-brand-slate/20 border-brand-dimmed/30 text-slate-300">
                  <pre className="whitespace-pre-wrap font-inherit">{rawText}</pre>
                </div>
              </div>
            )}

            <h3 className="mb-2 text-xs font-bold text-slate-400">MÉDICAMENTS EXTRAITS :</h3>
            <div className="flex flex-col flex-1 gap-3 overflow-y-auto max-h-48">
              {medications.length === 0 ? (
                <span className="text-sm italic text-slate-500">{rawText ? "Aucun médicament détecté." : "En attente des données d'extraction..."}</span>
              ) : (
                medications.map((med, index) => (
                  <div key={index} className="flex items-center justify-between p-2 text-sm border rounded bg-brand-slate/20 border-brand-dimmed/50">
                    <span className="font-bold text-slate-300">{med.molecule}</span>
                    <span className="text-brand-neon">Qté: {med.quantity}</span>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;