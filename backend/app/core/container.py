from functools import lru_cache
from typing import Optional

from app.core.interfaces import (
    IEmailSender,
    IEmailFetcher,
    IVoiceProvider,
    IPasswordHasher,
    ITokenService,
    IUserRepository,
    IFaceRecognitionService,
    IAIService,
)
from app.repositories.user_repository import UserRepository


class Container:
    def __init__(self):
        self._db_session = None

        self._email_sender: Optional[IEmailSender] = None
        self._email_fetcher: Optional[IEmailFetcher] = None
        self._voice_provider: Optional[IVoiceProvider] = None
        self._password_hasher: Optional[IPasswordHasher] = None
        self._token_service: Optional[ITokenService] = None
        self._user_repo: Optional[IUserRepository] = None
        self._face_service: Optional[IFaceRecognitionService] = None
        self._ai_service: Optional[IAIService] = None

    def set_db_session(self, session):
        self._db_session = session
        self._user_repo = None

    @property
    def user_repository(self) -> IUserRepository:
        if self._user_repo is None:
            if self._db_session is None:
                raise RuntimeError("Database session not set. Call set_db_session() first.")
            self._user_repo = UserRepository(self._db_session)
        return self._user_repo

    @property
    def password_hasher(self) -> IPasswordHasher:
        if self._password_hasher is None:
            from app.services.auth_service import PasswordHasher
            self._password_hasher = PasswordHasher()
        return self._password_hasher

    @property
    def token_service(self) -> ITokenService:
        if self._token_service is None:
            from app.services.auth_service import TokenService
            self._token_service = TokenService()
        return self._token_service

    @property
    def email_sender(self) -> IEmailSender:
        if self._email_sender is None:
            from app.services.smtp_client import SmtpClient
            self._email_sender = SmtpClient()
        return self._email_sender

    @property
    def email_fetcher(self) -> IEmailFetcher:
        if self._email_fetcher is None:
            from app.services.imap_client import ImapClient
            self._email_fetcher = ImapClient()
        return self._email_fetcher

    @property
    def voice_provider(self) -> IVoiceProvider:
        if self._voice_provider is None:
            from app.services.voice_service import VoiceService
            self._voice_provider = VoiceService()
        return self._voice_provider

    @property
    def face_service(self) -> IFaceRecognitionService:
        if self._face_service is None:
            from app.services.face_service import FaceRecognitionService
            self._face_service = FaceRecognitionService()
        return self._face_service

    @property
    def ai_service(self) -> IAIService:
        if self._ai_service is None:
            from app.services.ai_service import AIService
            self._ai_service = AIService()
        return self._ai_service

@lru_cache()
def get_container() -> Container:
    return Container()
