import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.routes.auth import router as auth_router
from app.routes.email import router as email_router
from app.routes.face import router as face_router
from app.middleware import RateLimitMiddleware

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"{settings.APP_NAME} v{settings.VERSION} starting")
    init_db()
    logger.info("Database ready")
    if not settings.SMTP_USERNAME or "@" not in settings.SMTP_USERNAME:
        logger.warning("SMTP_USERNAME not configured. Email sending will fail.")
    if not settings.SECRET_KEY or settings.SECRET_KEY.startswith("change-this"):
        logger.warning("SECRET_KEY is using default value. Set a strong secret in production.")
    yield
    logger.info("Shutting down")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.add_middleware(RateLimitMiddleware)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "version": settings.VERSION,
        "app": settings.APP_NAME,
        "smtp_configured": bool(settings.SMTP_USERNAME and "@" in settings.SMTP_USERNAME),
    }


app.include_router(auth_router, prefix="/api/v1")
app.include_router(email_router, prefix="/api/v1")
app.include_router(face_router, prefix="/api/v1")
