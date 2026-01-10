
"""
apps/reimbursements/urls/health.py
Health check endpoints
"""
from django.urls import path
from apps.reimbursements.views.health import health_check, database_check, redis_check

urlpatterns = [
    path('', health_check, name='health_check'),
    path('database/', database_check, name='database_check'),
    path('redis/', redis_check, name='redis_check'),
]
