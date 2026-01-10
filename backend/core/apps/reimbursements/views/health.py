
"""
apps/reimbursements/views/health.py
Health check views
"""
from django.http import JsonResponse
from django.db import connection
from django.core.cache import cache
from django.utils import timezone


def health_check(request):
    """General health check"""
    return JsonResponse({
        'status': 'healthy',
        'timestamp': timezone.now().isoformat(),
        'service': 'reimbursement-api'
    })


def database_check(request):
    """Database connectivity check"""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return JsonResponse({
            'status': 'healthy',
            'database': 'connected'
        })
    except Exception as e:
        return JsonResponse({
            'status': 'unhealthy',
            'database': 'disconnected',
            'error': str(e)
        }, status=503)


def redis_check(request):
    """Redis connectivity check"""
    try:
        cache.set('health_check', 'ok', 10)
        value = cache.get('health_check')
        if value == 'ok':
            return JsonResponse({
                'status': 'healthy',
                'redis': 'connected'
            })
        else:
            raise Exception('Cache value mismatch')
    except Exception as e:
        return JsonResponse({
            'status': 'unhealthy',
            'redis': 'disconnected',
            'error': str(e)
        }, status=503)