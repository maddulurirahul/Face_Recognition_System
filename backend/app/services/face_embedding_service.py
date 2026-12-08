from __future__ import annotations

import numpy as np
from deepface import DeepFace

from app.services.embedding_security import (
    encrypt_embedding,
    decrypt_embedding,
)

MODEL_NAME = "ArcFace"

def generate_encrypted_embedding(face_crop: np.ndarray) -> bytes:
    """
    Generate an encrypted ArcFace embedding from an already
    validated face crop.

    The calling API must verify student status, active consent,
    and authorization before invoking this function.
    """

    if not isinstance(face_crop, np.ndarray):
        raise ValueError("Face crop must be a NumPy array.")

    if face_crop.size == 0 or face_crop.ndim != 3:
        raise ValueError("Invalid face crop.")

    if face_crop.shape[0] < 32 or face_crop.shape[1] < 32:
        raise ValueError("Face crop is too small.")

    results = DeepFace.represent(
        img_path=face_crop,
        model_name=MODEL_NAME,
        detector_backend="skip",
        enforce_detection=False,
        align=False,
        max_faces=1,
        l2_normalize=True,
    )

    if not results or "embedding" not in results[0]:
        raise ValueError("Could not generate a face embedding.")

    vector = np.asarray(
        results[0]["embedding"],
        dtype=np.float32,
    )

    if vector.ndim != 1 or not np.all(np.isfinite(vector)):
        raise ValueError("Generated embedding is invalid.")

    if np.linalg.norm(vector) == 0:
        raise ValueError("Generated embedding has zero magnitude.")

    return encrypt_embedding(vector.tobytes())

def decrypt_embedding_vector(encrypted_embedding: bytes) -> np.ndarray:
    """Decrypt and validate a stored ArcFace embedding."""

    raw_embedding = decrypt_embedding(encrypted_embedding)

    if len(raw_embedding) % np.dtype(np.float32).itemsize != 0:
        raise ValueError("Stored embedding has an invalid format.")

    vector = np.frombuffer(raw_embedding, dtype=np.float32)

    if vector.ndim != 1 or not np.all(np.isfinite(vector)):
        raise ValueError("Stored embedding is invalid.")

    return vector.copy()
