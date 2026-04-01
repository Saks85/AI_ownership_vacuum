import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ledger import AssetLedger
from app.schemas.provenance import ProvenanceCertificate, ProvenanceResponse
from app.services.fingerprint_engine import FingerprintEngine, Modality
from app.services.originality import calculate_hcs

router = APIRouter(prefix="/api/provenance", tags=["provenance"])
engine = FingerprintEngine()


def _detect_modality(filename: str) -> Modality:
    ext = Path(filename).suffix.lower()
    if ext in {".txt", ".md"}:
        return "text"
    if ext in {".png", ".jpg", ".jpeg", ".webp"}:
        return "image"
    if ext in {".py", ".js", ".ts", ".java", ".cpp"}:
        return "code"
    if ext in {".mp3", ".wav", ".flac", ".ogg"}:
        return "audio"
    raise HTTPException(status_code=400, detail=f"Unsupported file extension: {ext}")


@router.post("/analyze", response_model=ProvenanceResponse)
async def analyze_asset(
    ai_original: UploadFile = File(...),
    user_edited: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if ai_original.filename is None or user_edited.filename is None:
        raise HTTPException(status_code=400, detail="Missing file names.")

    modality_left = _detect_modality(ai_original.filename)
    modality_right = _detect_modality(user_edited.filename)

    if modality_left != modality_right:
        raise HTTPException(status_code=400, detail="Both files must be the same modality.")

    ai_payload = await ai_original.read()
    user_payload = await user_edited.read()

    try:
        original_fp = engine.generate(ai_payload, modality_left)
        edited_fp = engine.generate(user_payload, modality_right)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Fingerprint generation failed: {exc}") from exc

    similarity = engine.similarity(original_fp, edited_fp)
    image_hamming_distance = None
    image_match_calibration = None

    if modality_left == "image":
        image_hamming_distance = engine.image_hamming_distance(
            original_fp.fingerprint,
            edited_fp.fingerprint,
        )
        if image_hamming_distance == 0:
            image_match_calibration = "Exact Copy"
        elif image_hamming_distance < 10:
            image_match_calibration = "Resized/Filtered Variant"
        else:
            image_match_calibration = "Divergent Image"

    normalization_applied = modality_left in {"code", "audio"}
    hcs_score, tof_level = calculate_hcs(
        original_fp.fingerprint,
        edited_fp.fingerprint,
        similarity,
        modality=modality_left,
        image_hamming_distance=image_hamming_distance,
        normalization_applied=normalization_applied,
    )
    near_duplicate_text_match = None

    if modality_left == "text":
        probe_id = f"probe-{uuid.uuid4()}"
        engine.register_text_asset(probe_id, ai_payload)
        matches = engine.detect_near_duplicate_text(user_payload)
        near_duplicate_text_match = probe_id in matches

    certificate = ProvenanceCertificate(
        asset_uuid=str(uuid.uuid4()),
        timestamp=datetime.now(tz=timezone.utc),
        modality=modality_left,
        hcs_score=hcs_score,
        tof_level=tof_level,
        ai_original_fingerprint=original_fp.fingerprint,
        user_edited_fingerprint=edited_fp.fingerprint,
        similarity_score=round(similarity, 4),
        near_duplicate_text_match=near_duplicate_text_match,
        image_phash_hamming_distance=image_hamming_distance,
        image_match_calibration=image_match_calibration,
        normalization_applied=normalization_applied,
    )

    db_record = AssetLedger(
        asset_uuid=certificate.asset_uuid,
        modality=certificate.modality,
        hcs_score=certificate.hcs_score,
        tof_level=certificate.tof_level,
        certificate_json=certificate.model_dump_json(),
    )
    db.add(db_record)
    db.commit()

    return ProvenanceResponse(certificate=certificate, ledger_recorded=True)


@router.get("/ledger/{asset_uuid}", response_model=ProvenanceCertificate)
def get_ledger_record(asset_uuid: str, db: Session = Depends(get_db)):
    record = db.get(AssetLedger, asset_uuid)
    if record is None:
        raise HTTPException(status_code=404, detail="Asset not found in ledger.")
    return ProvenanceCertificate(**json.loads(record.certificate_json))
