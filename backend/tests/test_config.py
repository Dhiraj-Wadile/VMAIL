def test_settings_loads():
    from app.config import settings

    assert settings.APP_NAME == "VMAIL - Voice Email for Visually Impaired"
    assert settings.VERSION == "2.1.0"
    assert settings.ALGORITHM == "HS256"
    assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 60


def test_settings_face_config():
    from app.config import settings

    assert settings.FACE_SIMILARITY_THRESHOLD == 0.40
    assert settings.FACE_MAX_REGISTRATION_FRAMES == 5
    assert isinstance(settings.FACE_LIVENESS_ENABLED, bool)


def test_settings_cors():
    from app.config import settings

    assert isinstance(settings.CORS_ORIGINS, list)
    assert len(settings.CORS_ORIGINS) > 0


def test_settings_rate_limit():
    from app.config import settings

    assert settings.RATE_LIMIT_ENABLED is True
    assert settings.RATE_LIMIT_REQUESTS == 30
    assert settings.RATE_LIMIT_WINDOW_SECONDS == 60
