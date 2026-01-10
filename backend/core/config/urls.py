"""
config/urls.py
Main URL configuration
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.reimbursements.views import (
    UploadBatchViewSet,
    ReimbursementRecordViewSet,
    DashboardViewSet,
    ExportJobViewSet,
    ValidationRuleViewSet,
)

# Create router for ViewSets
router = DefaultRouter()
router.register(r'batches', UploadBatchViewSet, basename='batch')
router.register(r'records', ReimbursementRecordViewSet, basename='record')
router.register(r'dashboard', DashboardViewSet, basename='dashboard')
router.register(r'export', ExportJobViewSet, basename='export')
router.register(r'validation-rules', ValidationRuleViewSet, basename='validation-rule')

urlpatterns = [
    # Admin
    path('admin/', admin.site.admin_view),

    # Authentication
    path('api/auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # API endpoints
    path('api/reimbursements/', include(router.urls)),

    # Health check
    path('api/health/', include('apps.reimbursements.urls.health')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
