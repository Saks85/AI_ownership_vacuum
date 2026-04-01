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
) -> tuple[float, str]:
    if similarity_score is None:
        similarity_score = SequenceMatcher(None, original_ai_hash, final_user_hash).ratio()

    similarity_score = max(0.0, min(1.0, similarity_score))
    hcs_score = round((1.0 - similarity_score) * 100.0, 2)
    return hcs_score, map_tof_level(hcs_score)
