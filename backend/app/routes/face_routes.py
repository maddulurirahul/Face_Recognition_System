from __future__ import annotations

from fastapi import APIRouter, UploadFile, File, HTTPException
import numpy as np
import cv2

from app.services.face_service import detect_faces

router = APIRouter()
MAX_UPLOAD_BYTES = 5 * 1024 * 1024


@router.post("/detect")
async def face_detection(file: UploadFile = File(...)):

    # Check uploaded file type
    if file.content_type not in ["image/jpeg", "image/png", "image/webp"]:
        raise HTTPException(
            status_code=400,
            detail="Please upload a JPG, PNG or WEBP image."
        )

    # Read image into memory
    image_bytes = await file.read(MAX_UPLOAD_BYTES + 1)

    if not image_bytes or len(image_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=400,
            detail="Image is empty or exceeds the 5 MB limit."
        )

    # Convert bytes into OpenCV image
    image_array = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid image file."
        )

    # Detect faces
    print("Image dimensions:", image.shape)
    faces = detect_faces(image)

    if len(faces) == 0:
        return {
            "status": "success",
            "message": "No face detected.",
            "face_count": 0,
            "faces": []
        }

    if len(faces) > 1:
        return {
            "status": "multiple_faces",
            "message": "Please upload an image containing only one face.",
            "face_count": len(faces),
            "faces": faces
        }

    return {
        "status": "success",
        "message": "Face detected successfully!",
        "face_count": 1,
        "faces": faces
    }
