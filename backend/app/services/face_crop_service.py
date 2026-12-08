import numpy as np

from app.services.face_service import detect_faces

MIN_FACE_SIZE = 80
PADDING_RATIO = 0.20

def detect_and_crop_face(image: np.ndarray) -> np.ndarray:
    """
    Detect exactly one face and return a validated BGR crop.

    This function does not generate or store face embeddings.
    """

    if not isinstance(image, np.ndarray):
        raise ValueError("Image must be a NumPy array.")

    if image.size == 0 or image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("Invalid image format.")

    image_height, image_width = image.shape[:2]

    if image_height < MIN_FACE_SIZE or image_width < MIN_FACE_SIZE:
        raise ValueError("Image resolution is too small.")

    detections = detect_faces(image)

    if len(detections) == 0:
        raise ValueError("No face detected.")

    if len(detections) != 1:
        raise ValueError("Exactly one face must be present.")

    box = detections[0]

    x = int(box["x"])
    y = int(box["y"])
    width = int(box["width"])
    height = int(box["height"])

    if width <= 0 or height <= 0:
        raise ValueError("Invalid face bounding box.")

    padding_x = int(width * PADDING_RATIO)
    padding_y = int(height * PADDING_RATIO)

    left = max(0, x - padding_x)
    top = max(0, y - padding_y)
    right = min(image_width, x + width + padding_x)
    bottom = min(image_height, y + height + padding_y)

    if right <= left or bottom <= top:
        raise ValueError("Face bounding box is outside the image.")

    face_crop = image[top:bottom, left:right].copy()

    crop_height, crop_width = face_crop.shape[:2]

    if crop_width < MIN_FACE_SIZE or crop_height < MIN_FACE_SIZE:
        raise ValueError("Detected face crop is too small.")

    return face_crop
