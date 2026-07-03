from abc import ABC, abstractmethod
from typing import Optional


class IEmailSender(ABC):
    @abstractmethod
    def send(self, to: str, subject: str, body: str, attachment_path: Optional[str] = None) -> bool:
        ...


class IEmailFetcher(ABC):
    @abstractmethod
    def fetch_inbox(self, limit: int = 10) -> list[dict]:
        ...

    @abstractmethod
    def get_summary(self) -> dict:
        ...

    @abstractmethod
    def delete_by_subject(self, subject_filter: str) -> int:
        ...


class IVoiceProvider(ABC):
    @abstractmethod
    def speak(self, text: str) -> None:
        ...

    @abstractmethod
    def listen(self, timeout: int = 5, phrase_limit: int = 10) -> str:
        ...

    @abstractmethod
    def parse_command(self, text: str) -> dict:
        ...


class IFaceRecognitionService(ABC):
    @abstractmethod
    def generate_embedding(self, image_data: str) -> Optional[list[float]]:
        ...

    @abstractmethod
    def generate_embedding_from_frames(self, frames: list[str]) -> Optional[list[float]]:
        ...

    @abstractmethod
    def compare_faces(self, embedding1: list[float], embedding2: list[float]) -> tuple[bool, float]:
        ...

    @abstractmethod
    def find_matching_user(
        self, embedding: list[float], stored_encodings: dict[int, str]
    ) -> Optional[tuple[int, float]]:
        ...

    @abstractmethod
    def encode_embedding(self, embedding: list[float]) -> str:
        ...

    @abstractmethod
    def decode_embedding(self, encoded: str) -> Optional[list[float]]:
        ...

    @abstractmethod
    def detect_liveness(self, image_data: str) -> dict:
        ...


class IAIService(ABC):
    @abstractmethod
    def compose_email(
        self,
        recipient: str,
        subject_hint: str,
        body_hint: str,
        language: str = "english",
        tone: str = "professional",
    ) -> dict:
        ...

    @abstractmethod
    def generate_reply(
        self,
        original_email: str,
        reply_intent: str,
        tone: str = "professional",
    ) -> str:
        ...

    @abstractmethod
    def generate_reply_options(
        self,
        original_email: str,
        tones: list[str] = None,
    ) -> dict[str, str]:
        ...

    @abstractmethod
    def summarize_email(self, email_body: str, max_length: int = 100) -> str:
        ...

    @abstractmethod
    def search_emails(self, query: str, emails: list[dict]) -> list[dict]:
        ...

    @abstractmethod
    def parse_natural_command(self, text: str) -> dict:
        ...


class IPasswordHasher(ABC):
    @abstractmethod
    def hash(self, password: str) -> str:
        ...

    @abstractmethod
    def verify(self, password: str, hashed: str) -> bool:
        ...


class ITokenService(ABC):
    @abstractmethod
    def create_access_token(self, user_id: int) -> str:
        ...

    @abstractmethod
    def verify_token(self, token: str) -> int:
        ...


class IUserRepository(ABC):
    @abstractmethod
    def get_by_id(self, user_id: int) -> Optional[dict]:
        ...

    @abstractmethod
    def get_by_username(self, username: str) -> Optional[dict]:
        ...

    @abstractmethod
    def get_by_email(self, email: str) -> Optional[dict]:
        ...

    @abstractmethod
    def create(self, data: dict) -> dict:
        ...

    @abstractmethod
    def update(self, user_id: int, data: dict) -> bool:
        ...

    @abstractmethod
    def get_all_with_face_encoding(self) -> dict[int, str]:
        ...

    @abstractmethod
    def update_face_encoding(self, user_id: int, encoding: Optional[str]) -> bool:
        ...
