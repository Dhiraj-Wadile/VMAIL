import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import get_active_user
from app.core.container import Container, get_container
from app.database import get_db
from app.schemas import UserCreate, UserLogin, UserResponse, TokenResponse, FaceRegisterRequest
from app.services.auth_service import AuthService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _auth_service(container: Container = Depends(get_container), db: Session = Depends(get_db)) -> AuthService:
    container.set_db_session(db)
    return AuthService(
        user_repo=container.user_repository,
        hasher=container.password_hasher,
        token_service=container.token_service,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, service: AuthService = Depends(_auth_service)):
    user_data = data.model_dump(exclude_none=True)
    if "face_encoding" in user_data:
        del user_data["face_encoding"]

    result = service.register(user_data)
    if result[0] is None:
        error = result[1] or "Registration failed"
        raise HTTPException(status_code=400, detail=error)

    user, token = result
    return TokenResponse(
        access_token=token,
        user=UserResponse(**user),
    )


@router.post("/register-face", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_face(
    data: FaceRegisterRequest,
    service: AuthService = Depends(_auth_service),
    container: Container = Depends(get_container),
):
    logger.info(f"register-face: {len(data.frames)} frames, name={data.full_name}")
    for i, frame in enumerate(data.frames):
        logger.info(f"  Frame {i+1}: {len(frame)} chars (base64)")

    face_service = container.face_service
    embedding = face_service.generate_embedding_from_frames(data.frames)
    if embedding is None:
        logger.error("register-face: No face detected in any frame")
        raise HTTPException(
            status_code=400,
            detail="Could not detect a face. Please try again with better lighting.",
        )

    logger.info(f"register-face: Embedding generated ({len(embedding)} dims)")
    encoded = face_service.encode_embedding(embedding)
    result = service.register_with_face(
        face_encoding=encoded,
        full_name=data.full_name,
        phone=data.phone,
    )

    if result[0] is None:
        error = result[1] or "Registration failed"
        raise HTTPException(status_code=400, detail=error)

    user, token = result
    return TokenResponse(
        access_token=token,
        user=UserResponse(**user),
    )


@router.post("/login", response_model=TokenResponse)
def login(data: UserLogin, service: AuthService = Depends(_auth_service)):
    user, token, error = service.login(data.username, data.password)
    if error:
        raise HTTPException(status_code=401, detail=error)

    return TokenResponse(
        access_token=token,
        user=UserResponse(**user),
    )


@router.get("/me", response_model=UserResponse)
def get_profile(user: dict = Depends(get_active_user)):
    return UserResponse(**user)
