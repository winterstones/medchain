import { CheckCircle2, Lock, Shield } from 'lucide-react';

const getVisualHash = (str) => {
  let hash = 0;
  for (let i = 0; i < str.length; i++) hash = Math.imul(31, hash) + str.charCodeAt(i) | 0;
  return "0x" + Math.abs(hash).toString(16).padEnd(8, '0') + "...";
};

export function MerkleTreeViewer({ blockchainStatus, medications, merkleRoot, utxosCount }) {
  if (blockchainStatus !== "Minting UTXOs..." && blockchainStatus !== "Synced & Verified") {
    return null;
  }

  const isVerified = blockchainStatus === "Synced & Verified";

  return (
    <div className="flex flex-col items-center w-full rhine-appear">
      {/* Niveau 1: Médicaments & Hashs */}
      <div className="flex justify-center w-full gap-3 mb-3">
        {medications.slice(0, 2).map((m, i) => (
          <div key={i} className="flex flex-col items-center w-1/2">
            <div className="w-full px-3 py-1.5 text-xs font-semibold text-center rounded-md bg-rhine-bg border border-rhine-border/40 text-rhine-charcoal truncate" title={m.molecule}>
              {m.molecule}
            </div>
            <div className="w-px h-3 bg-rhine-border"></div>
            <div className="px-3 py-1 text-[10px] font-mono rounded-md bg-rhine-accent/5 border border-rhine-accent/20 text-rhine-accent hover:bg-rhine-accent/10 transition-colors cursor-help" title="Empreinte cryptographique unitaire">
              {getVisualHash(m.molecule)}
            </div>
          </div>
        ))}
      </div>
      
      {medications.length > 2 && (
        <div className="text-[10px] text-rhine-muted mb-2 italic">... et {medications.length - 2} autres molécules</div>
      )}

      {/* Lignes convergentes vers la racine */}
      {medications.length > 0 && (
        <div className="relative flex justify-center w-full h-6">
          <div className="absolute top-0 w-1/2 h-full border-t-2 border-l-2 border-r-2 border-rhine-border/50 rounded-t-xl"></div>
          <div className="absolute top-0 w-px h-full bg-rhine-border/50"></div>
        </div>
      )}

      {/* Racine de Merkle */}
      <div className={`z-10 flex flex-col items-center w-full p-4 rounded-lg transition-all border-2 ${
        isVerified 
          ? "bg-rhine-accent/5 border-rhine-accent shadow-rhine-accent" 
          : "bg-rhine-bg border-rhine-border"
      }`}>
        <div className="flex items-center gap-1.5 mb-1.5">
          <Shield size={12} className={isVerified ? "text-rhine-accent" : "text-rhine-muted"} />
          <span className={`text-[10px] font-bold uppercase tracking-[0.15em] ${isVerified ? "text-rhine-accent" : "text-rhine-muted"}`}>
            Merkle Root {!isVerified && "(Calcul...)"}
          </span>
        </div>
        <span className="font-mono text-xs text-center truncate w-full text-rhine-charcoal select-all" title={merkleRoot}>
          {isVerified ? merkleRoot : "0x................................"}
        </span>
      </div>

      {/* Recap stats */}
      {isVerified && (
        <div className="flex items-center gap-4 mt-4 text-xs">
          <div className="flex items-center gap-1.5 text-rhine-success font-medium">
            <CheckCircle2 size={14} /> Validé
          </div>
          <div className="flex items-center gap-1.5 text-rhine-accent font-medium">
            <Lock size={14} /> {utxosCount} UTXOs
          </div>
        </div>
      )}
    </div>
  );
}
