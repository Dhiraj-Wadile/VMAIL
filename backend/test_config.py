from app.config import settings
print(f"App: {settings.APP_NAME} v{settings.VERSION}")
print(f"DB: {settings.DATABASE_URL}")
print(f"OpenAI Key: {'SET' if settings.OPENAI_API_KEY else 'NOT SET - Add to .env'}")
print(f"Face Threshold: {settings.FACE_SIMILARITY_THRESHOLD}")
print(f"Face Liveness: {settings.FACE_LIVENESS_ENABLED}")
print("All config OK")
