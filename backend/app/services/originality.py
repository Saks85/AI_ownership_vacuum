from difflib import SequenceMatcher


def map_tof_level(hcs_score: float) -> str:
    if hcs_score < 20:
        return "Tier 1"
    if hcs_score <= 50:
        return "Tier 2"
    return "Tier 3"


def calculate_hcs(
    original_ai_hash: str,
    final_user_hash: str,
    similarity_score: float | None = None,
    modality: str | None = None,
    image_hamming_distance: int | None = None,
    normalization_applied: bool = True,
) -> tuple[float, str]:
    if similarity_score is None:
        similarity_score = SequenceMatcher(None, original_ai_hash, final_user_hash).ratio()

    if image_hamming_distance is not None:
        max_bits = 64
        calibrated_similarity = max(0.0, 1.0 - (image_hamming_distance / max_bits))
        if image_hamming_distance == 0:
            calibrated_similarity = 1.0
        elif image_hamming_distance < 10:
            calibrated_similarity = max(calibrated_similarity, 0.85)
        similarity_score = max(similarity_score, calibrated_similarity)

    # Code/audio fingerprints are already normalized upstream and should drive similarity directly.
    if modality in {"code", "audio"} and not normalization_applied:
        similarity_score *= 0.9

    similarity_score = max(0.0, min(1.0, similarity_score))
    hcs_score = round((1.0 - similarity_score) * 100.0, 2)
    return hcs_score, map_tof_level(hcs_score)
