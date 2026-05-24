from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timezone

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class UTXOModel(BaseModel):
    """
    Modèle strict d'un UTXO (Unspent Transaction Output).
    Représente une boîte de médicament unique et indivisible.
    """
    utxo_id: str = Field(..., description="Hash SHA3-512 unique servant d'identifiant à cet UTXO")
    prescription_id: str = Field(..., description="ID unique de l'ordonnance source (Short ID)")
    content_hash: Optional[str] = Field(None, description="Hash canonisé du contenu de l'ordonnance pour vérifier l'idempotence")
    molecule_hash: str = Field(..., description="Empreinte SHA3-512 de la molécule (Zero Clear Data)")
    quantity: int = Field(default=1, description="Modèle unitaire, quantité toujours égale à 1")
    box_index: int = Field(..., description="Index de la boîte pour cette molécule (ex: boîte 2 sur 3)")
    nonce: str = Field(..., description="Sel cryptographique unique généré lors de l'émission")
    created_at: datetime = Field(default_factory=utc_now)
    is_spent: bool = Field(default=False, description="Passe à True quand le médicament est délivré")
    spent_at: Optional[datetime] = None
