"""
apps/reimbursements/utils.py
Utility functions and custom exception handler
"""
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Custom exception handler for DRF that provides consistent error responses
    """
    # Call REST framework's default exception handler first
    response = exception_handler(exc, context)

    # Log the exception
    logger.error(
        f"Exception: {exc}",
        exc_info=True,
        extra={
            'view': context.get('view'),
            'request': context.get('request')
        }
    )

    if response is not None:
        # Customize error response format
        custom_response_data = {
            'error': True,
            'message': str(exc),
            'status_code': response.status_code,
        }

        # Add field-specific errors if available
        if hasattr(response, 'data') and isinstance(response.data, dict):
            if 'detail' in response.data:
                custom_response_data['detail'] = response.data['detail']
            else:
                custom_response_data['errors'] = response.data

        response.data = custom_response_data

    return response