import ast
import hashlib
import io
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Any, Iterable, Literal

import imagehash
import librosa
import numpy as np
from datasketch import MinHash, MinHashLSH
from PIL import Image

Modality = Literal["text", "image", "code", "audio"]


@dataclass
class FingerprintResult:
    modality: Modality
    fingerprint: str
    vector: np.ndarray | None = None
    canonical: str | None = None
    metadata: dict[str, Any] | None = None


class FingerprintEngine:
    def __init__(self, num_perm: int = 128, text_lsh_threshold: float = 0.82):
        self.num_perm = num_perm
        self.text_lsh = MinHashLSH(threshold=text_lsh_threshold, num_perm=num_perm)

    def generate(self, payload: bytes, modality: Modality) -> FingerprintResult:
        if modality == "text":
            return self._text_fingerprint(payload.decode("utf-8", errors="ignore"))
        if modality == "image":
            return self._image_fingerprint(payload)
        if modality == "code":
            return self._code_fingerprint(payload.decode("utf-8", errors="ignore"))
        if modality == "audio":
            return self._audio_fingerprint(payload)
        raise ValueError(f"Unsupported modality: {modality}")

    def similarity(self, left: FingerprintResult, right: FingerprintResult) -> float:
        if left.modality != right.modality:
            raise ValueError("Cannot compare fingerprints from different modalities.")

        if left.modality == "text":
            return self._minhash_similarity(left.fingerprint, right.fingerprint)

        if left.modality == "image":
            return self._phash_similarity(left.fingerprint, right.fingerprint)

        if left.modality == "code":
            return self.code_similarity(left, right)

        if left.modality == "audio":
            return self._audio_landmark_similarity(left, right)

        return 0.0

    def _normalize_text(self, text: str) -> list[str]:
        text = text.lower()
        text = re.sub(r"\s+", " ", text)
        text = re.sub(r"[^a-z0-9 ]", "", text)
        return text.split()

    def _order_tolerant_shingles(self, tokens: list[str], window: int = 4) -> Iterable[str]:
        if len(tokens) < window:
            yield " ".join(sorted(tokens))
            return

        for i in range(len(tokens) - window + 1):
            block = tokens[i : i + window]
            # Sorting inside each window makes this robust to minor word swaps.
            yield " ".join(sorted(block))

    def _text_fingerprint(self, text: str) -> FingerprintResult:
        tokens = self._normalize_text(text)
        minhash = self._build_text_minhash(tokens)
        serialized = ",".join(map(str, minhash.hashvalues.tolist()))
        return FingerprintResult(modality="text", fingerprint=serialized)

    def _build_text_minhash(self, tokens: list[str]) -> MinHash:
        minhash = MinHash(num_perm=self.num_perm)
        for shingle in self._order_tolerant_shingles(tokens):
            minhash.update(shingle.encode("utf-8"))
        return minhash

    def register_text_asset(self, asset_id: str, text_payload: bytes) -> None:
        tokens = self._normalize_text(text_payload.decode("utf-8", errors="ignore"))
        minhash = self._build_text_minhash(tokens)
        self.text_lsh.insert(asset_id, minhash)

    def detect_near_duplicate_text(self, text_payload: bytes) -> list[str]:
        tokens = self._normalize_text(text_payload.decode("utf-8", errors="ignore"))
        minhash = self._build_text_minhash(tokens)
        return self.text_lsh.query(minhash)

    def _minhash_similarity(self, left_fp: str, right_fp: str) -> float:
        left_vals = np.array([int(x) for x in left_fp.split(",")], dtype=np.uint64)
        right_vals = np.array([int(x) for x in right_fp.split(",")], dtype=np.uint64)
        if len(left_vals) != len(right_vals):
            return 0.0
        return float(np.mean(left_vals == right_vals))

    def _image_fingerprint(self, payload: bytes) -> FingerprintResult:
        image = Image.open(io.BytesIO(payload))
        hash_value = imagehash.phash(image)
        return FingerprintResult(modality="image", fingerprint=str(hash_value))

    def image_hamming_distance(self, left_fp: str, right_fp: str) -> int:
        left_hash = imagehash.hex_to_hash(left_fp)
        right_hash = imagehash.hex_to_hash(right_fp)
        return int(left_hash - right_hash)

    def _phash_similarity(self, left_fp: str, right_fp: str) -> float:
        left_hash = imagehash.hex_to_hash(left_fp)
        max_bits = left_hash.hash.size
        distance = self.image_hamming_distance(left_fp, right_fp)
        return max(0.0, 1.0 - (distance / max_bits))

    def _code_fingerprint(self, source_code: str) -> FingerprintResult:
        parsed = ast.parse(source_code)
        symbolic_tokens = self._walk_symbolic_ast(parsed)
        canonical = "|".join(symbolic_tokens) if symbolic_tokens else "EMPTY_FLOW"
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return FingerprintResult(
            modality="code",
            fingerprint=digest,
            canonical=canonical,
            metadata={"normalization_applied": True},
        )

    def _walk_symbolic_ast(self, node: ast.AST, depth: int = 0) -> list[str]:
        tokens: list[str] = []
        symbolic_map: dict[type[ast.AST], str] = {
            ast.For: "LOOP_STRUCTURE",
            ast.While: "LOOP_STRUCTURE",
            ast.AsyncFor: "LOOP_STRUCTURE",
            ast.If: "IF_STRUCTURE",
        }

        if isinstance(node, ast.Name):
            return [f"{depth}:VAR"]

        label = symbolic_map.get(type(node))
        if label is not None:
            tokens.append(f"{depth}:{label}:BEGIN")
            for child in ast.iter_child_nodes(node):
                tokens.extend(self._walk_symbolic_ast(child, depth + 1))
            tokens.append(f"{depth}:{label}:END")
            return tokens

        for child in ast.iter_child_nodes(node):
            tokens.extend(self._walk_symbolic_ast(child, depth))

        return tokens

    def _ast_similarity(self, left_fp: str, right_fp: str) -> float:
        # If canonical structures are not available, fall back to hash equality.
        return 1.0 if left_fp == right_fp else 0.0

    def code_similarity(self, left: FingerprintResult, right: FingerprintResult) -> float:
        if left.canonical is None or right.canonical is None:
            return self._ast_similarity(left.fingerprint, right.fingerprint)
        return SequenceMatcher(None, left.canonical, right.canonical).ratio()

    def _audio_fingerprint(self, payload: bytes) -> FingerprintResult:
        with io.BytesIO(payload) as file_obj:
            y, sr = librosa.load(file_obj, sr=22050, mono=True)

        spectrogram = np.abs(librosa.stft(y=y, n_fft=2048, hop_length=512))
        spectral_db = librosa.amplitude_to_db(spectrogram, ref=np.max)
        peaks = self._find_local_maxima(spectral_db)
        landmarks = self._build_landmark_hashes(peaks)

        canonical = "|".join(sorted(landmarks)) if landmarks else "NO_LANDMARKS"
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return FingerprintResult(
            modality="audio",
            fingerprint=digest,
            canonical=canonical,
            metadata={
                "normalization_applied": True,
                "peak_count": len(peaks),
                "landmark_count": len(landmarks),
            },
        )

    def _find_local_maxima(self, spectral_db: np.ndarray) -> list[tuple[int, int]]:
        if spectral_db.size == 0:
            return []

        threshold = float(np.percentile(spectral_db, 85))
        freq_bins, time_bins = spectral_db.shape
        peaks: list[tuple[int, int]] = []

        for t in range(1, time_bins - 1):
            for f in range(1, freq_bins - 1):
                value = spectral_db[f, t]
                if value < threshold:
                    continue

                neighborhood = spectral_db[f - 1 : f + 2, t - 1 : t + 2]
                if value >= float(np.max(neighborhood)):
                    peaks.append((t, f))

        peaks.sort(key=lambda x: (x[0], -x[1]))
        return peaks

    def _build_landmark_hashes(self, peaks: list[tuple[int, int]]) -> set[str]:
        fan_out = 5
        max_dt = 32
        landmark_hashes: set[str] = set()

        for i, (t1, f1) in enumerate(peaks):
            for t2, f2 in peaks[i + 1 : i + 1 + fan_out]:
                dt = t2 - t1
                if dt <= 0 or dt > max_dt:
                    continue
                payload = f"{f1}:{f2}:{dt}".encode("utf-8")
                landmark_hashes.add(hashlib.sha1(payload).hexdigest())

        return landmark_hashes

    def _audio_landmark_similarity(self, left: FingerprintResult, right: FingerprintResult) -> float:
        if left.canonical is None or right.canonical is None:
            return 0.0

        left_set = set(left.canonical.split("|")) if left.canonical != "NO_LANDMARKS" else set()
        right_set = set(right.canonical.split("|")) if right.canonical != "NO_LANDMARKS" else set()

        if not left_set and not right_set:
            return 1.0
        if not left_set or not right_set:
            return 0.0

        intersection = len(left_set.intersection(right_set))
        union = len(left_set.union(right_set))
        return float(intersection / union)
