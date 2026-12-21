
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy import or_
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.security.rate_limiter import limiter
from app.database import get_db
from app.models.user import User
from app.schemas.auth import UserRegister, UserResponse, UserLogin
from app.security.password import (
    hash_password,
    verify_and_update_password
)
from app.security.token import create_access_token

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

BEARER_SCHEME = "bearer"


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
@limiter.limit("5/hour")
def register_user(
    request: Request,
    user_data: UserRegister,
    db: Session = Depends(get_db)
):
    # Check whether the username already exists
    existing_username = db.query(User).filter(
        User.username == user_data.username
    ).first()

    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists"
        )

    # Check whether the email already exists
    existing_email = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already exists"
        )

    # Hash the password
    hashed_password = hash_password(user_data.password)

    # Create a new user
    new_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed_password
    )

    # Save the user in PostgreSQL
    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email already exists"
        )

    return new_user

@router.post("/login")
@limiter.limit("5/minute")
def login_user(
    request: Request,
    user_data: UserLogin,
    db: Session = Depends(get_db)
):
    # Find user by username or email
    user = db.query(User).filter(
        or_(
            User.username == user_data.username_or_email,
            User.email == user_data.username_or_email
        )
    ).first()

    # Check whether the user exists
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password"
        )

    # Verify password and check whether the hash needs updating
    is_valid, updated_hash = verify_and_update_password(
        user_data.password,
        user.hashed_password
    )

    # Reject invalid passwords
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password"
        )

    # Update the password hash if necessary
    if updated_hash:
        try:
            user.hashed_password = updated_hash
            db.commit()

        except SQLAlchemyError:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to complete login. Please try again."
            )

    # Check whether the account is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive"
        )

    # Generate JWT access token
    access_token = create_access_token(
        data={"sub": str(user.id)}
    )

    return {
        "access_token": access_token,
        "token_type": BEARER_SCHEME
    }