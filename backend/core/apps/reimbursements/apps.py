"""
apps/reimbursements/apps.py
App configuration
"""
from django.apps import AppConfig


class ReimbursementsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.reimbursements'

    def ready(self):
        # Import signals
        import apps.reimbursements.signals
