from pathlib import Path

import cv2
import mediapipe as mp


MODEL_PATH = Path(__file__).resolve().parents[2] / "face_detection_full_range.tflite"


def detect_faces(image):

    # Convert BGR image to RGB
    rgb_image = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2RGB
    )

    # Create MediaPipe face detector
    with mp.tasks.vision.FaceDetector.create_from_options(
        mp.tasks.vision.FaceDetectorOptions(
            base_options=mp.tasks.BaseOptions(
                model_asset_path=str(MODEL_PATH)
            ),
            running_mode=mp.tasks.vision.RunningMode.IMAGE,
            min_detection_confidence=0.3
        )
    ) as detector:

        # Convert image for MediaPipe
        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_image
        )

        # Detect faces
        result = detector.detect(mp_image)

    # Store detected face coordinates
    face_results = []

    if result.detections:
        for detection in result.detections:

            box = detection.bounding_box

            face_results.append({
                "x": int(box.origin_x),
                "y": int(box.origin_y),
                "width": int(box.width),
                "height": int(box.height)
            })

    return face_results
