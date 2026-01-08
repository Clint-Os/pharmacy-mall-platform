"""
Custom exception handlers for pharmacy_admin project.
"""
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Custom exception handler that provides consistent error responses.
    """
    # Call REST framework's default exception handler first
    response = exception_handler(exc, context)

    if response is not None:
        # Customize the response data
        custom_response_data = {
            'error': {
                'message': str(exc),
                'detail': response.data,
                'status_code': response.status_code,
            }
        }
        response.data = custom_response_data

    else:
        # Handle unhandled exceptions
        logger.error(f'Unhandled exception: {exc}', exc_info=True)
        return Response(
            {
                'error': {
                    'message': 'An unexpected error occurred',
                    'detail': str(exc),
                    'status_code': status.HTTP_500_INTERNAL_SERVER_ERROR,
                }
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    return response


class TenantNotFoundError(Exception):
    """Raised when tenant cannot be identified from request"""
    pass


class TenantAccessDeniedError(Exception):
    """Raised when user tries to access data from different tenant"""
    pass


class LicenseVerificationError(Exception):
    """Raised when pharmacy license verification fails"""
    pass


class PrescriptionVerificationError(Exception):
    """Raised when prescription verification fails"""
    pass


class InventorySyncError(Exception):
    """Raised when offline inventory sync encounters conflicts"""
    pass
