"""
config/celery.py
Celery configuration for the project
"""
import os
from celery import Celery
from celery.signals import task_failure, task_success

# Set default Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.base')

app = Celery('reimbursement_system')

# Load config from Django settings
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks from all registered Django apps
app.autodiscover_tasks()

# Configure task queues
app.conf.task_routes = {
    'apps.reimbursements.tasks.process_uploaded_file': {'queue': 'file_processing'},
    'apps.reimbursements.tasks.validate_batch_records': {'queue': 'validation'},
    'apps.reimbursements.tasks.export_records': {'queue': 'exports'},
    'apps.reimbursements.tasks.retry_failed_tasks': {'queue': 'default'},
    'apps.reimbursements.tasks.cleanup_old_files': {'queue': 'default'},
}

# Configure task priorities
app.conf.task_default_priority = 5
app.conf.task_priority_steps = [1, 3, 5, 7, 9]


@task_failure.connect
def task_failure_handler(sender=None, task_id=None, exception=None, args=None, kwargs=None, traceback=None, einfo=None, **kw):
    """Handle task failures"""
    print(f"Task {task_id} failed: {exception}")
    # Add custom failure handling (e.g., send notification)


@task_success.connect
def task_success_handler(sender=None, result=None, **kwargs):
    """Handle task success"""
    print(f"Task completed successfully")
    # Add custom success handling


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Debug task for testing"""
    print(f'Request: {self.request!r}')

