from abc import ABC, abstractmethod
from typing import Dict, Any

class DocumentAnalyzerPort(ABC):
    """Interface (Port) définissant le contrat pour l'analyse de documents médicaux."""
    
    @abstractmethod
    async def analyze(self, image_base64: str) -> Dict[str, Any]:
        """
        Analyse une image encodée en base64 et extrait le texte ainsi que les médicaments.
        Doit retourner un dictionnaire de la forme:
        {
            "raw_text": "Texte complet...",
            "medications": [
                {"molecule": "Nom", "quantity": 1}
            ]
        }
        """
        pass