export function AIResultViewer({ metadata, medications }) {
  return (
    <div className="flex flex-col p-6 border rounded-lg border-brand-dimmed bg-brand-dark/80 backdrop-blur-sm shadow-neon">
      <h2 className="pb-2 mb-4 text-lg border-b text-brand-neon border-brand-dimmed/50">RÉSULTATS DE L'IA</h2>
      
      {metadata && (
        <div className="mb-4 text-xs p-3 border rounded bg-brand-slate/30 border-brand-dimmed/50 text-slate-300">
          <div className="flex justify-between mb-1">
            <span className="text-slate-500">Médecin:</span>
            <span className="font-bold text-brand-neon">{metadata.doctor}</span>
          </div>
          <div className="flex justify-between mb-1">
            <span className="text-slate-500">Patient:</span>
            <span className="font-bold text-brand-neon">{metadata.patient}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">Date:</span>
            <span className="font-bold text-brand-neon">{metadata.date}</span>
          </div>
          <p className="mt-2 text-[10px] text-center text-slate-500 italic border-t border-brand-dimmed/30 pt-2">
            *Ces métadonnées combinées aux médicaments forment le Hash cryptographique unique.
          </p>
        </div>
      )}

      {medications.length === 0 ? (
        <span className="text-sm italic text-slate-500">Aucun médicament détecté.</span>
      ) : (
        <div className="flex flex-col gap-3 overflow-y-auto max-h-48">
          {medications.map((med, index) => (
            <div key={index} className="flex items-center justify-between p-2 text-sm border rounded bg-brand-slate/20 border-brand-dimmed/50">
              <span className="font-bold text-slate-300">{med.molecule}</span>
              <span className="text-brand-neon">Qté: {med.quantity}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
