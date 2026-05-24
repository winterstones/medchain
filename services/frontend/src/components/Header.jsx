import { Hexagon } from 'lucide-react';

export function Header({ activeTab, setActiveTab }) {


  return (
    <header className="flex flex-col gap-4 pb-4 mb-8 border-b md:flex-row md:items-center md:justify-between border-brand-dimmed">
      <div className="flex items-center gap-3">
        <Hexagon className="text-brand-neon animate-pulse" size={32} />
        <div>
          <h1 className="text-2xl font-bold tracking-widest uppercase text-slate-100">MedChain</h1>
          <div className="flex items-center flex-wrap">
            <span className="text-xs tracking-widest uppercase text-brand-neon opacity-80">Réseau Médical Décentralisé</span>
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
