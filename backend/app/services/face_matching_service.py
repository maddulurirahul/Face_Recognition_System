import numpy as np

EMBEDDING_DIMENSIONS = 512

def calculate_cosine_similarity(
    embedding_a: np.ndarray,
    embedding_b: np.ndarray,
) -> float:
    """
    Calculate cosine similarity between two 512-dimensional vectors.

    Returns a score from -1.0 to 1.0.
    This function does not identify a person or record attendance.
    """

    a = np.asarray(embedding_a, dtype=np.float32)
    b = np.asarray(embedding_b, dtype=np.float32)

    if a.shape != (EMBEDDING_DIMENSIONS,):
        raise ValueError("First embedding must contain 512 values.")

    if b.shape != (EMBEDDING_DIMENSIONS,):
        raise ValueError("Second embedding must contain 512 values.")

    if not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):
        raise ValueError("Embeddings contain invalid numerical values.")

    norm_a = float(np.linalg.norm(a))
    norm_b = float(np.linalg.norm(b))

    if norm_a == 0 or norm_b == 0:
        raise ValueError("Zero-length embeddings cannot be compared.")

    similarity = float(np.dot(a, b) / (norm_a * norm_b))

    return float(np.clip(similarity, -1.0, 1.0))
