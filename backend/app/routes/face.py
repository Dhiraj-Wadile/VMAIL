from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth import get_active_user
from app.config import settings
from app.core.container import Container, get_container
from app.database import get_db
from app.schemas import UserResponse

router = APIRouter(prefix="/face", tags=["Face Authentication"])


class FaceRegistrationRequest(BaseModel):
    frames: list[str] = Field(..., min_length=3, max_length=10, description="Base64 encoded image frames")


class FaceLoginRequest(BaseModel):
    image: str = Field(..., description="Base64 encoded image frame")


class LivenessCheckRequest(BaseModel):
    image: str = Field(..., description="Base64 encoded image for liveness check")


class FaceDetectionRequest(BaseModel):
    image: str = Field(..., description="Base64 encoded image for quick face detection")


class FaceRegistrationResponse(BaseModel):
    success: bool
    message: str


class FaceLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
    confidence: float


class LivenessResponse(BaseModel):
    is_live: bool
    confidence: float
    reason: str


class FaceDetectionResponse(BaseModel):
    detected: bool
    face_count: int


def _services(container: Container = Depends(get_container), db: Session = Depends(get_db)):
    container.set_db_session(db)
    return {
        "face": container.face_service,
        "user_repo": container.user_repository,
        "token_service": container.token_service,
    }


@router.post("/register", response_model=FaceRegistrationResponse)
def register_face(
    data: FaceRegistrationRequest,
    user: dict = Depends(get_active_user),
    services: dict = Depends(_services),
):
    face_service = services["face"]
    user_repo = services["user_repo"]

    embedding = face_service.generate_embedding_from_frames(data.frames)
    if embedding is None:
        raise HTTPException(
            status_code=400,
            detail="Could not detect a face in the provided images. Please try again with better lighting.",
        )

    if settings.FACE_LIVENESS_ENABLED:
        liveness = face_service.detect_liveness(data.frames[0])
        if not liveness["is_live"]:
            raise HTTPException(
                status_code=400,
                detail=f"Liveness check failed: {liveness['reason']}. Please try again.",
            )

    encoded = face_service.encode_embedding(embedding)
    user_repo.update_face_encoding(user["id"], encoded)

    return FaceRegistrationResponse(
        success=True,
        message="Face registered successfully",
    )


@router.post("/login", response_model=FaceLoginResponse)
def login_with_face(
    data: FaceLoginRequest,
    services: dict = Depends(_services),
):
    face_service = services["face"]
    user_repo = services["user_repo"]
    token_service = services["token_service"]

    embedding = face_service.generate_embedding(data.image)
    if embedding is None:
        raise HTTPException(
            status_code=400,
            detail="Could not detect a face. Please try again.",
        )

    if settings.FACE_LIVENESS_ENABLED:
        liveness = face_service.detect_liveness(data.image)
        if not liveness["is_live"]:
            raise HTTPException(
                status_code=400,
                detail=f"Liveness check failed: {liveness['reason']}",
            )

    stored_encodings = user_repo.get_all_with_face_encoding()
    if not stored_encodings:
        raise HTTPException(
            status_code=404,
            detail="No registered faces found. Please register first.",
        )

    result = face_service.find_matching_user(embedding, stored_encodings)
    if result is None:
        raise HTTPException(
            status_code=401,
            detail="Face not recognized. Please try again or use password login.",
        )

    user_id, confidence = result
    user = user_repo.get_by_id(user_id)
    if not user or not user.get("is_active", True):
        raise HTTPException(
            status_code=401,
            detail="Account not found or deactivated.",
        )

    token = token_service.create_access_token(user_id)

    return FaceLoginResponse(
        access_token=token,
        user=UserResponse(**user),
        confidence=round(confidence, 4),
    )


@router.post("/liveness", response_model=LivenessResponse)
def check_liveness(
    data: LivenessCheckRequest,
    services: dict = Depends(_services),
):
    face_service = services["face"]
    result = face_service.detect_liveness(data.image)
    return LivenessResponse(**result)


@router.post("/detect", response_model=FaceDetectionResponse)
def detect_face(
    data: FaceDetectionRequest,
    services: dict = Depends(_services),
):
    face_service = services["face"]
    result = face_service.detect_face_quick(data.image)
    return FaceDetectionResponse(**result)


@router.delete("/deregister")
def deregister_face(
    user: dict = Depends(get_active_user),
    services: dict = Depends(_services),
):
    user_repo = services["user_repo"]
    user_repo.update_face_encoding(user["id"], None)
    return {"message": "Face data removed successfully"}


@router.get("/status")
def face_status(
    user: dict = Depends(get_active_user),
    services: dict = Depends(_services),
):
    user_repo = services["user_repo"]
    user_data = user_repo.get_by_id(user["id"])
    has_face = user_data is not None and user_data.get("face_encoding") is not None
    return {"registered": has_face}
