import { ShieldCheck, Activity, Hexagon, Search, Lock, AlertTriangle, CheckCircle2 } from 'lucide-react';
import { useState, useRef, useEffect } from 'react';

// Fonction helper pour générer un faux hash déterministe pour l'affichage visuel
const getVisualHash = (str) => {
  let hash = 0;
  for (let i = 0; i < str.length; i++) hash = Math.imul(31, hash) + str.charCodeAt(i) | 0;
  return "0x" + Math.abs(hash).toString(16).padEnd(8, '0') + "...";
};

function App() {
  const [activeTab, setActiveTab] = useState('doctor'); // 'doctor' ou 'pharmacist'

  // --- ÉTAT DU MODE DOCTEUR ---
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
  const [rawText, setRawText] = useState("");
  const [generatedPrescriptionId, setGeneratedPrescriptionId] = useState(null);
  const [metadata, setMetadata] = useState(null);

  // --- ÉTAT DU MODE PHARMACIEN ---
  const [searchPrescriptionId, setSearchPrescriptionId] = useState("");
  const [isSearching, setIsSearching] = useState(false);
  const [pharmacistUtxos, setPharmacistUtxos] = useState([]);
  const [spendStatus, setSpendStatus] = useState(null); // { type: 'success' | 'error', message: '' }
  const [isSpending, setIsSpending] = useState(false);
  const [authToken, setAuthToken] = useState(null);

  // --- FETCH MOCK TOKEN ON MOUNT ---
  useEffect(() => {
    fetch("http://localhost:8000/api/v1/auth/mock-token")
      .then(res => res.json())
      .then(data => setAuthToken(data.access_token))
      .catch(err => console.error("Erreur Auth:", err));
  }, []);

  // --- HANDLERS DOCTEUR ---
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
  const resetDoctorState = () => {
    setUploadStatus(null); setMedications([]); setRawText(""); setGeneratedPrescriptionId(null); setMetadata(null);
  }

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

  useEffect(() => {
    if (!correlationId) return;
    const ws = new WebSocket(`ws://localhost:8000/ws/status/${correlationId}`);
    ws.onopen = () => { setBlockchainStatus("Processing AI/OCR..."); };
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.event === "prescription.scanned.success") {
        setBlockchainStatus("Minting UTXOs...");
        setUploadStatus({ type: "success", message: "Analyse IA terminée. Génération de la Blockchain..." });
        if (data.medications) setMedications(data.medications);
        if (data.metadata) setMetadata(data.metadata);
        if (data.raw_text) setRawText(data.raw_text);
      } else if (data.event === "utxo.token.issued") {
        setBlockchainStatus("Synced & Verified");
        setMerkleRoot(data.merkle_root);
        setUtxosCount(data.utxos_count);
        setGeneratedPrescriptionId(data.prescription_id);
        setUploadStatus({ type: "success", message: "Sécurisation terminée avec succès !" });
        ws.close();
        
        // Auto-recherche pour le pharmacien après le scan
        if (activeTab === 'pharmacist') {
          setSearchPrescriptionId(data.prescription_id);
          handleSearchUtxos(data.prescription_id);
        }
      }
    };
    return () => ws.close();
  }, [correlationId]);

  // --- HANDLERS PHARMACIEN ---
  const handleSearchUtxos = async (overrideId = null) => {
    const idToSearch = typeof overrideId === 'string' ? overrideId : searchPrescriptionId.trim();
    if (!idToSearch) return;
    setIsSearching(true);
    setSpendStatus(null);
    try {
      const response = await fetch(`http://localhost:8000/api/v1/utxos/${idToSearch}`);
      if (response.ok) {
        const data = await response.json();
        setPharmacistUtxos(data.utxos || []);
        if (data.utxos && data.utxos.length === 0) {
           setSpendStatus({ type: "error", message: "Aucune ordonnance trouvée pour cet ID." });
        }
      } else {
        setSpendStatus({ type: "error", message: "Erreur lors de la recherche sur la blockchain." });
      }
    } catch (err) {
      setSpendStatus({ type: "error", message: "Impossible de joindre le nœud blockchain." });
    } finally {
      setIsSearching(false);
    }
  };

  const handleSpendUtxos = async (specificUtxoIds = null) => {
    const unspentUtxos = specificUtxoIds 
      ? specificUtxoIds 
      : pharmacistUtxos.filter(u => !u.is_spent).map(u => u.utxo_id);
      
    if (unspentUtxos.length === 0) return;

    setIsSpending(true);
    setSpendStatus(null);

    try {
      const response = await fetch(`http://localhost:8000/api/v1/utxos/spend`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ utxo_ids: unspentUtxos })
      });

      if (response.ok) {
        const data = await response.json();
        setSpendStatus({ type: "success", message: data.message || "Délivrance validée par la Blockchain." });
        // Rafraîchir l'affichage
        await handleSearchUtxos();
      } else {
        const errData = await response.json();
        setSpendStatus({ type: "error", message: errData.detail || "Erreur de validation." });
      }
    } catch (err) {
      setSpendStatus({ type: "error", message: "Impossible de communiquer avec le nœud." });
    } finally {
      setIsSpending(false);
    }
  };

  return (
    <div className="flex flex-col min-h-screen p-6 font-mono text-slate-200">
      {/* HUD Header */}
      <header className="flex flex-col gap-4 pb-4 mb-8 border-b md:flex-row md:items-center md:justify-between border-brand-dimmed">
        <div className="flex items-center gap-3">
          <Hexagon className="text-brand-neon animate-pulse" size={32} />
          <div>
            <h1 className="text-2xl font-bold tracking-widest uppercase text-slate-100">MedChain</h1>
            <p className="text-xs tracking-widest uppercase text-brand-neon opacity-80">Réseau Médical Décentralisé</p>
          </div>
        </div>
        
        <div className="flex gap-4">
          <button 
            onClick={() => setActiveTab('doctor')}
            className={`px-4 py-2 border rounded font-bold uppercase tracking-widest transition-all ${
              activeTab === 'doctor' ? 'bg-brand-neon text-brand-dark border-brand-neon shadow-neon' : 'border-brand-dimmed text-slate-400 hover:text-brand-neon'
            }`}
          >
            Portail Docteur
          </button>
          <button 
            onClick={() => setActiveTab('pharmacist')}
            className={`px-4 py-2 border rounded font-bold uppercase tracking-widest transition-all ${
              activeTab === 'pharmacist' ? 'bg-blue-500 text-white border-blue-500 shadow-[0_0_15px_rgba(59,130,246,0.5)]' : 'border-brand-dimmed text-slate-400 hover:text-blue-400'
            }`}
          >
            Portail Pharmacie
          </button>
        </div>
      </header>

      {/* ----------------- MODE DOCTEUR ----------------- */}
      {activeTab === 'doctor' && (
        <main className="grid flex-1 grid-cols-1 gap-6 md:grid-cols-3">
          {/* Colonne Gauche: Scan */}
          <div className="relative col-span-2 p-6 overflow-hidden border rounded-lg border-brand-dimmed bg-brand-dark/80 backdrop-blur-sm shadow-neon">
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
                <span className="font-bold text-brand-neon">Fichier prêt : {selectedFile.name}</span>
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
                  <p className={`text-sm ${uploadStatus.type === 'success' ? 'text-green-400' : 'text-red-400'}`}>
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
          <div className="flex flex-col gap-6">
            <div className="flex flex-col p-6 border rounded-lg border-brand-dimmed bg-brand-dark/80 backdrop-blur-sm shadow-neon">
              <h2 className="pb-2 mb-4 text-lg border-b text-brand-neon border-brand-dimmed/50">SÉCURITÉ BLOCKCHAIN</h2>
              
              {/* Explication éducative */}
              <div className="p-3 mb-6 text-xs border rounded bg-brand-slate/30 border-brand-dimmed/50 text-slate-300">
                <strong className="block mb-1 text-brand-neon">Pourquoi la Blockchain ? (Privacy by Design)</strong>
                Les données médicales ne sont jamais stockées en clair. Chaque médicament est haché cryptographiquement. Si un fraudeur modifie une seule lettre, la <strong className="text-slate-100">Racine de Merkle</strong> change intégralement, prouvant la fraude instantanément.
              </div>

              {/* État d'attente (Animation) */}
              {blockchainStatus === "Processing AI/OCR..." && (
                <div className="flex flex-col items-center justify-center p-8 border border-dashed rounded border-brand-neon/50 bg-brand-neon/5">
                  <div className="w-12 h-12 mb-4 border-t-2 border-b-2 rounded-full border-brand-neon animate-spin"></div>
                  <p className="font-bold text-center text-brand-neon animate-pulse">Extraction en cours...</p>
                  <p className="mt-2 text-[10px] text-center text-brand-neon/70">IA au travail & Calcul des empreintes</p>
                </div>
              )}
              
              {/* État d'attente initiale */}
              {blockchainStatus === "Awaiting Sync" && (
                <div className="flex flex-col items-center justify-center p-8 border border-dashed rounded border-slate-700 bg-slate-800/30">
                  <Activity size={32} className="mb-4 text-slate-500 opacity-50" />
                  <p className="text-sm text-center text-slate-500">En attente d'une ordonnance...</p>
                </div>
              )}
              
              {/* Arbre de Merkle */}
              {(blockchainStatus === "Minting UTXOs..." || blockchainStatus === "Synced & Verified") && (
                <div className="flex flex-col items-center w-full">
                  {/* Niveau 1: Médicaments & Hashs */}
                  <div className="flex justify-center w-full gap-2 mb-2">
                    {medications.slice(0, 2).map((m, i) => (
                      <div key={i} className="flex flex-col items-center w-1/2">
                        <div className="w-full px-2 py-1 text-xs font-bold text-center border rounded bg-slate-800 border-slate-600 text-slate-200 truncate" title={m.molecule}>
                          {m.molecule}
                        </div>
                        <div className="w-px h-3 bg-brand-dimmed"></div>
                        <div className="px-2 py-1 text-[10px] font-mono border rounded bg-brand-slate border-brand-dimmed text-brand-neon hover:bg-brand-neon/20 transition-colors cursor-help" title="Empreinte cryptographique unitaire">
                          {getVisualHash(m.molecule)}
                        </div>
                      </div>
                    ))}
                  </div>
                  
                  {medications.length > 2 && (
                    <div className="text-[10px] text-slate-500 mb-2 italic">... et {medications.length - 2} autres molécules</div>
                  )}

                  {/* Lignes convergentes vers la racine */}
                  {medications.length > 0 && (
                    <div className="relative flex justify-center w-full h-6">
                      <div className="absolute top-0 w-1/2 h-full border-t-2 border-l-2 border-r-2 border-brand-dimmed rounded-t-xl opacity-50"></div>
                      <div className="absolute top-0 w-px h-full bg-brand-dimmed"></div>
                    </div>
                  )}

                  {/* Racine de Merkle */}
                  <div className={`z-10 flex flex-col items-center w-full p-3 border-2 rounded-lg bg-brand-dark transition-all ${blockchainStatus === "Synced & Verified" ? "border-brand-neon shadow-[0_0_15px_rgba(0,255,170,0.2)]" : "border-slate-600"}`}>
                    <span className="mb-1 text-[10px] font-bold uppercase text-brand-neon">Merkle Root {blockchainStatus === "Minting UTXOs..." && "(Calcul...)"}</span>
                    <span className="font-mono text-xs text-center truncate w-full text-slate-300 select-all" title={merkleRoot}>
                      {blockchainStatus === "Synced & Verified" ? merkleRoot : "0x................................"}
                    </span>
                  </div>

                  {/* Recap stats */}
                  {blockchainStatus === "Synced & Verified" && (
                    <div className="flex items-center gap-4 mt-4 text-xs text-slate-400">
                      <div className="flex items-center gap-1"><CheckCircle2 size={14} className="text-green-400"/> Validé</div>
                      <div className="flex items-center gap-1"><Lock size={14} className="text-brand-neon"/> {utxosCount} UTXOs</div>
                    </div>
                  )}
                </div>
              )}
            </div>

            <div className="flex flex-col p-6 border rounded-lg border-brand-dimmed bg-brand-dark/80 backdrop-blur-sm shadow-neon">
              <h2 className="pb-2 mb-4 text-lg border-b text-brand-neon border-brand-dimmed/50">RÉSULTATS DE L'IA</h2>
              
              {metadata && (
                <div className="mb-4 text-xs p-3 border rounded bg-brand-slate/30 border-brand-dimmed/50 text-slate-300">
                  <div className="flex justify-between mb-1">
                    <span className="text-slate-500">Médecin:</span>
                    <span className="font-bold text-brand-neon">{metadata.doctor}</span>
                  </div>
                  <div className="flex justify-between mb-1">
                    <span className="text-slate-500">Patient:</span>
                    <span className="font-bold text-brand-neon">{metadata.patient}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Date:</span>
                    <span className="font-bold text-brand-neon">{metadata.date}</span>
                  </div>
                  <p className="mt-2 text-[10px] text-center text-slate-500 italic border-t border-brand-dimmed/30 pt-2">
                    *Ces métadonnées combinées aux médicaments forment le Hash cryptographique unique.
                  </p>
                </div>
              )}

              {medications.length === 0 ? (
                <span className="text-sm italic text-slate-500">Aucun médicament détecté.</span>
              ) : (
                <div className="flex flex-col gap-3 overflow-y-auto max-h-48">
                  {medications.map((med, index) => (
                    <div key={index} className="flex items-center justify-between p-2 text-sm border rounded bg-brand-slate/20 border-brand-dimmed/50">
                      <span className="font-bold text-slate-300">{med.molecule}</span>
                      <span className="text-brand-neon">Qté: {med.quantity}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </main>
      )}

      {/* ----------------- MODE PHARMACIEN ----------------- */}
      {activeTab === 'pharmacist' && (
        <main className="flex flex-col max-w-4xl gap-6 mx-auto w-full">
          {/* Barre de recherche et Scan */}
          <div className="p-6 border rounded-lg bg-slate-900/80 border-blue-500/30 shadow-[0_0_20px_rgba(59,130,246,0.15)] backdrop-blur-sm">
             <h2 className="flex items-center gap-2 pb-2 mb-4 text-lg text-blue-400 border-b border-blue-500/30">
              <Search size={20} />
              IDENTIFICATION DE L'ORDONNANCE (DÉLIVRANCE)
            </h2>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {/* Scan Zone */}
              <div 
                onDragEnter={handleDragEnter} onDragOver={handleDragOver} onDragLeave={handleDragLeave} onDrop={handleDrop} onClick={() => fileInputRef.current.click()}
                className={`flex flex-col items-center justify-center p-6 border-2 border-dashed rounded transition-colors cursor-pointer ${
                  isDragging ? 'border-blue-400 bg-blue-400/10 text-blue-400' : 'border-blue-500/30 bg-slate-800/50 text-slate-400 hover:border-blue-400/50'
                }`}
              >
                <input type="file" ref={fileInputRef} onChange={handleFileInput} className="hidden" accept="image/*,application/pdf" />
                {selectedFile ? (
                  <span className="font-bold text-blue-400 text-center text-sm">{selectedFile.name}</span>
                ) : (
                  <span className="text-sm text-center">Glissez l'ordonnance papier ou cliquez pour photographier</span>
                )}
                {selectedFile && !isUploading && (
                  <button onClick={(e) => { e.stopPropagation(); handleUpload(); }} className="mt-4 px-4 py-2 bg-blue-600 text-white font-bold rounded hover:bg-blue-500 text-xs transition-colors">
                    Lancer la vérification
                  </button>
                )}
                {isUploading && (
                  <span className="mt-4 text-xs font-bold text-blue-400 animate-pulse">Envoi de l'image...</span>
                )}
                
                {/* Feedback WebSocket & Erreurs */}
                {!isUploading && blockchainStatus !== "Awaiting Sync" && blockchainStatus !== "Synced & Verified" && (
                  <div className="flex flex-col items-center mt-4">
                    <div className="w-6 h-6 mb-2 border-t-2 border-b-2 border-blue-400 rounded-full animate-spin"></div>
                    <span className="text-xs font-bold text-blue-400 animate-pulse">
                      {blockchainStatus === "Processing AI/OCR..." ? "IA: Extraction et Hachage..." : "Vérification Blockchain..."}
                    </span>
                  </div>
                )}
                
                {uploadStatus && uploadStatus.type === 'error' && (
                  <p className="mt-4 text-xs text-red-400">
                    {uploadStatus.message}
                  </p>
                )}
              </div>

              {/* Manual Input Zone */}
              <div className="flex flex-col justify-center border-t md:border-t-0 md:border-l border-blue-500/30 pt-6 md:pt-0 md:pl-6">
                <span className="text-xs text-slate-500 mb-2 font-bold uppercase">Ou saisie manuelle de l'ID cryptographique</span>
                <div className="flex flex-col gap-3">
                  <input 
                    type="text" 
                    value={searchPrescriptionId}
                    onChange={(e) => setSearchPrescriptionId(e.target.value)}
                    placeholder="ex: a1b2c3d4..." 
                    className="w-full px-4 py-2 text-sm border rounded outline-none bg-slate-950 border-blue-500/30 focus:border-blue-400 text-slate-200"
                  />
                  <button 
                    onClick={() => handleSearchUtxos()}
                    disabled={isSearching}
                    className="w-full px-4 py-2 text-sm font-bold text-white transition-colors bg-blue-600 rounded hover:bg-blue-500 disabled:opacity-50"
                  >
                    {isSearching ? '...' : 'RECHERCHER'}
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Alertes & Erreurs */}
          {spendStatus && (
            <div className={`p-4 border rounded-lg flex items-center gap-3 ${
              spendStatus.type === 'error' ? 'bg-red-950/50 border-red-500/50 text-red-400 shadow-[0_0_15px_rgba(239,68,68,0.3)]' : 'bg-green-950/50 border-green-500/50 text-green-400 shadow-[0_0_15px_rgba(34,197,94,0.3)]'
            }`}>
              {spendStatus.type === 'error' ? <AlertTriangle /> : <CheckCircle2 />}
              <span className="font-bold">{spendStatus.message}</span>
            </div>
          )}

          {/* Affichage des UTXOs */}
          {pharmacistUtxos.length > 0 && (
            <div className="p-6 border rounded-lg bg-slate-900/80 border-blue-500/30">
              <div className="flex items-center justify-between pb-4 mb-4 border-b border-blue-500/30">
                <h3 className="text-lg text-slate-300">Boîtes Sécurisées (UTXOs) trouvées : <span className="font-bold text-blue-400">{pharmacistUtxos.length}</span></h3>
                
                {pharmacistUtxos.some(u => !u.is_spent) && (
                  <button 
                    onClick={() => handleSpendUtxos()}
                    disabled={isSpending}
                    className="flex items-center gap-2 px-6 py-2 font-bold text-white transition-all bg-green-600 rounded shadow-lg hover:bg-green-500 hover:shadow-green-500/50 disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    <Lock size={18} />
                    {isSpending ? 'VALIDATION...' : 'TOUT DÉLIVRER'}
                  </button>
                )}
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                {pharmacistUtxos.map((utxo, idx) => (
                  <div key={utxo.utxo_id} className={`p-4 border rounded-lg relative overflow-hidden transition-all ${
                    utxo.is_spent 
                      ? 'border-red-500/30 bg-red-950/20 opacity-75' 
                      : 'border-green-500/40 bg-green-950/20 hover:border-green-400/60'
                  }`}>
                    {/* Badge de statut */}
                    <div className={`absolute top-0 right-0 px-3 py-1 text-xs font-bold rounded-bl-lg ${
                      utxo.is_spent ? 'bg-red-500/20 text-red-400' : 'bg-green-500/20 text-green-400'
                    }`}>
                      {utxo.is_spent ? 'DÉJÀ DÉLIVRÉE' : 'DISPONIBLE'}
                    </div>

                    <div className="mb-2">
                      <span className="text-xs text-slate-500">MÉDICAMENT (HASH)</span>
                      <p className="font-mono text-sm truncate text-slate-300" title={utxo.molecule_hash}>
                        {utxo.molecule_hash}
                      </p>
                    </div>
                    
                    <div className="grid grid-cols-2 gap-2 mt-4 text-xs text-slate-400">
                      <div>
                        <span>UTXO ID:</span>
                        <p className="font-mono truncate">{utxo.utxo_id.substring(0, 16)}...</p>
                      </div>
                      <div>
                        <span>Généré le:</span>
                        <p>{new Date(utxo.created_at).toLocaleDateString()}</p>
                      </div>
                    </div>
                    
                    {!utxo.is_spent && (
                      <button 
                        onClick={() => handleSpendUtxos([utxo.utxo_id])}
                        disabled={isSpending}
                        className="w-full py-2 mt-4 text-xs font-bold transition-colors border rounded text-slate-200 bg-slate-800 border-slate-600 hover:bg-slate-700 disabled:opacity-50"
                      >
                        Délivrer uniquement cette boîte
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </main>
      )}
    </div>
  );
}

export default App;