import asyncio
import unittest
from unittest.mock import patch

import numpy as np
from fastapi import HTTPException

from app.routes.face_routes import MAX_UPLOAD_BYTES, face_detection


class SyntheticUpload:
    def __init__(self, content_type, payload):
        self.content_type = content_type
        self.payload = payload
        self.read_limit = None

    async def read(self, size=-1):
        self.read_limit = size
        return self.payload if size < 0 else self.payload[:size]


class FaceUploadTests(unittest.TestCase):
    def test_invalid_mime_type_is_rejected_without_reading_file(self):
        upload = SyntheticUpload("text/plain", b"synthetic")

        with self.assertRaises(HTTPException) as raised:
            asyncio.run(face_detection(upload))

        self.assertEqual(raised.exception.status_code, 400)
        self.assertIsNone(upload.read_limit)

    def test_oversized_upload_is_read_only_to_limit_plus_one(self):
        upload = SyntheticUpload(
            "image/jpeg",
            b"x" * (MAX_UPLOAD_BYTES + 1),
        )

        with self.assertRaises(HTTPException) as raised:
            asyncio.run(face_detection(upload))

        self.assertEqual(raised.exception.status_code, 400)
        self.assertEqual(upload.read_limit, MAX_UPLOAD_BYTES + 1)

    def test_synthetic_image_is_decoded_and_returns_empty_detection(self):
        upload = SyntheticUpload("image/png", b"synthetic-image-bytes")
        image = np.zeros((128, 128, 3), dtype=np.uint8)

        with (
            patch(
                "app.routes.face_routes.cv2.imdecode",
                return_value=image,
            ),
            patch(
                "app.routes.face_routes.detect_faces",
                return_value=[],
            ) as detector,
        ):
            result = asyncio.run(face_detection(upload))

        self.assertEqual(result["face_count"], 0)
        self.assertEqual(result["faces"], [])
        detector.assert_called_once_with(image)


if __name__ == "__main__":
    unittest.main()
