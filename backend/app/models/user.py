import sqlalchemy as sa
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = sa.Column(sa.Integer, primary_key=True, index=True)
    full_name = sa.Column(sa.String(100), nullable=False)
    email = sa.Column(sa.String(120), unique=True, nullable=False, index=True)
    username = sa.Column(sa.String(50), unique=True, nullable=False, index=True)
    hashed_password = sa.Column(sa.String(255), nullable=True)
    phone = sa.Column(sa.String(20), nullable=True)
    age = sa.Column(sa.Integer, nullable=True)
    gender = sa.Column(sa.String(10), nullable=True)
    is_active = sa.Column(sa.Boolean, default=True)
    face_encoding = sa.Column(sa.Text, nullable=True)
    created_at = sa.Column(sa.DateTime, server_default=sa.func.now())
    updated_at = sa.Column(sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now())
