import { Hexagon, Server } from 'lucide-react';
import { useBlockchainStats } from '../hooks/useBlockchainStats';
import { useState, useEffect } from 'react';
import axios from 'axios';

export function Header({ activeTab, setActiveTab }) {
  const blockchainStats = useBlockchainStats();
  const [networkInfo, setNetworkInfo] = useState(null);

  useEffect(() => {
    const fetchNetwork = async () => {
      try {
        const response = await axios.get("http://localhost:8000/api/v1/network");
        setNetworkInfo(response.data);
      } catch (e) {
        console.error("Failed to fetch network info", e);
      }
    };
    fetchNetwork();
    const interval = setInterval(fetchNetwork, 5000);
    return () => clearInterval(interval);
  }, []);

  return (
    <header className="flex flex-col gap-4 pb-4 mb-8 border-b md:flex-row md:items-center md:justify-between border-brand-dimmed">
      <div className="flex items-center gap-3">
        <Hexagon className="text-brand-neon animate-pulse" size={32} />
        <div>
          <h1 className="text-2xl font-bold tracking-widest uppercase text-slate-100">MedChain</h1>
          <div className="flex items-center flex-wrap">
            <span className="text-xs tracking-widest uppercase text-brand-neon opacity-80">Réseau Médical Décentralisé</span>
            {networkInfo && (
              <div className="hidden md:flex items-center ml-4 gap-2 bg-brand-slate/40 px-3 py-1 rounded border border-brand-dimmed/30">
                <Server className="w-3 h-3 text-brand-blue" />
                <span className="text-[10px] text-slate-400 font-mono">NODE: {networkInfo.node_id}</span>
              </div>
            )}
            {blockchainStats && (
              <div className="flex items-center ml-4 pl-4 border-l border-brand-dimmed gap-2 text-[10px] sm:text-xs">
                <span className="text-slate-400">Total UTXOs: <span className="font-bold text-brand-neon">{blockchainStats.total_utxos}</span></span>
                <span className="text-slate-400">| Disponibles: <span className="font-bold text-green-400">{blockchainStats.available_utxos}</span></span>
                <span className="text-slate-400">| Dépensés: <span className="font-bold text-red-400">{blockchainStats.spent_utxos}</span></span>
              </div>
            )}
          </div>
        </div>
      </div>
            <div className="flex items-center gap-3 bg-brand-slate/50 px-4 py-2 rounded-lg border border-brand-dimmed/50 shadow-inner">
            <button 
              onClick={() => setActiveTab('doctor')}
              className={`text-xs px-3 py-1 rounded transition-colors ${activeTab === 'doctor' ? 'bg-brand-blue/20 text-brand-blue border border-brand-blue/30 font-bold' : 'text-slate-400 hover:text-slate-200'}`}
            >
              Portail Médecin
            </button>
            <button 
              onClick={() => setActiveTab('pharmacist')}
              className={`text-xs px-3 py-1 rounded transition-colors ${activeTab === 'pharmacist' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 font-bold' : 'text-slate-400 hover:text-slate-200'}`}
            >
              Pharmacie
            </button>
            <button 
              onClick={() => setActiveTab('explorer')}
              className={`text-xs px-3 py-1 rounded transition-colors ${activeTab === 'explorer' ? 'bg-brand-neon/20 text-brand-neon border border-brand-neon/30 font-bold' : 'text-slate-400 hover:text-slate-200'}`}
            >
              Blockchain Explorer
            </button>
          </div>
    </header>
  );
}
