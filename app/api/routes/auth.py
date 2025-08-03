from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, get_password_hash, verify_password
from app.db.database import get_db
from app.models.points import PointsPurpose, PointsUsage
from app.models.user import User, UserRole
from app.schemas.token import Token
from app.schemas.user import UserCreate

router = APIRouter()


@router.post("/register", response_model=Token)
def register(
    user_in: UserCreate,
    db: Session = Depends(get_db)
) -> Any:
    """
    Register a new user.
    """
    # Check if user with this email already exists
    user = db.query(User).filter(User.email == user_in.email).first()
    if user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email already exists."
        )
    
    # Check if user with this username already exists
    user = db.query(User).filter(User.username == user_in.username).first()
    if user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this username already exists."
        )
    
    # Create new user
    db_user = User(
        username=user_in.username,
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
        role=UserRole.MEMBER,
        points=settings.DEFAULT_POINTS,
        created_at=datetime.utcnow(),
        last_login=datetime.utcnow()
    )
    db.add(db_user)
    db.flush()  # Flush to get the user ID
    
    # Create points transaction for registration
    points_transaction = PointsUsage(
        user_id=db_user.id,
        purpose=PointsPurpose.REGISTRATION,
        credited=settings.DEFAULT_POINTS,
        debited=0,
        balance=settings.DEFAULT_POINTS,
        description="Initial points for registration"
    )
    db.add(points_transaction)
    db.commit()
    db.refresh(db_user)
    
    # Create access token
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=db_user.id, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
) -> Any:
    """
    OAuth2 compatible token login, get an access token for future requests.
    """
    # Try to find user by username
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user:
        # Try to find user by email
        user = db.query(User).filter(User.email == form_data.username).first()
    
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Update last login time
    user.last_login = datetime.utcnow()
    db.commit()
    
    # Create access token
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=user.id, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/logout")
def logout() -> Any:
    """
    Logout endpoint (stub).
    In a real implementation, this would add the token to a blacklist.
    """
    return {"message": "Successfully logged out"}


@router.post("/forgot-password")
def forgot_password(email: str) -> Any:
    """
    Password recovery endpoint (stub).
    In a real implementation, this would send a password reset email.
    """
    return {"message": "If this email exists in our system, a password reset link has been sent."}


@router.post("/reset-password")
def reset_password(token: str, new_password: str) -> Any:
    """
    Reset password endpoint (stub).
    In a real implementation, this would verify the token and update the password.
    """
    return {"message": "Password has been reset successfully."}