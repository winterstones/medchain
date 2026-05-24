import { CheckCircle2, Lock } from 'lucide-react';

const getVisualHash = (str) => {
  let hash = 0;
  for (let i = 0; i < str.length; i++) hash = Math.imul(31, hash) + str.charCodeAt(i) | 0;
  return "0x" + Math.abs(hash).toString(16).padEnd(8, '0') + "...";
};

export function MerkleTreeViewer({ blockchainStatus, medications, merkleRoot, utxosCount }) {
  if (blockchainStatus !== "Minting UTXOs..." && blockchainStatus !== "Synced & Verified") {
    return null;
  }

  return (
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
  );
}
