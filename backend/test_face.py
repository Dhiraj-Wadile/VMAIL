import base64
import json
import cv2
import numpy as np
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
os.chdir(os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()

print("=" * 60)
print("FACE RECOGNITION TEST")
print("=" * 60)

# 1. Test model loading
print("\n[1] Loading InsightFace model...")
try:
    from insightface.app import FaceAnalysis
    app = FaceAnalysis(name="buffalo_m", providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=0, det_size=(320, 320))
    print("    OK: buffalo_m model loaded")
except Exception as e:
    print(f"    FAIL: {e}")
    sys.exit(1)

# 2. Create a test face image (use a real photo if available)
print("\n[2] Creating test image...")
test_img = np.zeros((480, 640, 3), dtype=np.uint8)
test_img[:] = (200, 180, 160)  # skin-like color

# Draw a simple face shape
cv2.ellipse(test_img, (320, 240), (100, 130), 0, 0, 360, (180, 150, 130), -1)
cv2.circle(test_img, (280, 210), 15, (50, 50, 50), -1)  # left eye
cv2.circle(test_img, (360, 210), 15, (50, 50, 50), -1)  # right eye
cv2.ellipse(test_img, (320, 280), (30, 15), 0, 0, 180, (100, 80, 80), 2)  # mouth

_, buffer = cv2.imencode('.jpg', test_img)
test_b64 = base64.b64encode(buffer).decode('utf-8')
print(f"    OK: Test image created ({len(test_b64)} bytes base64)")

# 3. Test face detection
print("\n[3] Testing face detection...")
img_bytes = base64.b64decode(test_b64)
nparr = np.frombuffer(img_bytes, np.uint8)
img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
faces = app.get(img)
print(f"    Detected {len(faces)} face(s)")
if len(faces) == 0:
    print("    WARNING: No face detected in synthetic image (expected)")
    print("    Using real camera image would detect a face")

# 4. Test embedding generation with synthetic face
print("\n[4] Testing embedding generation...")
if len(faces) > 0:
    face = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
    embedding = face.normed_embedding.tolist()
    print(f"    OK: Embedding generated ({len(embedding)} dimensions)")
    print(f"    First 5 values: {embedding[:5]}")
else:
    print("    SKIP: No face in synthetic image")

# 5. Test face service
print("\n[5] Testing FaceRecognitionService...")
from app.services.face_service import FaceRecognitionService
service = FaceRecognitionService()

# Test encode/decode
if len(faces) > 0:
    encoded = service.encode_embedding(embedding)
    decoded = service.decode_embedding(encoded)
    print(f"    OK: Encode/decode works ({len(decoded)} dimensions)")

# Test compare (same face should match)
if len(faces) > 0:
    is_match, similarity = service.compare_faces(embedding, embedding)
    print(f"    OK: Self-comparison: match={is_match}, similarity={similarity:.4f}")

# 6. Test with real image if available
print("\n[6] Testing with camera image...")
print("    To test with a real face, provide an image path:")
print("    python test_face.py --image path/to/photo.jpg")

if len(sys.argv) > 2 and sys.argv[1] == "--image":
    image_path = sys.argv[2]
    print(f"    Loading {image_path}...")
    real_img = cv2.imread(image_path)
    if real_img is not None:
        _, buffer = cv2.imencode('.jpg', real_img)
        real_b64 = base64.b64encode(buffer).decode('utf-8')
        
        # Generate embedding
        embedding = service.generate_embedding(real_b64)
        if embedding:
            print(f"    OK: Real face embedding generated ({len(embedding)} dimensions)")
            
            # Test liveness
            liveness = service.detect_liveness(real_b64)
            print(f"    Liveness: {liveness}")
        else:
            print("    FAIL: Could not generate embedding from real image")
    else:
        print(f"    FAIL: Could not load image from {image_path}")

print("\n" + "=" * 60)
print("TEST COMPLETE")
print("=" * 60)
