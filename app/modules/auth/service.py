from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.auth.models import User


class EmailAlreadyExistsError(Exception):
    """Email đã được đăng ký."""


class InvalidCredentialsError(Exception):
    """Email hoặc mật khẩu không đúng."""


class AuthService:
    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings

    def register_user(self, email: str, password: str) -> User:
        normalized = email.strip().lower()
        existing = self.db.scalar(select(User).where(User.email == normalized))
        if existing is not None:
            raise EmailAlreadyExistsError("Email đã tồn tại trong hệ thống.")

        user = User(
            email=normalized,
            hashed_password=hash_password(password),
            role="user",  # khóa cứng role mặc định, không nhận từ client
        )
        try:
            self.db.add(user)
            self.db.commit()
            self.db.refresh(user)
        except IntegrityError as exc:
            self.db.rollback()
            raise EmailAlreadyExistsError("Email đã tồn tại trong hệ thống.") from exc
        return user

    def authenticate_user(self, email: str, password: str) -> tuple[User, str, int]:
        normalized = email.strip().lower()
        user = self.db.scalar(select(User).where(User.email == normalized))
        if user is None or not verify_password(password, user.hashed_password):
            raise InvalidCredentialsError("Email hoặc mật khẩu không đúng.")

        token, expires_in = create_access_token(user.id, user.role, self.settings)
        return user, token, expires_in