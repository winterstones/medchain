import { useState, useEffect } from 'react';
import axios from 'axios';
import { Box, Clock, CheckCircle, Search, Layers, Server } from 'lucide-react';
import { useBlockchainStats } from '../hooks/useBlockchainStats';

export function Explorer() {
  const [blocks, setBlocks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [expandedBlock, setExpandedBlock] = useState(null);
  const [networkInfo, setNetworkInfo] = useState(null);
  const blockchainStats = useBlockchainStats();

  useEffect(() => {
    const fetchBlocks = async () => {
      try {
        const response = await axios.get("http://localhost:8000/api/v1/blocks");
        setBlocks(response.data.blocks);
        setLoading(false);
      } catch (err) {
        console.error(err);
        setError("Impossible de charger les blocs.");
        setLoading(false);
      }
    };

    const fetchNetwork = async () => {
      try {
        const response = await axios.get("http://localhost:8000/api/v1/network");
        setNetworkInfo(response.data);
      } catch (err) {
        console.error("Failed to fetch network info", err);
      }
    };
    
    fetchBlocks();
    fetchNetwork();
    const interval = setInterval(() => {
      fetchBlocks();
      fetchNetwork();
    }, 5000); // Polling every 5 seconds
    return () => clearInterval(interval);
  }, []);

  if (loading && blocks.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center p-12 text-slate-400">
        <div className="w-8 h-8 mb-4 border-2 rounded-full border-brand-neon border-t-transparent animate-spin"></div>
        <p>Synchronisation avec le réseau P2P...</p>
      </div>
    );
  }

  if (error) {
    return <div className="p-4 text-red-400 border border-red-500/30 bg-red-900/20 rounded-xl">{error}</div>;
  }

  return (
    <div className="flex flex-col h-full animate-in fade-in slide-in-from-bottom-4">
      
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
            <Layers className="text-brand-neon" />
            Blockchain Explorer
          </h2>
          <p className="text-xs text-slate-400 mt-1">Registre public immuable et décentralisé</p>
        </div>
        <div className="flex flex-col items-end gap-2">
          {networkInfo && (
            <div className="flex items-center gap-2 bg-brand-slate/40 px-3 py-1 rounded border border-brand-dimmed/30">
              <Server className="w-4 h-4 text-brand-blue" />
              <div className="flex flex-col text-right">
                <span className="text-[10px] text-slate-400 font-mono leading-none">NODE CONNECTÉ</span>
                <span className="text-xs font-bold text-slate-200 leading-none mt-1">{networkInfo.node_id} (PoW)</span>
              </div>
            </div>
          )}
          {blockchainStats && (
            <div className="flex items-center bg-brand-dark/40 px-3 py-1.5 rounded border border-brand-dimmed/30 gap-3 text-[10px] sm:text-xs">
              <span className="text-slate-400">Total UTXOs: <span className="font-bold text-brand-neon">{blockchainStats.total_utxos}</span></span>
              <span className="text-slate-400">| Disponibles: <span className="font-bold text-green-400">{blockchainStats.available_utxos}</span></span>
              <span className="text-slate-400">| Dépensés: <span className="font-bold text-red-400">{blockchainStats.spent_utxos}</span></span>
            </div>
          )}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto pr-2 custom-scrollbar space-y-4">
        {blocks.length === 0 ? (
          <div className="text-center p-8 text-slate-500 border border-dashed border-brand-dimmed rounded-xl">
            Aucun bloc n'a été miné pour l'instant.
          </div>
        ) : (
          blocks.map((block) => (
            <div key={block.hash} className="relative pl-6">
              {/* Ligne de connexion entre les blocs */}
              <div className="absolute left-[11px] top-8 bottom-[-24px] w-0.5 bg-brand-dimmed/50"></div>
              
              <div 
                className={`bg-brand-slate/40 border transition-all rounded-xl overflow-hidden cursor-pointer hover:border-brand-blue/50 ${expandedBlock === block.index ? 'border-brand-blue shadow-[0_0_15px_rgba(59,130,246,0.15)]' : 'border-brand-dimmed'}`}
                onClick={() => setExpandedBlock(expandedBlock === block.index ? null : block.index)}
              >
                {/* En-tête du bloc */}
                <div className="p-4 flex items-center justify-between bg-gradient-to-r from-brand-slate/80 to-transparent">
                  <div className="flex items-center gap-4">
                    <div className="bg-brand-blue/20 text-brand-blue p-2 rounded-lg border border-brand-blue/30">
                      <Box className="w-5 h-5" />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-slate-200">Bloc #{block.index}</span>
                        {block.index === 0 && <span className="text-[10px] bg-brand-neon/20 text-brand-neon px-2 py-0.5 rounded-full border border-brand-neon/30">GENESIS</span>}
                      </div>
                      <div className="flex items-center gap-3 text-[10px] text-slate-400 mt-1">
                        <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> {new Date(block.timestamp * 1000).toLocaleString()}</span>
                        <span className="flex items-center gap-1"><CheckCircle className="w-3 h-3 text-emerald-500" /> {block.transactions.length} Transactions</span>
                      </div>
                    </div>
                  </div>
                  
                  <div className="text-right hidden sm:block">
                    <div className="text-[10px] text-slate-500 mb-1">Hash du Bloc</div>
                    <div className="font-mono text-xs text-brand-neon">{block.hash.substring(0, 16)}...</div>
                  </div>
                </div>
                
                {/* Détails du bloc (expand) */}
                {expandedBlock === block.index && (
                  <div className="p-4 border-t border-brand-dimmed/50 bg-brand-slate/20">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                      <div className="bg-brand-dark/50 p-3 rounded border border-brand-dimmed/30">
                        <div className="text-[10px] text-slate-500 mb-1 uppercase">Hash Précédent</div>
                        <div className="font-mono text-xs text-slate-300 break-all">{block.previous_hash}</div>
                      </div>
                      <div className="bg-brand-dark/50 p-3 rounded border border-brand-dimmed/30">
                        <div className="text-[10px] text-slate-500 mb-1 uppercase">Hash Actuel</div>
                        <div className="font-mono text-xs text-brand-neon break-all">{block.hash}</div>
                      </div>
                      <div className="bg-brand-dark/50 p-3 rounded border border-brand-dimmed/30">
                        <div className="text-[10px] text-slate-500 mb-1 uppercase">Nonce (PoW)</div>
                        <div className="font-mono text-xs text-slate-300">{block.nonce}</div>
                      </div>
                      <div className="bg-brand-dark/50 p-3 rounded border border-brand-dimmed/30">
                        <div className="text-[10px] text-slate-500 mb-1 uppercase">Merkle Root</div>
                        <div className="font-mono text-xs text-slate-300 break-all">
                          {block.transactions.length > 0 && block.transactions[0].payload.merkle_root 
                            ? block.transactions[0].payload.merkle_root 
                            : "N/A"}
                        </div>
                      </div>
                    </div>
                    
                    {/* Liste des transactions */}
                    <div className="mt-4">
                      <h4 className="text-xs font-bold text-slate-300 mb-2 border-b border-brand-dimmed/50 pb-2">Transactions Incluses</h4>
                      {block.transactions.length === 0 ? (
                        <div className="text-xs text-slate-500 italic">Aucune transaction</div>
                      ) : (
                        <div className="space-y-2">
                          {block.transactions.map((tx, idx) => (
                            <div key={idx} className="bg-brand-dark/30 p-3 rounded border border-brand-dimmed/20 flex justify-between items-center">
                              <div className="flex items-center gap-3">
                                <span className={`text-[10px] px-2 py-1 rounded font-bold ${tx.tx_type === 'MINT' ? 'bg-emerald-500/20 text-emerald-400' : 'bg-amber-500/20 text-amber-400'}`}>
                                  {tx.tx_type}
                                </span>
                                <span className="font-mono text-[10px] text-slate-400">{tx.tx_id.substring(0, 16)}...</span>
                              </div>
                              <div className="text-xs text-slate-300">
                                {tx.tx_type === 'MINT' 
                                  ? `${tx.payload.utxos?.length || 0} UTXOs créés` 
                                  : `${tx.payload.utxo_ids?.length || 0} UTXOs brûlés`}
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
