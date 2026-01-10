"""
apps/reimbursements/middleware.py
Custom middleware for request tracking and performance monitoring
"""
import time
import logging
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(MiddlewareMixin):
    """Log all requests with timing information"""

    def process_request(self, request):
        request.start_time = time.time()
        return None

    def process_response(self, request, response):
        if hasattr(request, 'start_time'):
            duration = time.time() - request.start_time

            logger.info(
                f"{request.method} {request.path}",
                extra={
                    'method': request.method,
                    'path': request.path,
                    'status_code': response.status_code,
                    'duration': f"{duration:.3f}s",
                    'user': request.user.username if request.user.is_authenticated else 'anonymous'
                }
            )

        return response
