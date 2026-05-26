import { useState, useEffect } from 'react';
import axios from 'axios';
import { Box, Clock, CheckCircle, Search, Layers, Server, ChevronDown, ChevronUp } from 'lucide-react';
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
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  if (loading && blocks.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center p-16 text-rhine-muted mt-6">
        <div className="w-8 h-8 mb-4 border-2 rounded-full border-rhine-accent border-t-transparent animate-spin"></div>
        <p className="font-medium">Synchronisation avec le réseau P2P...</p>
      </div>
    );
  }

  if (error) {
    return <div className="p-4 text-red-700 border border-red-200 bg-red-50 rounded-lg mt-6 font-medium">{error}</div>;
  }

  return (
    <div className="flex flex-col mt-6 rhine-appear">
      
      {/* Header Section */}
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between mb-6 gap-4">
        <div>
          <h2 className="text-xl font-display font-bold text-rhine-charcoal flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-rhine-accent/10 flex items-center justify-center">
              <Layers size={18} className="text-rhine-accent" />
            </div>
            Blockchain Explorer
          </h2>
          <p className="text-xs text-rhine-muted mt-1 ml-10">Registre public immuable et décentralisé</p>
        </div>

        <div className="flex flex-col items-end gap-2">
          {networkInfo && (
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-md bg-rhine-surface border border-rhine-border/40 shadow-rhine">
              <Server className="w-4 h-4 text-rhine-accent" />
              <div className="flex flex-col text-right">
                <span className="rhine-label leading-none">Node Connecté</span>
                <span className="text-xs font-semibold text-rhine-charcoal leading-none mt-0.5">{networkInfo.node_id} (PoW)</span>
              </div>
            </div>
          )}
          {blockchainStats && (
            <div className="flex items-center px-3 py-1.5 rounded-md bg-rhine-surface border border-rhine-border/40 shadow-rhine gap-3 text-[10px] sm:text-xs">
              <span className="text-rhine-steel">Total UTXOs: <span className="font-bold text-rhine-accent">{blockchainStats.total_utxos}</span></span>
              <span className="text-rhine-border">|</span>
              <span className="text-rhine-steel">Disponibles: <span className="font-bold text-rhine-success">{blockchainStats.available_utxos}</span></span>
              <span className="text-rhine-border">|</span>
              <span className="text-rhine-steel">Dépensés: <span className="font-bold text-rhine-danger">{blockchainStats.spent_utxos}</span></span>
            </div>
          )}
        </div>
      </div>

      {/* Blocks List */}
      <div className="flex-1 overflow-y-auto pr-2 space-y-4">
        {blocks.length === 0 ? (
          <div className="text-center p-12 text-rhine-muted border border-dashed border-rhine-border rounded-xl bg-rhine-surface">
            Aucun bloc n'a été miné pour l'instant.
          </div>
        ) : (
          blocks.map((block) => (
            <div key={block.hash} className="relative pl-6">
              {/* Timeline connector */}
              <div className="absolute left-[11px] top-8 bottom-[-24px] w-0.5 bg-rhine-border/50"></div>
              <div className="absolute left-[7px] top-5 w-[10px] h-[10px] rounded-full bg-rhine-accent border-2 border-rhine-surface z-10"></div>
              
              <div 
                className={`rhine-panel overflow-hidden cursor-pointer transition-all duration-200 ${
                  expandedBlock === block.index 
                    ? 'border-rhine-accent shadow-rhine-accent' 
                    : 'hover:border-rhine-accent/30'
                }`}
                onClick={() => setExpandedBlock(expandedBlock === block.index ? null : block.index)}
              >
                {/* Block Header */}
                <div className="p-4 flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <div className="w-10 h-10 rounded-lg bg-rhine-accent/10 flex items-center justify-center border border-rhine-accent/20">
                      <Box className="w-5 h-5 text-rhine-accent" />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-display font-bold text-rhine-charcoal">Bloc #{block.index}</span>
                        {block.index === 0 && (
                          <span className="rhine-tag bg-rhine-accent/10 text-rhine-accent border border-rhine-accent/20">GENESIS</span>
                        )}
                      </div>
                      <div className="flex items-center gap-3 text-[10px] text-rhine-muted mt-1">
                        <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> {new Date(block.timestamp * 1000).toLocaleString()}</span>
                        <span className="flex items-center gap-1"><CheckCircle className="w-3 h-3 text-rhine-success" /> {block.transactions.length} Transactions</span>
                      </div>
                    </div>
                  </div>
                  
                  <div className="flex items-center gap-3">
                    <div className="text-right hidden sm:block">
                      <div className="rhine-label mb-0.5">Hash du Bloc</div>
                      <div className="font-mono text-xs text-rhine-accent font-medium">{block.hash.substring(0, 16)}...</div>
                    </div>
                    {expandedBlock === block.index 
                      ? <ChevronUp size={16} className="text-rhine-muted" />
                      : <ChevronDown size={16} className="text-rhine-muted" />
                    }
                  </div>
                </div>
                
                {/* Block Details (expand) */}
                {expandedBlock === block.index && (
                  <div className="p-4 border-t border-rhine-border/40 bg-rhine-bg/50 animate-slide-up">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mb-4">
                      <div className="p-3 rounded-md bg-rhine-surface border border-rhine-border/30">
                        <div className="rhine-label mb-1">Hash Précédent</div>
                        <div className="font-mono text-xs text-rhine-steel break-all">{block.previous_hash}</div>
                      </div>
                      <div className="p-3 rounded-md bg-rhine-surface border border-rhine-border/30">
                        <div className="rhine-label mb-1">Hash Actuel</div>
                        <div className="font-mono text-xs text-rhine-accent break-all font-medium">{block.hash}</div>
                      </div>
                      <div className="p-3 rounded-md bg-rhine-surface border border-rhine-border/30">
                        <div className="rhine-label mb-1">Nonce (PoW)</div>
                        <div className="font-mono text-xs text-rhine-charcoal">{block.nonce}</div>
                      </div>
                      <div className="p-3 rounded-md bg-rhine-surface border border-rhine-border/30">
                        <div className="rhine-label mb-1">Merkle Root</div>
                        <div className="font-mono text-xs text-rhine-charcoal break-all">
                          {block.transactions.length > 0 && block.transactions[0].payload.merkle_root 
                            ? block.transactions[0].payload.merkle_root 
                            : "N/A"}
                        </div>
                      </div>
                    </div>
                    
                    {/* Transactions */}
                    <div className="mt-4">
                      <h4 className="text-xs font-display font-bold text-rhine-charcoal uppercase tracking-wider mb-3 pb-2 border-b border-rhine-border/40">
                        Transactions Incluses
                      </h4>
                      {block.transactions.length === 0 ? (
                        <div className="text-xs text-rhine-muted italic">Aucune transaction</div>
                      ) : (
                        <div className="space-y-2">
                          {block.transactions.map((tx, idx) => (
                            <div key={idx} className="p-3 rounded-md bg-rhine-surface border border-rhine-border/30 flex justify-between items-center hover:border-rhine-accent/20 transition-colors">
                              <div className="flex items-center gap-3">
                                <span className={`rhine-tag ${
                                  tx.tx_type === 'MINT' 
                                    ? 'bg-emerald-50 text-emerald-600 border border-emerald-200' 
                                    : 'bg-amber-50 text-amber-600 border border-amber-200'
                                }`}>
                                  {tx.tx_type}
                                </span>
                                <span className="font-mono text-[10px] text-rhine-muted">{tx.tx_id.substring(0, 16)}...</span>
                              </div>
                              <div className="text-xs text-rhine-steel font-medium">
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
