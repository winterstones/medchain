export function AIResultViewer({ metadata, medications }) {
  return (
    <div className="rhine-panel-accent p-5">
      <h2 className="flex items-center gap-2 pb-3 mb-4 text-sm font-display font-bold uppercase tracking-[0.15em] text-rhine-charcoal border-b border-rhine-border/40">
        <div className="w-1 h-4 bg-rhine-accent rounded-full"></div>
        Résultats de l'IA
      </h2>
      
      {metadata && (
        <div className="mb-4 p-3 rounded-md bg-rhine-bg border border-rhine-border/40">
          <div className="space-y-2">
            <div className="flex justify-between items-center">
              <span className="rhine-label">Médecin</span>
              <span className="text-xs font-semibold text-rhine-charcoal">{metadata.doctor}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="rhine-label">Patient</span>
              <span className="text-xs font-semibold text-rhine-charcoal">{metadata.patient}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="rhine-label">Date</span>
              <span className="text-xs font-semibold text-rhine-charcoal">{metadata.date}</span>
            </div>
          </div>
          <p className="mt-3 text-[10px] text-center text-rhine-muted italic border-t border-rhine-border/30 pt-2">
            *Ces métadonnées combinées aux médicaments forment le Hash cryptographique unique.
          </p>
        </div>
      )}

      {medications.length === 0 ? (
        <span className="text-sm italic text-rhine-muted">Aucun médicament détecté.</span>
      ) : (
        <div className="flex flex-col gap-2 overflow-y-auto max-h-48">
          {medications.map((med, index) => (
            <div key={index} className="flex items-center justify-between p-3 text-sm rounded-md bg-rhine-bg border border-rhine-border/40 hover:border-rhine-accent/30 transition-colors">
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 rounded-full bg-rhine-accent"></div>
                <span className="font-semibold text-rhine-charcoal">{med.molecule}</span>
              </div>
              <span className="rhine-tag bg-rhine-accent/10 text-rhine-accent">Qté: {med.quantity}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
