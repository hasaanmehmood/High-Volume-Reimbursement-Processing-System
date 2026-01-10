"""
apps/reimbursements/tasks.py
Celery tasks for async processing with retry strategies
"""
import logging
import requests
from celery import shared_task, Task
from celery.exceptions import Retry
from django.db import transaction
from django.conf import settings
from .models import (
    UploadBatch, ReimbursementRecord, ProcessingTask, ExportJob
)
from .services.file_processor import FileProcessorService
from .services.export_service import ExportService

logger = logging.getLogger(__name__)


class CallbackTask(Task):
    """Base task with error handling and retry logic"""

    autoretry_for = (Exception,)
    retry_kwargs = {'max_retries': 3}
    retry_backoff = True  # Exponential backoff
    retry_backoff_max = 600  # Max 10 minutes
    retry_jitter = True  # Add randomness to avoid thundering herd

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Handle task failure"""
        logger.error(
            f"Task {task_id} failed: {exc}",
            exc_info=True,
            extra={'task_args': args, 'task_kwargs': kwargs}
        )

        # Update processing task if exists
        try:
            task = ProcessingTask.objects.get(task_id=task_id)
            task.status = ProcessingTask.Status.FAILED
            task.error_message = str(exc)
            task.increment_retry()
            task.save()
        except ProcessingTask.DoesNotExist:
            pass

    def on_success(self, retval, task_id, args, kwargs):
        """Handle task success"""
        logger.info(f"Task {task_id} completed successfully")

        try:
            task = ProcessingTask.objects.get(task_id=task_id)
            task.status = ProcessingTask.Status.COMPLETED
            task.result = retval
            task.save()
        except ProcessingTask.DoesNotExist:
            pass


@shared_task(base=CallbackTask, bind=True)
def process_uploaded_file(self, batch_id: str):
    """
    Process uploaded CSV file

    Args:
        batch_id: UUID of the upload batch
    """
    logger.info(f"Processing uploaded file for batch {batch_id}")

    try:
        batch = UploadBatch.objects.select_for_update().get(id=batch_id)

        # Create processing task record
        task, _ = ProcessingTask.objects.get_or_create(
            task_id=self.request.id,
            defaults={
                'task_type': ProcessingTask.TaskType.FILE_UPLOAD,
                'batch': batch,
                'status': ProcessingTask.Status.RUNNING
            }
        )

        # Process file
        processor = FileProcessorService(batch)
        result = processor.process_file(batch.file_path)

        # Trigger validation after successful processing
        validate_batch_records.delay(str(batch_id))

        return result

    except UploadBatch.DoesNotExist:
        logger.error(f"Batch {batch_id} not found")
        raise

    except Exception as e:
        logger.error(f"Error processing file for batch {batch_id}: {str(e)}")
        raise self.retry(exc=e, countdown=60)


@shared_task(base=CallbackTask, bind=True)
def validate_batch_records(self, batch_id: str):
    """
    Validate all records in a batch using validation service

    Args:
        batch_id: UUID of the upload batch
    """
    logger.info(f"Validating records for batch {batch_id}")

    try:
        batch = UploadBatch.objects.get(id=batch_id)

        # Create processing task record
        task, _ = ProcessingTask.objects.get_or_create(
            task_id=self.request.id,
            defaults={
                'task_type': ProcessingTask.TaskType.VALIDATION,
                'batch': batch,
                'status': ProcessingTask.Status.RUNNING
            }
        )

        # Update batch status
        batch.status = UploadBatch.Status.VALIDATING
        batch.save(update_fields=['status'])

        # Get pending records in chunks
        pending_records = batch.records.filter(
            status=ReimbursementRecord.Status.PENDING
        )

        validated_count = 0
        chunk_size = 100

        for i in range(0, pending_records.count(), chunk_size):
            chunk = pending_records[i:i + chunk_size]

            # Call validation service
            validation_results = _call_validation_service(list(chunk))

            # Update records with validation results
            _update_validation_results(chunk, validation_results)

            validated_count += len(chunk)
            logger.info(f"Validated {validated_count} records for batch {batch_id}")

        # Update batch statistics
        _update_batch_statistics(batch)

        return {
            'batch_id': str(batch_id),
            'validated_count': validated_count
        }

    except UploadBatch.DoesNotExist:
        logger.error(f"Batch {batch_id} not found")
        raise

    except Exception as e:
        logger.error(f"Error validating batch {batch_id}: {str(e)}")
        raise self.retry(exc=e, countdown=120)


@shared_task(base=CallbackTask, bind=True)
def export_records(self, export_job_id: str):
    """
    Export records based on filters

    Args:
        export_job_id: UUID of the export job
    """
    logger.info(f"Exporting records for job {export_job_id}")

    try:
        job = ExportJob.objects.select_for_update().get(id=export_job_id)

        # Update job status
        job.status = ExportJob.Status.PROCESSING
        job.save(update_fields=['status'])

        # Export records
        exporter = ExportService(job)
        result = exporter.export()

        # Update job
        job.status = ExportJob.Status.COMPLETED
        job.file_path = result['file_path']
        job.record_count = result['record_count']
        job.save(update_fields=['status', 'file_path', 'record_count'])

        return result

    except ExportJob.DoesNotExist:
        logger.error(f"Export job {export_job_id} not found")
        raise

    except Exception as e:
        logger.error(f"Error exporting records for job {export_job_id}: {str(e)}")

        # Update job status
        try:
            job = ExportJob.objects.get(id=export_job_id)
            job.status = ExportJob.Status.FAILED
            job.error_message = str(e)
            job.save(update_fields=['status', 'error_message'])
        except:
            pass

        raise self.retry(exc=e, countdown=60)


@shared_task(base=CallbackTask)
def retry_failed_tasks():
    """
    Retry failed tasks that haven't exceeded max retries
    Runs periodically via Celery Beat
    """
    logger.info("Checking for failed tasks to retry")

    failed_tasks = ProcessingTask.objects.filter(
        status=ProcessingTask.Status.FAILED
    ).exclude(
        status=ProcessingTask.Status.DEAD_LETTER
    )

    retried_count = 0

    for task in failed_tasks:
        if task.retry_count < task.max_retries:
            logger.info(f"Retrying task {task.task_id} (attempt {task.retry_count + 1})")

            # Dispatch appropriate task based on type
            if task.task_type == ProcessingTask.TaskType.FILE_UPLOAD:
                process_uploaded_file.delay(str(task.batch_id))
            elif task.task_type == ProcessingTask.TaskType.VALIDATION:
                validate_batch_records.delay(str(task.batch_id))
            elif task.task_type == ProcessingTask.TaskType.EXPORT:
                # Find associated export job
                try:
                    export_job = ExportJob.objects.get(
                        created_at=task.created_at,
                        status=ExportJob.Status.FAILED
                    )
                    export_records.delay(str(export_job.id))
                except ExportJob.DoesNotExist:
                    pass

            task.increment_retry()
            retried_count += 1

    logger.info(f"Retried {retried_count} failed tasks")
    return {'retried_count': retried_count}


@shared_task
def cleanup_old_files():
    """
    Clean up old uploaded files and exports
    Runs periodically via Celery Beat
    """
    import os
    from datetime import timedelta
    from django.utils import timezone

    logger.info("Cleaning up old files")

    cutoff_date = timezone.now() - timedelta(days=30)

    # Clean up old batches
    old_batches = UploadBatch.objects.filter(
        created_at__lt=cutoff_date,
        status__in=[UploadBatch.Status.COMPLETED, UploadBatch.Status.FAILED]
    )

    for batch in old_batches:
        if os.path.exists(batch.file_path):
            os.remove(batch.file_path)
            logger.info(f"Deleted file: {batch.file_path}")

    # Clean up old exports
    old_exports = ExportJob.objects.filter(
        created_at__lt=cutoff_date,
        status=ExportJob.Status.COMPLETED
    )

    for export in old_exports:
        if export.file_path and os.path.exists(export.file_path):
            os.remove(export.file_path)
            logger.info(f"Deleted export: {export.file_path}")

    return {
        'cleaned_batches': old_batches.count(),
        'cleaned_exports': old_exports.count()
    }


# Helper functions

def _call_validation_service(records: list) -> dict:
    """Call validation microservice"""
    try:
        # Prepare payload
        payload = {
            'records': [
                {
                    'id': str(record.id),
                    'employee_id': record.employee_id,
                    'department': record.department,
                    'category': record.category,
                    'amount': float(record.amount),
                    'currency': record.currency,
                    'date_of_expense': record.date_of_expense.isoformat(),
                    'receipt_number': record.receipt_number,
                }
                for record in records
            ]
        }

        # Call validation service
        response = requests.post(
            f"{settings.VALIDATION_SERVICE_URL}/api/validate",
            json=payload,
            timeout=30
        )
        response.raise_for_status()

        return response.json()

    except requests.RequestException as e:
        logger.error(f"Error calling validation service: {str(e)}")
        # Return empty results on service failure
        return {'results': []}


@transaction.atomic
def _update_validation_results(records, validation_results: dict):
    """Update records with validation results"""
    results_map = {
        result['record_id']: result
        for result in validation_results.get('results', [])
    }

    for record in records:
        result = results_map.get(str(record.id))

        if result:
            if result['is_valid']:
                record.status = ReimbursementRecord.Status.VALID
                record.validation_errors = []
            else:
                record.status = ReimbursementRecord.Status.INVALID
                record.validation_errors = result.get('errors', [])
        else:
            # No result from validation service - mark as valid by default
            record.status = ReimbursementRecord.Status.VALID

        record.save(update_fields=['status', 'validation_errors'])


def _update_batch_statistics(batch: UploadBatch):
    """Update batch statistics after validation"""
    valid_count = batch.records.filter(status=ReimbursementRecord.Status.VALID).count()
    invalid_count = batch.records.filter(status=ReimbursementRecord.Status.INVALID).count()

    batch.valid_records = valid_count
    batch.invalid_records = invalid_count
    batch.mark_completed()