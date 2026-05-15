import { ShieldCheck, Activity, Hexagon } from 'lucide-react';

function App() {
  return (
    <div className="min-h-screen flex flex-col font-mono p-6">
      {/* HUD Header */}
      <header className="flex items-center justify-between border-b border-brand-dimmed pb-4 mb-8">
        <div className="flex items-center gap-3">
          <Hexagon className="text-brand-neon animate-pulse" size={32} />
          <div>
            <h1 className="text-2xl font-bold text-slate-100 tracking-widest uppercase">MedChain</h1>
            <p className="text-xs text-brand-neon uppercase tracking-widest opacity-80">Secured Control Room // UTXO Engine</p>
          </div>
        </div>
        
        <div className="flex items-center gap-2 text-xs border border-brand-dimmed px-3 py-1 rounded bg-brand-slate/50 shadow-neon">
          <Activity className="text-green-400" size={16} />
          <span className="text-green-400">SYSTEM ONLINE</span>
        </div>
      </header>

      {/* Main Grid */}
      <main className="flex-1 grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Module d'Emission (Placeholder) */}
        <div className="col-span-2 border border-brand-dimmed bg-brand-dark/80 backdrop-blur-sm rounded-lg p-6 shadow-neon relative overflow-hidden">
          <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-transparent via-brand-neon to-transparent opacity-50"></div>
          <h2 className="text-lg text-brand-neon mb-4 border-b border-brand-dimmed/50 pb-2 flex items-center gap-2">
            <ShieldCheck size={20} />
            SCANNER D'ORDONNANCE EN ATTENTE
          </h2>
          <div className="flex items-center justify-center h-64 border-2 border-dashed border-brand-dimmed/30 rounded bg-brand-slate/30 text-slate-500">
            [ ZONE DE DROP SÉCURISÉE ]
          </div>
        </div>

        {/* Module Status Blockchain (Placeholder) */}
        <div className="border border-brand-dimmed bg-brand-dark/80 backdrop-blur-sm rounded-lg p-6 shadow-neon flex flex-col">
          <h2 className="text-lg text-brand-neon mb-4 border-b border-brand-dimmed/50 pb-2">
            STATUT BLOCKCHAIN
          </h2>
          <div className="flex-1 flex flex-col gap-4 text-sm">
            <div className="flex justify-between"><span className="text-slate-400">Node Status:</span><span className="text-green-400">Awaiting Sync</span></div>
            <div className="flex justify-between"><span className="text-slate-400">Last Merkle Root:</span><span className="text-slate-500 font-mono">0x000...000</span></div>
            <div className="flex justify-between"><span className="text-slate-400">Active UTXOs:</span><span className="text-brand-neon font-bold">0</span></div>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;