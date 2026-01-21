# config/urls.py
# Minimal URLs for initial setup

from django.contrib import admin
from django.urls import path
from django.http import JsonResponse

def health_check(request):
    return JsonResponse({
        'status': 'healthy',
        'message': 'CNX Reimbursement Backend is running!'
    })

def dashboard_stats(request):
    return JsonResponse({
        'total_batches': 0,
        'pending_approval': 0,
        'approved_records': 0,
        'total_amount_approved': 0,
        'total_amount_paid': 0
    })

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', health_check, name='health'),
    path('api/reimbursements/dashboard/stats/', dashboard_stats, name='dashboard_stats'),
]