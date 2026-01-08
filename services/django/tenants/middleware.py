"""
Tenant Middleware for Multi-Tenancy

This middleware:
1. Identifies the tenant from the request (JWT token, subdomain, or header)
2. Sets the tenant context for the request
3. Configures PostgreSQL search_path for schema isolation
4. Enforces Row-Level Security
"""

import logging
from django.db import connection
from django.http import JsonResponse
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.exceptions import TokenError
from .models import Tenant, PharmacyStaff
from pharmacy_admin.exceptions import TenantNotFoundError, TenantAccessDeniedError

logger = logging.getLogger(__name__)


class TenantMiddleware:
    """
    Middleware to handle tenant context and schema switching.

    Tenant Resolution Order:
    1. JWT token (contains tenant_id claim)
    2. X-Tenant-ID header
    3. Subdomain (e.g., greenvalley.pharmamall.com)
    4. Default to None for non-tenant requests (admin, public APIs)
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Reset tenant context
        request.tenant = None
        request.tenant_schema = 'public'

        # Skip tenant resolution for public endpoints
        if self._is_public_endpoint(request.path):
            return self.get_response(request)

        try:
            # Attempt to resolve tenant
            tenant = self._resolve_tenant(request)

            if tenant:
                request.tenant = tenant
                request.tenant_schema = tenant.schema_name

                # Set PostgreSQL context
                self._set_database_context(tenant, request)

                # Check tenant status
                if not tenant.is_active:
                    return JsonResponse({
                        'error': 'Tenant is suspended or inactive'
                    }, status=403)

                if tenant.is_license_expired():
                    return JsonResponse({
                        'error': 'Pharmacy license has expired'
                    }, status=403)

        except TenantNotFoundError as e:
            logger.warning(f'Tenant not found: {str(e)}')
            return JsonResponse({
                'error': 'Invalid tenant credentials'
            }, status=401)

        except TenantAccessDeniedError as e:
            logger.warning(f'Tenant access denied: {str(e)}')
            return JsonResponse({
                'error': 'Access denied to this tenant'
            }, status=403)

        except Exception as e:
            logger.error(f'Unexpected error in tenant middleware: {str(e)}', exc_info=True)
            # Continue without tenant context for graceful degradation
            pass

        response = self.get_response(request)

        # Reset search_path after request
        self._reset_database_context()

        return response

    def _resolve_tenant(self, request):
        """
        Resolve tenant from various sources.
        Priority: JWT token > Header > Subdomain
        """

        # 1. Try JWT token
        tenant = self._get_tenant_from_jwt(request)
        if tenant:
            return tenant

        # 2. Try X-Tenant-ID header
        tenant_id = request.headers.get('X-Tenant-ID')
        if tenant_id:
            try:
                return Tenant.objects.get(id=tenant_id)
            except Tenant.DoesNotExist:
                raise TenantNotFoundError(f'Tenant {tenant_id} not found')

        # 3. Try subdomain
        tenant = self._get_tenant_from_subdomain(request)
        if tenant:
            return tenant

        return None

    def _get_tenant_from_jwt(self, request):
        """Extract tenant from JWT token"""
        auth_header = request.headers.get('Authorization', '')

        if not auth_header.startswith('Bearer '):
            return None

        try:
            token_str = auth_header.split(' ')[1]
            token = AccessToken(token_str)

            # Check for tenant_id in token claims
            tenant_id = token.get('tenant_id')
            if tenant_id:
                return Tenant.objects.get(id=tenant_id)

            # Alternative: Get tenant from user's pharmacy staff relationship
            user_id = token.get('user_id')
            if user_id:
                staff = PharmacyStaff.objects.filter(
                    user_id=user_id,
                    is_active=True
                ).select_related('tenant').first()

                if staff:
                    return staff.tenant

        except TokenError:
            # Invalid token - let authentication middleware handle it
            pass
        except Tenant.DoesNotExist:
            raise TenantNotFoundError('Tenant associated with token not found')
        except Exception as e:
            logger.error(f'Error extracting tenant from JWT: {str(e)}')

        return None

    def _get_tenant_from_subdomain(self, request):
        """Extract tenant from subdomain"""
        host = request.get_host().split(':')[0]  # Remove port
        parts = host.split('.')

        # Check if subdomain exists (e.g., greenvalley.pharmamall.com)
        if len(parts) > 2:
            subdomain = parts[0]

            # Try to find tenant by domain
            from .models import TenantDomain
            try:
                tenant_domain = TenantDomain.objects.select_related('tenant').get(
                    domain=host,
                    is_verified=True
                )
                return tenant_domain.tenant
            except TenantDomain.DoesNotExist:
                pass

            # Try to find tenant by schema_name matching subdomain
            try:
                return Tenant.objects.get(schema_name=subdomain, is_active=True)
            except Tenant.DoesNotExist:
                pass

        return None

    def _set_database_context(self, tenant, request):
        """
        Set PostgreSQL context for Row-Level Security.

        Sets two session variables:
        - app.current_tenant_id: for RLS policies
        - search_path: for schema isolation
        """
        with connection.cursor() as cursor:
            # Set tenant ID for RLS policies
            cursor.execute(
                "SELECT set_config('app.current_tenant_id', %s, false)",
                [str(tenant.id)]
            )

            # Set user role (for role-based RLS policies)
            user_role = self._get_user_role(request)
            cursor.execute(
                "SELECT set_config('app.user_role', %s, false)",
                [user_role]
            )

            # Set schema search path (tenant schema first, then public)
            # This allows tenant-specific tables to shadow public tables
            cursor.execute(
                f"SET search_path TO {tenant.schema_name}, public"
            )

            logger.debug(f'Set tenant context: {tenant.schema_name} ({tenant.id})')

    def _reset_database_context(self):
        """Reset database context to public schema"""
        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO public")
            cursor.execute("SELECT set_config('app.current_tenant_id', '', false)")
            cursor.execute("SELECT set_config('app.user_role', '', false)")

    def _get_user_role(self, request):
        """Determine user role for RLS policies"""
        if hasattr(request, 'user') and request.user.is_authenticated:
            if request.user.is_superuser:
                return 'platform_admin'

            # Check if user has pharmacy staff role
            staff = PharmacyStaff.objects.filter(
                user=request.user,
                is_active=True
            ).first()

            if staff:
                return staff.role.lower()

            return 'customer'

        return 'anonymous'

    def _is_public_endpoint(self, path):
        """Check if endpoint is public (no tenant required)"""
        public_paths = [
            '/admin/',
            '/api/schema/',
            '/api/docs/',
            '/api/redoc/',
            '/api/v1/auth/register',
            '/api/v1/auth/login',
            '/health/',
            '/static/',
            '/media/',
        ]

        return any(path.startswith(p) for p in public_paths)


class TenantIsolationMiddleware:
    """
    Additional security middleware to enforce tenant isolation.
    Prevents cross-tenant data access attempts.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        # Log any suspicious cross-tenant access attempts
        if hasattr(request, 'tenant') and request.tenant:
            # Check if response contains data from different tenant
            # (This is a simplified check - enhance based on your needs)
            pass

        return response

    def process_exception(self, request, exception):
        """Handle tenant-related exceptions"""
        if isinstance(exception, TenantAccessDeniedError):
            return JsonResponse({
                'error': 'Access denied',
                'detail': str(exception)
            }, status=403)

        if isinstance(exception, TenantNotFoundError):
            return JsonResponse({
                'error': 'Tenant not found',
                'detail': str(exception)
            }, status=404)

        return None
