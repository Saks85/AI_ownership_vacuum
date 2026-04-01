from datetime import datetime
from pydantic import BaseModel


class ProvenanceCertificate(BaseModel):
    asset_uuid: str
    timestamp: datetime
    modality: str
    hcs_score: float
    tof_level: str
    ai_original_fingerprint: str
    user_edited_fingerprint: str
    similarity_score: float
    near_duplicate_text_match: bool | None = None


class ProvenanceResponse(BaseModel):
    certificate: ProvenanceCertificate
    ledger_recorded: bool
