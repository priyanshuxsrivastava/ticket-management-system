"""Business logic for authentication operations."""

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.user import User, UserRole
from app.schemas.user import UserRegister, UserLogin, UserResponse, TokenResponse
from app.utils.security import hash_password, verify_password, create_access_token
from app.utils.logger import get_logger

logger = get_logger(__name__)


def register_user(db: Session, payload: UserRegister) -> UserResponse:
    """Register a new user after checking for duplicates."""
    # Check duplicate username
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already registered",
        )

    # Check duplicate email
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = User(
        username=payload.username,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role=UserRole(payload.role) if payload.role else UserRole.USER,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    logger.info("User registered: %s (role=%s)", user.username, user.role.value)
    return UserResponse.model_validate(user)


def login_user(db: Session, payload: UserLogin) -> TokenResponse:
    """Authenticate user and return a JWT token."""
    user = db.query(User).filter(User.username == payload.username).first()

    if not user or not verify_password(payload.password, user.hashed_password):
        logger.warning("Failed login attempt for username: %s", payload.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    access_token = create_access_token(
        data={"sub": str(user.id), "role": user.role.value}
    )

    logger.info("User logged in: %s", user.username)
    return TokenResponse(
        access_token=access_token,
        user=UserResponse.model_validate(user),
    )