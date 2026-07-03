from typing import Optional

from sqlalchemy.orm import Session

from app.core.interfaces import IUserRepository
from app.models.user import User


class UserRepository(IUserRepository):
    def __init__(self, db: Session):
        self._db = db

    def get_by_id(self, user_id: int) -> Optional[dict]:
        user = self._db.query(User).filter(User.id == user_id).first()
        return self._to_dict(user) if user else None

    def get_by_username(self, username: str) -> Optional[dict]:
        user = self._db.query(User).filter(User.username == username).first()
        return self._to_dict(user) if user else None

    def get_by_email(self, email: str) -> Optional[dict]:
        user = self._db.query(User).filter(User.email == email).first()
        return self._to_dict(user) if user else None

    def get_all_with_face_encoding(self) -> dict[int, str]:
        users = (
            self._db.query(User)
            .filter(User.face_encoding.isnot(None), User.is_active == True)
            .all()
        )
        return {user.id: user.face_encoding for user in users}

    def update_face_encoding(self, user_id: int, encoding: Optional[str]) -> bool:
        rows = self._db.query(User).filter(User.id == user_id).update(
            {"face_encoding": encoding}
        )
        self._db.commit()
        return rows > 0

    def create(self, data: dict) -> dict:
        user = User(**data)
        self._db.add(user)
        self._db.commit()
        self._db.refresh(user)
        return self._to_dict(user)

    def update(self, user_id: int, data: dict) -> bool:
        rows = self._db.query(User).filter(User.id == user_id).update(data)
        self._db.commit()
        return rows > 0

    @staticmethod
    def _to_dict(user: User) -> dict:
        return {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "username": user.username,
            "password": user.hashed_password,
            "phone": user.phone,
            "age": user.age,
            "gender": user.gender,
            "is_active": user.is_active,
            "face_encoding": user.face_encoding,
        }
