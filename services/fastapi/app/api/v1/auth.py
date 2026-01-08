"""
Authentication API Routes
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
from jose import jwt
from passlib.context import CryptContext

from ...database import get_db
from ...config import settings
from ...models import User, Customer
from ...schemas import Token, UserLogin, UserRegister, SuccessResponse

router = APIRouter()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def create_access_token(user_id: int, tenant_id: str = None) -> str:
    """Create JWT access token"""
    expires = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRATION_MINUTES)

    payload = {
        "user_id": user_id,
        "exp": expires,
        "iat": datetime.utcnow(),
    }

    if tenant_id:
        payload["tenant_id"] = tenant_id

    token = jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )

    return token


@router.post("/register", response_model=SuccessResponse)
async def register(
    user_data: UserRegister,
    db: AsyncSession = Depends(get_db)
):
    """
    Register new customer account.

    Creates both User and Customer records.
    """
    # Check if username exists
    result = await db.execute(
        select(User).where(User.username == user_data.username)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists"
        )

    # Check if email exists
    result = await db.execute(
        select(User).where(User.email == user_data.email)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Create user
    hashed_password = pwd_context.hash(user_data.password)
    user = User(
        username=user_data.username,
        email=user_data.email,
        first_name=user_data.first_name,
        last_name=user_data.last_name,
        password=hashed_password,
        is_active=True,
    )
    db.add(user)
    await db.flush()

    # Create customer profile
    customer = Customer(
        user_id=user.id,
        phone_number=user_data.phone_number,
        phone_verified=False,
        marketing_consent=False,
        data_processing_consent=True,
    )
    db.add(customer)
    await db.commit()

    return SuccessResponse(
        message="Registration successful",
        data={"user_id": user.id}
    )


@router.post("/login", response_model=Token)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """
    User login endpoint.

    Returns JWT access token.
    """
    # Find user
    result = await db.execute(
        select(User).where(User.username == credentials.username)
    )
    user = result.scalar_one_or_none()

    if not user or not pwd_context.verify(credentials.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled"
        )

    # Update last login
    user.last_login = datetime.utcnow()
    await db.commit()

    # Create token
    access_token = create_access_token(user.id)

    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.JWT_EXPIRATION_MINUTES * 60,
        user_id=user.id,
    )


@router.post("/logout")
async def logout():
    """
    User logout endpoint.

    In JWT-based auth, logout is handled client-side by removing the token.
    This endpoint is provided for consistency.
    """
    return SuccessResponse(message="Logged out successfully")
