import ast
import hashlib
import io
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Iterable, Literal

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
            return self._audio_similarity(left.vector, right.vector)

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

    def _phash_similarity(self, left_fp: str, right_fp: str) -> float:
        left_hash = imagehash.hex_to_hash(left_fp)
        right_hash = imagehash.hex_to_hash(right_fp)
        max_bits = left_hash.hash.size
        distance = left_hash - right_hash
        return max(0.0, 1.0 - (distance / max_bits))

    def _code_fingerprint(self, source_code: str) -> FingerprintResult:
        parsed = ast.parse(source_code)
        control_flow_tokens = self._walk_control_flow(parsed)
        canonical = "|".join(control_flow_tokens) if control_flow_tokens else "EMPTY_FLOW"
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return FingerprintResult(modality="code", fingerprint=digest, canonical=canonical)

    def _walk_control_flow(self, node: ast.AST, depth: int = 0) -> list[str]:
        tokens: list[str] = []
        control_types = (
            ast.If,
            ast.For,
            ast.While,
            ast.AsyncFor,
        )

        if isinstance(node, control_types):
            label = type(node).__name__
            tokens.append(f"{depth}:{label}:BEGIN")

            # Recursively process nested control flow while ignoring identifier names.
            for field in ast.iter_fields(node):
                value = field[1]
                if isinstance(value, list):
                    for child in value:
                        if isinstance(child, ast.AST):
                            tokens.extend(self._walk_control_flow(child, depth + 1))
                elif isinstance(value, ast.AST):
                    tokens.extend(self._walk_control_flow(value, depth + 1))

            tokens.append(f"{depth}:{label}:END")
            return tokens

        for _, value in ast.iter_fields(node):
            if isinstance(value, list):
                for child in value:
                    if isinstance(child, ast.Name):
                        continue
                    if isinstance(child, ast.AST):
                        tokens.extend(self._walk_control_flow(child, depth))
            elif isinstance(value, ast.Name):
                continue
            elif isinstance(value, ast.AST):
                tokens.extend(self._walk_control_flow(value, depth))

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

        chroma = librosa.feature.chroma_stft(y=y, sr=sr)
        spectral = librosa.feature.melspectrogram(y=y, sr=sr)

        chroma_profile = np.mean(chroma, axis=1)
        spectral_profile = np.mean(librosa.power_to_db(spectral), axis=1)[:24]
        vector = np.concatenate([chroma_profile, spectral_profile])

        quantized = np.round(vector, 2)
        digest = hashlib.sha256(quantized.tobytes()).hexdigest()
        return FingerprintResult(modality="audio", fingerprint=digest, vector=quantized)

    def _audio_similarity(self, left_vec: np.ndarray | None, right_vec: np.ndarray | None) -> float:
        if left_vec is None or right_vec is None:
            return 0.0

        min_len = min(len(left_vec), len(right_vec))
        if min_len == 0:
            return 0.0

        left = left_vec[:min_len]
        right = right_vec[:min_len]

        denominator = np.linalg.norm(left) * np.linalg.norm(right)
        if denominator == 0:
            return 0.0

        cosine = float(np.dot(left, right) / denominator)
        return max(0.0, min(1.0, cosine))
