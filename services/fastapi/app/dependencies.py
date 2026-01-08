"""
FastAPI Dependencies

Critical file for:
- JWT authentication
- Tenant resolution
- Permission checking
- Database session management
"""

from typing import Optional
from fastapi import Depends, HTTPException, Header, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from jose import jwt, JWTError
import logging

from .database import get_db
from .config import settings
from .models import Tenant, User, PharmacyStaff

logger = logging.getLogger(__name__)

# HTTP Bearer token scheme
security = HTTPBearer()


class AuthenticationError(HTTPException):
    """Custom authentication error"""
    def __init__(self, detail: str = "Could not validate credentials"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"},
        )


class PermissionDeniedError(HTTPException):
    """Custom permission denied error"""
    def __init__(self, detail: str = "Permission denied"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail,
        )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Extract and validate JWT token, return current user.

    Raises:
        AuthenticationError: If token is invalid or user not found
    """
    token = credentials.credentials

    try:
        # Decode JWT token
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )

        user_id: str = payload.get("user_id")
        if user_id is None:
            raise AuthenticationError("Invalid token: missing user_id")

    except JWTError as e:
        logger.warning(f"JWT validation failed: {str(e)}")
        raise AuthenticationError("Invalid token")

    # Fetch user from database
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if user is None:
        raise AuthenticationError("User not found")

    if not user.is_active:
        raise AuthenticationError("User account is disabled")

    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """
    Get current active user.
    Alias for get_current_user with explicit active check.
    """
    return current_user


async def get_current_tenant(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
    x_tenant_id: Optional[str] = Header(None),
) -> Optional[Tenant]:
    """
    Resolve tenant from multiple sources:
    1. JWT token (tenant_id claim)
    2. X-Tenant-ID header
    3. User's pharmacy staff relationship

    Returns:
        Tenant or None if no tenant context
    """
    token = credentials.credentials
    tenant = None

    try:
        # 1. Try JWT token
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )

        tenant_id = payload.get("tenant_id")
        if tenant_id:
            result = await db.execute(
                select(Tenant).where(Tenant.id == tenant_id)
            )
            tenant = result.scalar_one_or_none()
            if tenant:
                return tenant

        # 2. Try X-Tenant-ID header
        if x_tenant_id:
            result = await db.execute(
                select(Tenant).where(Tenant.id == x_tenant_id)
            )
            tenant = result.scalar_one_or_none()
            if tenant:
                return tenant

        # 3. Try user's pharmacy staff relationship
        user_id = payload.get("user_id")
        if user_id:
            result = await db.execute(
                select(PharmacyStaff)
                .where(PharmacyStaff.user_id == user_id)
                .where(PharmacyStaff.is_active == True)
            )
            staff = result.scalar_one_or_none()
            if staff:
                # Load tenant relationship
                await db.refresh(staff, ["tenant"])
                return staff.tenant

    except JWTError:
        pass
    except Exception as e:
        logger.error(f"Error resolving tenant: {str(e)}", exc_info=True)

    return None


async def require_tenant(
    tenant: Optional[Tenant] = Depends(get_current_tenant),
) -> Tenant:
    """
    Dependency that ensures tenant context exists.
    Raises 403 if no tenant can be resolved.
    """
    if tenant is None:
        raise PermissionDeniedError("Tenant context required for this operation")

    if not tenant.is_active:
        raise PermissionDeniedError("Tenant is suspended or inactive")

    return tenant


async def get_current_staff(
    current_user: User = Depends(get_current_user),
    tenant: Tenant = Depends(require_tenant),
    db: AsyncSession = Depends(get_db),
) -> PharmacyStaff:
    """
    Get current user's pharmacy staff record for the current tenant.

    Raises:
        PermissionDeniedError: If user is not staff member of this tenant
    """
    result = await db.execute(
        select(PharmacyStaff)
        .where(PharmacyStaff.user_id == current_user.id)
        .where(PharmacyStaff.tenant_id == tenant.id)
        .where(PharmacyStaff.is_active == True)
    )
    staff = result.scalar_one_or_none()

    if staff is None:
        raise PermissionDeniedError(
            "User is not a staff member of this pharmacy"
        )

    return staff


class RequireRole:
    """
    Dependency class to check if user has required role.

    Usage:
        @app.get("/pharmacist-only")
        async def endpoint(
            staff: PharmacyStaff = Depends(RequireRole("PHARMACIST"))
        ):
            ...
    """

    def __init__(self, *allowed_roles: str):
        self.allowed_roles = allowed_roles

    async def __call__(
        self,
        staff: PharmacyStaff = Depends(get_current_staff),
    ) -> PharmacyStaff:
        if staff.role not in self.allowed_roles:
            raise PermissionDeniedError(
                f"This operation requires one of these roles: {', '.join(self.allowed_roles)}"
            )
        return staff


class RequirePermission:
    """
    Dependency class to check if user has required permission.

    Usage:
        @app.post("/prescriptions/verify")
        async def verify_prescription(
            staff: PharmacyStaff = Depends(RequirePermission("can_approve_prescriptions"))
        ):
            ...
    """

    def __init__(self, permission: str):
        self.permission = permission

    async def __call__(
        self,
        staff: PharmacyStaff = Depends(get_current_staff),
    ) -> PharmacyStaff:
        if not getattr(staff, self.permission, False):
            raise PermissionDeniedError(
                f"This operation requires '{self.permission}' permission"
            )
        return staff


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """
    Get current user if authenticated, None otherwise.
    Useful for endpoints that work for both authenticated and anonymous users.
    """
    if credentials is None:
        return None

    try:
        return await get_current_user(credentials, db)
    except AuthenticationError:
        return None


# Convenience dependencies
require_pharmacist = RequireRole("PHARMACIST")
require_manager = RequireRole("MANAGER", "PHARMACIST")
require_staff = RequireRole("PHARMACIST", "MANAGER", "PHARMACY_TECHNICIAN", "CASHIER")

require_prescription_approval = RequirePermission("can_approve_prescriptions")
require_inventory_management = RequirePermission("can_manage_inventory")
require_staff_management = RequirePermission("can_manage_staff")
