from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.errors import forbidden, unauthorized
from app.models import User
from app.schemas import LoginRequest, TokenResponse, UserOut
from app.security import create_access_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.scalar(select(User).where(func.lower(User.email) == body.email.lower()))
    # Same error for unknown email and wrong password: do not reveal which accounts exist.
    if user is None or not verify_password(body.password, user.password_hash):
        raise unauthorized("invalid_credentials", "E-posta veya parola hatalı.")
    if not user.is_active:
        raise forbidden("user_inactive", "Hesabınız pasif durumda. İK ile iletişime geçin.")
    return TokenResponse(
        access_token=create_access_token(user.id), user=UserOut.model_validate(user)
    )


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> User:
    return user
