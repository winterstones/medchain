import { useEffect } from 'react';

export function useWebSocket({ correlationId, activeTab, onScanned, onMinted, setBlockchainStatus }) {
  useEffect(() => {
    if (!correlationId) return;
    
    const ws = new WebSocket(`ws://localhost:8000/ws/status/${correlationId}`);
    
    ws.onopen = () => { 
      setBlockchainStatus("Processing AI/OCR..."); 
    };
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.event === "prescription.scanned.success") {
        setBlockchainStatus("Minting UTXOs...");
        if (onScanned) onScanned(data);
      } else if (data.event === "utxo.token.issued") {
        setBlockchainStatus("Synced & Verified");
        if (onMinted) onMinted(data);
        ws.close();
      }
    };
    
    return () => ws.close();
  }, [correlationId]); // Ne dépendre que de correlationId pour éviter les boucles infinies de reconnexion
}
