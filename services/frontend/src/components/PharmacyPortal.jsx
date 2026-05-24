import { Search, AlertTriangle, CheckCircle2, Lock } from 'lucide-react';
import { useState, useRef, useEffect } from 'react';

export function PharmacyPortal({ initialPrescriptionId }) {
  const [searchPrescriptionId, setSearchPrescriptionId] = useState("");
  const [isSearching, setIsSearching] = useState(false);
  const [pharmacistUtxos, setPharmacistUtxos] = useState([]);
  const [spendStatus, setSpendStatus] = useState(null);
  const [isSpending, setIsSpending] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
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
  const handleDrop = (e) => { e.preventDefault(); e.stopPropagation(); setIsDragging(false); };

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
    <main className="flex flex-col max-w-4xl gap-6 mx-auto w-full">
      {/* Barre de recherche et Scan */}
      <div className="p-6 border rounded-lg bg-slate-900/80 border-blue-500/30 shadow-[0_0_20px_rgba(59,130,246,0.15)] backdrop-blur-sm">
        <h2 className="flex items-center gap-2 pb-2 mb-4 text-lg text-blue-400 border-b border-blue-500/30">
          <Search size={20} />
          IDENTIFICATION DE L'ORDONNANCE (DÉLIVRANCE)
        </h2>
        
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Scan Zone (Mock) */}
          <div 
            onDragEnter={handleDragEnter} onDragOver={handleDragOver} onDragLeave={handleDragLeave} onDrop={handleDrop} onClick={() => fileInputRef.current.click()}
            className={`flex flex-col items-center justify-center p-6 border-2 border-dashed rounded transition-colors cursor-pointer ${
              isDragging ? 'border-blue-400 bg-blue-400/10 text-blue-400' : 'border-blue-500/30 bg-slate-800/50 text-slate-400 hover:border-blue-400/50'
            }`}
          >
            <input type="file" ref={fileInputRef} className="hidden" accept="image/*,application/pdf" />
            <span className="text-sm text-center">Glissez l'ordonnance papier ou cliquez pour photographier</span>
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
            {pharmacistUtxos.map((utxo) => (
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
  );
}
