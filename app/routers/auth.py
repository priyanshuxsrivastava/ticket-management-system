"""Authentication routes — register and login."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.user import UserRegister, UserLogin, UserResponse, TokenResponse
from app.services.auth_service import register_user, login_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    """
    Register a new user account.

    - **username**: unique, alphanumeric + underscores, 3-50 chars
    - **email**: valid email address
    - **password**: min 8 chars, must include upper, lower, digit
    - **role**: `user` (default) or `admin`
    """
    return register_user(db, payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and receive a JWT token",
)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    """Authenticate with username and password. Returns a JWT bearer token."""
    return login_user(db, payload)