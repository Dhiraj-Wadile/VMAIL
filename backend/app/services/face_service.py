import base64
import json
import logging
import threading
from typing import Optional

import cv2
import numpy as np

from app.config import settings
from app.core.interfaces import IFaceRecognitionService

logger = logging.getLogger(__name__)

_face_model_lock = threading.Lock()
_face_app = None


def _get_face_app():
    global _face_app
    with _face_model_lock:
        if _face_app is None:
            try:
                from insightface.app import FaceAnalysis
                logger.info("Loading InsightFace buffalo_m model...")
                _face_app = FaceAnalysis(
                    name="buffalo_m",
                    providers=["CPUExecutionProvider"],
                )
                _face_app.prepare(ctx_id=0, det_size=(640, 640))
                logger.info("InsightFace buffalo_m model loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load InsightFace model: {e}", exc_info=True)
                _face_app = None
    return _face_app


def _decode_image(image_data: str) -> Optional[np.ndarray]:
    try:
        if not image_data or len(image_data) < 100:
            logger.error(f"Image data too short: {len(image_data) if image_data else 0} chars")
            return None

        img_bytes = base64.b64decode(image_data)
        logger.debug(f"Decoded base64: {len(img_bytes)} bytes")

        nparr = np.frombuffer(img_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            logger.error("cv2.imdecode returned None")
            return None

        h, w = img.shape[:2]
        logger.debug(f"Image decoded: {w}x{h}")

        if w < 50 or h < 50:
            logger.warning(f"Image too small: {w}x{h}")
            return None

        return img
    except Exception as e:
        logger.error(f"Image decode error: {e}")
        return None


def _preprocess_for_detection(img: np.ndarray) -> np.ndarray:
    """Enhance image for better face detection."""
    # If image is very dark or very bright, normalize
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    mean_brightness = np.mean(gray)

    if mean_brightness < 40 or mean_brightness > 220:
        # Apply CLAHE for contrast enhancement
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        lab[:, :, 0] = clahe.apply(lab[:, :, 0])
        img = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        logger.info(f"Applied brightness correction (mean={mean_brightness:.0f})")

    # Ensure minimum size for detection
    h, w = img.shape[:2]
    if w < 640 or h < 640:
        scale = max(640 / w, 640 / h)
        new_w, new_h = int(w * scale), int(h * scale)
        img = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        logger.info(f"Resized for detection: {w}x{h} -> {new_w}x{new_h}")

    return img


class FaceRecognitionService(IFaceRecognitionService):
    def __init__(self):
        self._similarity_threshold = settings.FACE_SIMILARITY_THRESHOLD

    def generate_embedding(self, image_data: str) -> Optional[list[float]]:
        try:
            img = _decode_image(image_data)
            if img is None:
                return None

            app = _get_face_app()
            if app is None:
                logger.error("Face model not available")
                return None

            # Try direct detection first
            faces = app.get(img)

            # If no faces, try with preprocessing
            if not faces:
                logger.info("No face in original, trying preprocessed image")
                processed = _preprocess_for_detection(img)
                faces = app.get(processed)

            if not faces:
                logger.warning(f"No face detected after preprocessing. Image shape: {img.shape}")
                return None

            logger.info(f"Detected {len(faces)} face(s)")
            face = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
            embedding = face.normed_embedding.tolist()
            return embedding

        except Exception as e:
            logger.error(f"Error generating face embedding: {e}", exc_info=True)
            return None

    def generate_embedding_from_frames(self, frames: list[str]) -> Optional[list[float]]:
        all_embeddings = []
        for i, frame_data in enumerate(frames):
            embedding = self.generate_embedding(frame_data)
            if embedding:
                all_embeddings.append(embedding)
                logger.info(f"Frame {i+1}/{len(frames)}: embedding generated ({len(embedding)} dims)")
            else:
                logger.warning(f"Frame {i+1}/{len(frames)}: no face detected, skipping")

        if not all_embeddings:
            logger.error("No valid embeddings from any frame")
            return None

        if len(all_embeddings) == 1:
            return all_embeddings[0]

        avg_embedding = np.mean(all_embeddings, axis=0)
        norm = np.linalg.norm(avg_embedding)
        if norm > 0:
            avg_embedding = avg_embedding / norm
        return avg_embedding.tolist()

    def compare_faces(
        self, embedding1: list[float], embedding2: list[float]
    ) -> tuple[bool, float]:
        try:
            e1 = np.array(embedding1)
            e2 = np.array(embedding2)
            similarity = float(np.dot(e1, e2))
            is_match = similarity >= self._similarity_threshold
            logger.info(f"Face comparison: similarity={similarity:.4f}, threshold={self._similarity_threshold}, match={is_match}")
            return is_match, similarity
        except Exception as e:
            logger.error(f"Error comparing faces: {e}")
            return False, 0.0

    def find_matching_user(
        self, embedding: list[float], stored_encodings: dict[int, str]
    ) -> Optional[tuple[int, float]]:
        best_match_id = None
        best_similarity = -1.0

        logger.info(f"Comparing against {len(stored_encodings)} stored face(s)")
        for user_id, encoding_str in stored_encodings.items():
            try:
                stored = json.loads(encoding_str)
                is_match, similarity = self.compare_faces(embedding, stored)
                if is_match and similarity > best_similarity:
                    best_similarity = similarity
                    best_match_id = user_id
            except Exception as e:
                logger.warning(f"Error comparing with user {user_id}: {e}")
                continue

        if best_match_id is not None:
            logger.info(f"Best match: user_id={best_match_id}, similarity={best_similarity:.4f}")
        else:
            logger.warning("No matching user found")
        return (best_match_id, best_similarity) if best_match_id is not None else None

    def encode_embedding(self, embedding: list[float]) -> str:
        return json.dumps(embedding)

    def decode_embedding(self, encoded: str) -> Optional[list[float]]:
        try:
            return json.loads(encoded)
        except Exception:
            return None

    def detect_face_quick(self, image_data: str) -> dict:
        try:
            img = _decode_image(image_data)
            if img is None:
                return {"detected": False, "face_count": 0}

            app = _get_face_app()
            if app is None:
                return {"detected": False, "face_count": 0}

            faces = app.get(img)
            if not faces:
                processed = _preprocess_for_detection(img)
                faces = app.get(processed)

            return {
                "detected": len(faces) >= 1,
                "face_count": len(faces),
            }
        except Exception as e:
            logger.error(f"Quick face detection error: {e}")
            return {"detected": False, "face_count": 0}

    def detect_liveness(self, image_data: str) -> dict:
        try:
            img = _decode_image(image_data)
            if img is None:
                return {"is_live": False, "confidence": 0.0, "reason": "Invalid image"}

            app = _get_face_app()
            if app is None:
                return {"is_live": False, "confidence": 0.0, "reason": "Model not available"}

            faces = app.get(img)
            if not faces:
                return {"is_live": False, "confidence": 0.0, "reason": "No face detected"}

            if len(faces) > 1:
                return {"is_live": False, "confidence": 0.3, "reason": "Multiple faces detected"}

            face = faces[0]
            bbox = face.bbox.astype(int)
            h, w = img.shape[:2]
            x1, y1 = max(0, bbox[0]), max(0, bbox[1])
            x2, y2 = min(w, bbox[2]), min(h, bbox[3])

            if x2 - x1 < 30 or y2 - y1 < 30:
                return {"is_live": False, "confidence": 0.1, "reason": "Face too small"}

            face_region = img[y1:y2, x1:x2]
            if face_region.size == 0:
                return {"is_live": False, "confidence": 0.0, "reason": "Invalid face region"}

            face_gray = cv2.cvtColor(face_region, cv2.COLOR_BGR2GRAY)
            brightness = np.mean(face_gray)

            if brightness < 20 or brightness > 240:
                return {"is_live": False, "confidence": 0.2, "reason": "Poor lighting"}

            confidence = min(1.0, (x2 - x1) / 100) * 0.4
            confidence += (1.0 - abs(brightness - 128) / 128) * 0.3
            confidence += 0.3

            return {
                "is_live": True,
                "confidence": round(min(1.0, confidence), 2),
                "reason": "Passed",
            }

        except Exception as e:
            logger.error(f"Liveness detection error: {e}", exc_info=True)
            return {"is_live": False, "confidence": 0.0, "reason": "Detection failed"}
