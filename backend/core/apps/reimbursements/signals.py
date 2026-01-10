"""
apps/reimbursements/signals.py
Django signals for automated actions
"""
from django.db.models.signals import post_save, pre_delete
from django.dispatch import receiver
from django.core.cache import cache
import logging

from .models import UploadBatch, ReimbursementRecord

logger = logging.getLogger(__name__)


@receiver(post_save, sender=ReimbursementRecord)
def invalidate_batch_cache(sender, instance, **kwargs):
    """Invalidate batch cache when a record is updated"""
    cache_key = f'batch_stats_{instance.batch_id}'
    cache.delete(cache_key)
    logger.debug(f'Invalidated cache for batch {instance.batch_id}')


@receiver(post_save, sender=ReimbursementRecord)
def update_batch_on_approval(sender, instance, created, **kwargs):
    """Update batch statistics when a record is approved"""
    if not created and instance.status == ReimbursementRecord.Status.APPROVED:
        # Could trigger notifications or other actions here
        logger.info(f'Record {instance.id} approved by {instance.approved_by}')


@receiver(pre_delete, sender=UploadBatch)
def cleanup_batch_files(sender, instance, **kwargs):
    """Clean up files when batch is deleted"""
    import os
    from django.core.files.storage import default_storage

    if instance.file_path and default_storage.exists(instance.file_path):
        default_storage.delete(instance.file_path)
        logger.info(f'Deleted file for batch {instance.id}: {instance.file_path}')
