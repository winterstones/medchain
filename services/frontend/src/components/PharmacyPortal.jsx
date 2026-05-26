import { Search, AlertTriangle, CheckCircle2, Lock, Upload, Package } from 'lucide-react';
import { useState, useRef, useEffect } from 'react';
import { useWebSocket } from '../hooks/useWebSocket';

export function PharmacyPortal({ initialPrescriptionId, authToken, activeTab }) {
  const [searchPrescriptionId, setSearchPrescriptionId] = useState("");
  const [isSearching, setIsSearching] = useState(false);
  const [pharmacistUtxos, setPharmacistUtxos] = useState([]);
  const [spendStatus, setSpendStatus] = useState(null);
  const [isSpending, setIsSpending] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [correlationId, setCorrelationId] = useState(null);
  const fileInputRef = useRef(null);

  useEffect(() => {
    if (initialPrescriptionId) {
      setSearchPrescriptionId(initialPrescriptionId);
      handleSearchUtxos(initialPrescriptionId);
    }
  }, [initialPrescriptionId]);

  const handleDragEnter = (e) => { e.preventDefault(); e.stopPropagation(); setIsDragging(true); };
  const handleDragOver = (e) => { e.preventDefault(); e.stopPropagation(); setIsDragging(true); };
  const handleDragLeave = (e) => { e.preventDefault(); e.stopPropagation(); setIsDragging(false); };
  const handleDrop = (e) => { 
    e.preventDefault(); e.stopPropagation(); setIsDragging(false); 
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleUpload(e.dataTransfer.files[0]);
    }
  };
  
  const handleFileInput = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      handleUpload(e.target.files[0]);
    }
  };

  const handleUpload = async (file) => {
    if (!file) return;
    setIsUploading(true);
    setSpendStatus(null);
    setPharmacistUtxos([]);

    const formData = new FormData();
    formData.append("file", file);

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
        setSpendStatus({ type: "success", message: "Scan de l'ordonnance en cours..." });
      } else {
        setSpendStatus({ type: "error", message: "Erreur lors de l'envoi au serveur." });
        setIsUploading(false);
      }
    } catch (error) {
      setSpendStatus({ type: "error", message: "Serveur API injoignable." });
      setIsUploading(false);
    }
  };

  useWebSocket({
    correlationId,
    activeTab,
    setBlockchainStatus: () => {},
    onScanned: (data) => {
      setSpendStatus({ type: "success", message: "Analyse terminée, recherche des boîtes..." });
    },
    onMinted: (data) => {
      setSearchPrescriptionId(data.prescription_id);
      setIsUploading(false);
      handleSearchUtxos(data.prescription_id);
    }
  });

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
        await handleSearchUtxos(searchPrescriptionId);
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
    <main className="flex flex-col max-w-4xl gap-6 mx-auto w-full mt-6 rhine-appear">
      {/* Barre de recherche et Scan */}
      <div className="rhine-panel-accent p-6">
        <h2 className="flex items-center gap-2 pb-3 mb-5 text-sm font-display font-bold uppercase tracking-[0.15em] text-rhine-charcoal border-b border-rhine-border/40">
          <div className="w-8 h-8 rounded-lg bg-rhine-accent/10 flex items-center justify-center">
            <Search size={18} className="text-rhine-accent" />
          </div>
          Identification de l'ordonnance
        </h2>
        
        <div className="flex flex-col gap-4">
          <p className="text-xs text-rhine-steel">
            Veuillez saisir le code d'identification de l'ordonnance (ex: MC-A7F3B2) inscrit par le médecin.
          </p>
          <div className="flex flex-col sm:flex-row gap-3">
            <input 
              type="text" 
              value={searchPrescriptionId}
              onChange={(e) => setSearchPrescriptionId(e.target.value.toUpperCase())}
              placeholder="ex: MC-A7F3B2" 
              className="flex-1 px-4 py-3 text-lg font-display font-bold tracking-widest rounded-md outline-none bg-rhine-bg border-2 border-rhine-border focus:border-rhine-accent text-rhine-charcoal placeholder:text-rhine-muted/50 transition-colors"
            />
            <button 
              onClick={() => handleSearchUtxos()}
              disabled={isSearching}
              className="rhine-btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isSearching ? 'Recherche...' : 'Rechercher'}
            </button>
          </div>

          {/* Separator */}
          <div className="relative flex items-center justify-center my-1">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-rhine-border/60"></div>
            </div>
            <span className="relative px-3 text-[10px] font-bold uppercase tracking-wider bg-rhine-surface text-rhine-muted">OU</span>
          </div>

          <p className="text-xs text-rhine-steel">
            Si le médecin a oublié d'écrire le code, vous pouvez scanner l'ordonnance papier ci-dessous pour identifier ses médicaments via l'IA déterministe.
          </p>

          {/* Drop Zone */}
          <div 
            onDragEnter={handleDragEnter} 
            onDragOver={handleDragOver} 
            onDragLeave={handleDragLeave} 
            onDrop={handleDrop} 
            onClick={() => fileInputRef.current.click()}
            className={`flex flex-col items-center justify-center h-24 border-2 border-dashed rounded-lg transition-all duration-200 cursor-pointer group ${
              isDragging 
                ? 'border-rhine-accent bg-rhine-accent/5' 
                : 'border-rhine-border bg-rhine-bg/50 hover:border-rhine-accent/40 hover:bg-rhine-accent/5'
            }`}
          >
            <input type="file" ref={fileInputRef} onChange={handleFileInput} className="hidden" accept="image/*,application/pdf" />
            <Upload size={20} className="mb-1.5 text-rhine-muted group-hover:text-rhine-accent transition-colors" />
            <span className="text-[11px] font-medium text-rhine-steel text-center px-4">
              {isUploading ? 'Transmission et Analyse IA en cours...' : 'Glissez-déposez ou cliquez pour scanner l\'ordonnance'}
            </span>
          </div>
        </div>
      </div>

      {/* Alertes & Status */}
      {spendStatus && (
        <div className={`p-4 rounded-lg flex items-center gap-3 ${
          spendStatus.type === 'error' 
            ? 'bg-red-50 border border-red-200 text-red-700' 
            : 'bg-emerald-50 border border-emerald-200 text-emerald-700'
        }`}>
          {spendStatus.type === 'error' ? <AlertTriangle size={20} /> : <CheckCircle2 size={20} />}
          <span className="font-semibold text-sm">{spendStatus.message}</span>
        </div>
      )}

      {/* Affichage des UTXOs */}
      {pharmacistUtxos.length > 0 && (
        <div className="rhine-panel-accent p-6">
          <div className="flex items-center justify-between pb-4 mb-4 border-b border-rhine-border/40">
            <div className="flex items-center gap-2">
              <Package size={18} className="text-rhine-accent" />
              <h3 className="text-sm font-display font-bold text-rhine-charcoal uppercase tracking-wider">
                Boîtes Sécurisées (UTXOs) : <span className="text-rhine-accent">{pharmacistUtxos.length}</span>
              </h3>
            </div>
            
            {pharmacistUtxos.some(u => !u.is_spent) && (
              <button 
                onClick={() => handleSpendUtxos()}
                disabled={isSpending}
                className="flex items-center gap-2 rhine-btn-primary text-xs disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <Lock size={14} />
                {isSpending ? 'Validation...' : 'Tout Délivrer'}
              </button>
            )}
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {pharmacistUtxos.map((utxo) => (
              <div key={utxo.utxo_id} className={`p-4 rounded-lg relative overflow-hidden transition-all border ${
                utxo.is_spent 
                  ? 'border-red-200 bg-red-50/50 opacity-75' 
                  : 'border-emerald-200 bg-emerald-50/30 hover:border-rhine-accent/40 hover:shadow-rhine'
              }`}>
                {/* Badge de statut */}
                <div className={`absolute top-0 right-0 px-3 py-1 text-[10px] font-bold rounded-bl-lg tracking-wider ${
                  utxo.is_spent ? 'bg-red-100 text-red-600' : 'bg-emerald-100 text-emerald-600'
                }`}>
                  {utxo.is_spent ? 'DÉJÀ DÉLIVRÉE' : 'DISPONIBLE'}
                </div>

                <div className="mb-2 mt-2">
                  <span className="rhine-label">Médicament (Hash)</span>
                  <p className="font-mono text-xs truncate text-rhine-charcoal mt-0.5" title={utxo.molecule_hash}>
                    {utxo.molecule_hash}
                  </p>
                </div>
                
                <div className="grid grid-cols-2 gap-2 mt-3 text-[11px]">
                  <div>
                    <span className="rhine-label">UTXO ID</span>
                    <p className="font-mono text-rhine-steel mt-0.5 truncate">{utxo.utxo_id.substring(0, 16)}...</p>
                  </div>
                  <div>
                    <span className="rhine-label">Généré le</span>
                    <p className="text-rhine-steel mt-0.5">{new Date(utxo.created_at).toLocaleDateString()}</p>
                  </div>
                </div>
                
                {!utxo.is_spent && (
                  <button 
                    onClick={() => handleSpendUtxos([utxo.utxo_id])}
                    disabled={isSpending}
                    className="w-full py-2 mt-4 text-[10px] font-bold uppercase tracking-wider transition-all rounded-md border border-rhine-border text-rhine-steel bg-rhine-surface hover:border-rhine-accent hover:text-rhine-accent disabled:opacity-50"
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
  );
}
