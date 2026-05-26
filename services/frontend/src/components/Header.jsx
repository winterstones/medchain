import { Activity, Hexagon } from 'lucide-react';

export function Header({ activeTab, setActiveTab }) {
  const tabs = [
    { id: 'doctor', label: 'Émission', sub: 'Portail Médecin' },
    { id: 'pharmacist', label: 'Délivrance', sub: 'Pharmacie' },
    { id: 'explorer', label: 'Explorer', sub: 'Blockchain' },
  ];

  return (
    <header className="sticky top-0 z-50 border-b shadow-sm bg-rhine-surface/90 backdrop-blur-md border-rhine-border/60">
      <div className="max-w-[1400px] mx-auto px-4 md:px-8 lg:px-12">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <div className="flex items-center gap-3">
            <div className="relative">
              <div className="flex items-center justify-center rounded-lg w-9 h-9 bg-rhine-accent shadow-rhine-accent">
                <span className="text-sm font-black text-white font-display"><Hexagon className="text-brand-neon animate-pulse" size={32} /></span>
              </div>
             
            </div>
            <div>
              <h1 className="text-lg font-bold leading-none tracking-wide font-display text-rhine-charcoal">
                MEDCHAIN
              </h1>
              <div className="flex items-center gap-1.5 mt-0.5">
                <Activity size={10} className="text-rhine-accent" />
                <span className="text-[10px] font-medium tracking-[0.15em] uppercase text-rhine-muted">
                  Réseau Médical Décentralisé
                </span>
              </div>
            </div>
          </div>

          {/* Navigation Tabs */}
          <nav className="flex items-center gap-1 p-1 border rounded-lg bg-rhine-bg border-rhine-border/40">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`relative flex flex-col items-center px-4 py-1.5 rounded-md text-xs font-semibold transition-all duration-200 ${
                  activeTab === tab.id
                    ? 'bg-rhine-surface text-rhine-accent shadow-rhine border border-rhine-border/40'
                    : 'text-rhine-steel hover:text-rhine-charcoal hover:bg-rhine-surface/50'
                }`}
              >
                <span className="tracking-wide uppercase">{tab.label}</span>
                <span className={`text-[9px] font-normal tracking-wider mt-0.5 ${
                  activeTab === tab.id ? 'text-rhine-accent/70' : 'text-rhine-muted'
                }`}>
                  {tab.sub}
                </span>
                {activeTab === tab.id && (
                  <div className="absolute -bottom-[5px] left-1/2 -translate-x-1/2 w-6 h-0.5 bg-rhine-accent rounded-full"></div>
                )}
              </button>
            ))}
          </nav>

          {/* Status Indicator */}
          <div className="hidden md:flex items-center gap-2 text-[10px]">
            <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-rhine-bg border border-rhine-border/40">
              <div className="w-1.5 h-1.5 bg-rhine-success rounded-full animate-pulse-slow"></div>
              <span className="font-medium tracking-wider uppercase text-rhine-steel">Réseau Actif</span>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}
