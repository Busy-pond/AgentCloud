from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

try:
    from apps.backend.core.dependencies import get_current_user
    from apps.backend.core.security import create_access_token, hash_password, verify_password
    from apps.backend.db.session import get_db
    from apps.backend.models.user import User
    from apps.backend.schemas.auth import (
        TokenResponse,
        UserLoginRequest,
        UserRegisterRequest,
        UserResponse,
    )
except ModuleNotFoundError as err:
    if err.name and (err.name.startswith("apps") or err.name in ("core", "db", "models", "schemas")):
        from core.dependencies import get_current_user
        from core.security import create_access_token, hash_password, verify_password
        from db.session import get_db
        from models.user import User
        from schemas.auth import (
            TokenResponse,
            UserLoginRequest,
            UserRegisterRequest,
            UserResponse,
        )
    else:
        raise

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
async def register(
    user_in: UserRegisterRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """
    Register a new user account.

    - Validates email and username uniqueness (returns 409 Conflict if duplicate)
    - Hashes password with bcrypt
    - Persists user to database using AsyncSession
    - Returns safe user representation (no passwords or credentials exposed)
    """
    # Check whether email already exists
    existing_email = await db.execute(
        select(User).where(User.email == user_in.email)
    )
    if existing_email.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists",
        )

    # Check whether username already exists
    existing_username = await db.execute(
        select(User).where(User.username == user_in.username)
    )
    if existing_username.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this username already exists",
        )

    # Hash the password and create a User model instance
    hashed_password = hash_password(user_in.password)
    new_user = User(
        email=str(user_in.email),
        username=user_in.username,
        hashed_password=hashed_password,
    )

    db.add(new_user)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email or username already exists",
        )

    await db.refresh(new_user)

    return new_user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate and receive access token",
)
async def login(
    credentials: UserLoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    """
    Authenticate user credentials and issue a JWT access token.

    - Looks up user by email
    - Verifies password with bcrypt
    - Rejects invalid credentials with HTTP 401 Unauthorized
    - Rejects inactive users with HTTP 403 Forbidden
    - Issues JWT with user UUID in 'sub' claim
    - Returns token payload {"access_token": "...", "token_type": "bearer"}
    """
    result = await db.execute(
        select(User).where(User.email == credentials.email)
    )
    user = result.scalar_one_or_none()

    if (
        user is None
        or not user.hashed_password
        or not verify_password(credentials.password, user.hashed_password)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    access_token = create_access_token(subject=str(user.id))
    return TokenResponse(access_token=access_token, token_type="bearer")


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current authenticated user profile",
)
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """
    Retrieve profile details of the currently authenticated user.

    - Protected using get_current_user dependency
    - Returns safe user representation (no hashed_password exposed)
    """
    return current_user
