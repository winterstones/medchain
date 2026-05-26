from typing import List
from src.application.ports.utxo_repository import UTXORepository
from medchain_shared.dtos.utxo import UTXOModel

class GetUTXOsUseCase:
    """Cas d'usage : Récupérer tous les UTXOs générés pour une ordonnance donnée."""
    
    def __init__(self, utxo_repository: UTXORepository):
        self.utxo_repository = utxo_repository
        
    async def execute(self, identifier: str) -> List[UTXOModel]:
        # Tente de chercher par prescription_id (Short ID)
        utxos = await self.utxo_repository.get_by_prescription_id(identifier)
        if not utxos:
            # Si non trouvé, tente de chercher par content_hash
            utxos = await self.utxo_repository.get_by_content_hash(identifier)
        return utxos
