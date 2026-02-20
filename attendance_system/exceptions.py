"""
Custom exception handler for consistent API error responses.
"""

from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.exceptions import ValidationError as DRFValidationError
import logging

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Custom exception handler that provides consistent error response format.
    
    Response format:
    {
        "success": false,
        "error": {
            "code": "ERROR_CODE",
            "message": "Human readable message",
            "details": {} or []  # Optional additional details
        }
    }
    """
    # Convert Django ValidationError to DRF ValidationError
    if isinstance(exc, DjangoValidationError):
        exc = DRFValidationError(detail=exc.messages)
    
    # Call REST framework's default exception handler first
    response = exception_handler(exc, context)
    
    if response is not None:
        # Log the error
        logger.error(
            f"API Error: {exc.__class__.__name__} - {str(exc)}",
            extra={
                'status_code': response.status_code,
                'view': context.get('view').__class__.__name__ if context.get('view') else None,
            }
        )
        
        # Format the error response
        error_response = {
            'success': False,
            'error': {
                'code': get_error_code(exc, response.status_code),
                'message': get_error_message(exc, response.status_code),
                'details': response.data if isinstance(response.data, (dict, list)) else {'detail': response.data}
            }
        }
        
        response.data = error_response
    
    return response


def get_error_code(exc, status_code):
    """Get a standardized error code based on the exception type."""
    error_codes = {
        400: 'BAD_REQUEST',
        401: 'UNAUTHORIZED',
        403: 'FORBIDDEN',
        404: 'NOT_FOUND',
        405: 'METHOD_NOT_ALLOWED',
        409: 'CONFLICT',
        429: 'RATE_LIMIT_EXCEEDED',
        500: 'INTERNAL_SERVER_ERROR',
    }
    
    if hasattr(exc, 'default_code'):
        return exc.default_code.upper()
    
    return error_codes.get(status_code, 'ERROR')


def get_error_message(exc, status_code):
    """Get a human-readable error message."""
    default_messages = {
        400: 'The request was invalid or cannot be served.',
        401: 'Authentication credentials were not provided or are invalid.',
        403: 'You do not have permission to perform this action.',
        404: 'The requested resource was not found.',
        405: 'The HTTP method is not allowed for this endpoint.',
        409: 'The request conflicts with the current state of the resource.',
        429: 'Too many requests. Please try again later.',
        500: 'An internal server error occurred.',
    }
    
    if hasattr(exc, 'detail'):
        if isinstance(exc.detail, str):
            return exc.detail
        elif isinstance(exc.detail, list) and exc.detail:
            return str(exc.detail[0])
    
    return default_messages.get(status_code, 'An error occurred.')
