import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from jose import JWTError, jwt

from app.config import settings
from app.core.interfaces import IPasswordHasher, ITokenService, IUserRepository

logger = logging.getLogger(__name__)


class PasswordHasher(IPasswordHasher):
    def hash(self, password: str) -> str:
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    def verify(self, password: str, hashed: str) -> bool:
        try:
            return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
        except Exception as e:
            logger.error(f"Password verification error: {e}")
            return False


class TokenService(ITokenService):
    def __init__(self):
        self._secret = settings.SECRET_KEY
        self._algorithm = settings.ALGORITHM
        self._expire_minutes = settings.ACCESS_TOKEN_EXPIRE_MINUTES

    def create_access_token(self, user_id: int) -> str:
        to_encode = {
            "sub": str(user_id),
            "iat": datetime.now(timezone.utc),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=self._expire_minutes),
        }
        return jwt.encode(to_encode, self._secret, algorithm=self._algorithm)

    def verify_token(self, token: str) -> Optional[int]:
        try:
            payload = jwt.decode(token, self._secret, algorithms=[self._algorithm])
            sub = payload.get("sub")
            if sub is None:
                return None
            return int(sub)
        except JWTError as e:
            logger.warning(f"Token verification failed: {e}")
            return None


class AuthService:
    def __init__(
        self,
        user_repo: IUserRepository,
        hasher: IPasswordHasher,
        token_service: ITokenService,
    ):
        self._repo = user_repo
        self._hasher = hasher
        self._tokens = token_service

    def register(self, user_data: dict) -> tuple[Optional[dict], Optional[str]]:
        if not user_data.get("username"):
            base = user_data["full_name"].lower().replace(" ", "")
            user_data["username"] = base
        username = user_data["username"]
        if self._repo.get_by_username(username):
            suffix = 1
            while self._repo.get_by_username(f"{username}{suffix}"):
                suffix += 1
            user_data["username"] = f"{username}{suffix}"

        if not user_data.get("email"):
            user_data["email"] = f"{user_data['username']}@email.com"

        if user_data.get("password"):
            user_data["hashed_password"] = self._hasher.hash(user_data.pop("password"))
        else:
            user_data.pop("password", None)
            user_data["hashed_password"] = None

        user = self._repo.create(user_data)
        token = self._tokens.create_access_token(user["id"])
        return user, token

    def register_with_face(
        self, face_encoding: str, full_name: str, phone: Optional[str] = None
    ) -> tuple[Optional[dict], Optional[str]]:
        base = full_name.lower().replace(" ", "")
        username = base
        if self._repo.get_by_username(username):
            suffix = 1
            while self._repo.get_by_username(f"{username}{suffix}"):
                suffix += 1
            username = f"{username}{suffix}"

        email = f"{username}@email.com"

        if self._repo.get_by_email(email):
            return None, "Email already registered"

        user_data = {
            "full_name": full_name,
            "username": username,
            "email": email,
            "phone": phone,
            "face_encoding": face_encoding,
            "hashed_password": None,
        }
        user = self._repo.create(user_data)
        token = self._tokens.create_access_token(user["id"])
        return user, token

    def login(self, username: str, password: Optional[str] = None) -> tuple[Optional[dict], Optional[str], Optional[str]]:
        user = self._repo.get_by_username(username)
        if not user:
            return None, None, "Invalid username or password"

        if not user.get("is_active", True):
            return None, None, "Account is deactivated"

        if password:
            if not self._hasher.verify(password, user["password"] or ""):
                return None, None, "Invalid username or password"
        else:
            if user.get("password"):
                return None, None, "Password required for this account"

        token = self._tokens.create_access_token(user["id"])
        return user, token, None

    def change_password(self, user_id: int, current_pw: str, new_pw: str) -> Optional[str]:
        user = self._repo.get_by_id(user_id)
        if not user:
            return "User not found"

        if not self._hasher.verify(current_pw, user["password"] or ""):
            return "Current password is incorrect"

        if current_pw == new_pw:
            return "New password must be different from current password"

        self._repo.update(user_id, {"hashed_password": self._hasher.hash(new_pw)})
        return None

    def get_profile(self, user_id: int) -> Optional[dict]:
        return self._repo.get_by_id(user_id)
