"""
apps/reimbursements/models.py
Core models for the reimbursement processing system
"""
from django.db import models, transaction
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.utils import timezone
import uuid

User = get_user_model()


class BaseModel(models.Model):
    """Abstract base model with common fields"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class UploadBatch(BaseModel):
    """Represents a batch upload of reimbursement records"""

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        PROCESSING = 'PROCESSING', 'Processing'
        VALIDATING = 'VALIDATING', 'Validating'
        COMPLETED = 'COMPLETED', 'Completed'
        FAILED = 'FAILED', 'Failed'
        PARTIALLY_COMPLETED = 'PARTIALLY_COMPLETED', 'Partially Completed'

    uploaded_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='batches')
    file_name = models.CharField(max_length=255)
    file_path = models.CharField(max_length=500)
    file_size = models.BigIntegerField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    total_records = models.IntegerField(default=0)
    processed_records = models.IntegerField(default=0)
    valid_records = models.IntegerField(default=0)
    invalid_records = models.IntegerField(default=0)
    total_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    processing_started_at = models.DateTimeField(null=True, blank=True)
    processing_completed_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    idempotency_key = models.CharField(max_length=100, unique=True, db_index=True)

    class Meta:
        db_table = 'upload_batches'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['uploaded_by', 'status']),
        ]

    def __str__(self):
        return f"{self.file_name} - {self.status}"

    @property
    def progress_percentage(self):
        if self.total_records == 0:
            return 0
        return (self.processed_records / self.total_records) * 100

    @transaction.atomic
    def mark_processing(self):
        self.status = self.Status.PROCESSING
        self.processing_started_at = timezone.now()
        self.save(update_fields=['status', 'processing_started_at', 'updated_at'])

    @transaction.atomic
    def mark_completed(self):
        self.status = self.Status.COMPLETED if self.invalid_records == 0 else self.Status.PARTIALLY_COMPLETED
        self.processing_completed_at = timezone.now()
        self.save(update_fields=['status', 'processing_completed_at', 'updated_at'])


class ReimbursementRecord(BaseModel):
    """Individual reimbursement record"""

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        VALIDATING = 'VALIDATING', 'Validating'
        VALID = 'VALID', 'Valid'
        INVALID = 'INVALID', 'Invalid'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'
        PAID = 'PAID', 'Paid'

    class Category(models.TextChoices):
        TRAVEL = 'TRAVEL', 'Travel'
        MEALS = 'MEALS', 'Meals'
        ACCOMMODATION = 'ACCOMMODATION', 'Accommodation'
        SUPPLIES = 'SUPPLIES', 'Supplies'
        OTHER = 'OTHER', 'Other'

    batch = models.ForeignKey(UploadBatch, on_delete=models.CASCADE, related_name='records')
    employee_id = models.CharField(max_length=50, db_index=True)
    employee_name = models.CharField(max_length=255)
    employee_email = models.EmailField()
    department = models.CharField(max_length=100, db_index=True)
    category = models.CharField(max_length=20, choices=Category.choices)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, default='USD')
    date_of_expense = models.DateField()
    description = models.TextField()
    receipt_number = models.CharField(max_length=100, blank=True)
    project_code = models.CharField(max_length=50, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    validation_errors = models.JSONField(default=list, blank=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='approved_reimbursements')
    approved_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    payment_reference = models.CharField(max_length=100, blank=True)
    row_number = models.IntegerField()  # Original row in CSV

    class Meta:
        db_table = 'reimbursement_records'
        ordering = ['batch', 'row_number']
        indexes = [
            models.Index(fields=['batch', 'status']),
            models.Index(fields=['employee_id', 'status']),
            models.Index(fields=['status', 'approved_at']),
            models.Index(fields=['date_of_expense']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['batch', 'row_number'],
                name='unique_batch_row'
            )
        ]

    def __str__(self):
        return f"{self.employee_name} - {self.amount} - {self.status}"

    @transaction.atomic
    def approve(self, user):
        if self.status != self.Status.VALID:
            raise ValueError("Only valid records can be approved")
        self.status = self.Status.APPROVED
        self.approved_by = user
        self.approved_at = timezone.now()
        self.save(update_fields=['status', 'approved_by', 'approved_at', 'updated_at'])

    @transaction.atomic
    def mark_paid(self, payment_reference):
        if self.status != self.Status.APPROVED:
            raise ValueError("Only approved records can be marked as paid")
        self.status = self.Status.PAID
        self.paid_at = timezone.now()
        self.payment_reference = payment_reference
        self.save(update_fields=['status', 'paid_at', 'payment_reference', 'updated_at'])


class ValidationRule(BaseModel):
    """Configurable validation rules"""

    name = models.CharField(max_length=100, unique=True)
    description = models.TextField()
    rule_type = models.CharField(max_length=50)  # e.g., 'amount_limit', 'date_range', 'required_field'
    parameters = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True)
    priority = models.IntegerField(default=0)
    category = models.CharField(max_length=20, choices=ReimbursementRecord.Category.choices, blank=True)

    class Meta:
        db_table = 'validation_rules'
        ordering = ['-priority', 'name']
        indexes = [
            models.Index(fields=['is_active', 'priority']),
        ]

    def __str__(self):
        return self.name


class ProcessingTask(BaseModel):
    """Track async processing tasks"""

    class TaskType(models.TextChoices):
        FILE_UPLOAD = 'FILE_UPLOAD', 'File Upload'
        VALIDATION = 'VALIDATION', 'Validation'
        EXPORT = 'EXPORT', 'Export'
        RETRY = 'RETRY', 'Retry'

    class Status(models.TextChoices):
        QUEUED = 'QUEUED', 'Queued'
        RUNNING = 'RUNNING', 'Running'
        COMPLETED = 'COMPLETED', 'Completed'
        FAILED = 'FAILED', 'Failed'
        DEAD_LETTER = 'DEAD_LETTER', 'Dead Letter Queue'

    task_id = models.CharField(max_length=255, unique=True, db_index=True)  # Celery task ID
    task_type = models.CharField(max_length=20, choices=TaskType.choices)
    batch = models.ForeignKey(UploadBatch, on_delete=models.CASCADE, related_name='tasks', null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED)
    retry_count = models.IntegerField(default=0)
    max_retries = models.IntegerField(default=3)
    error_message = models.TextField(blank=True)
    result = models.JSONField(default=dict, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'processing_tasks'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['batch', 'status']),
        ]

    def __str__(self):
        return f"{self.task_type} - {self.task_id} - {self.status}"

    @transaction.atomic
    def increment_retry(self):
        self.retry_count += 1
        if self.retry_count >= self.max_retries:
            self.status = self.Status.DEAD_LETTER
        self.save(update_fields=['retry_count', 'status', 'updated_at'])


class ExportJob(BaseModel):
    """Track export jobs"""

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        PROCESSING = 'PROCESSING', 'Processing'
        COMPLETED = 'COMPLETED', 'Completed'
        FAILED = 'FAILED', 'Failed'

    class ExportType(models.TextChoices):
        APPROVED = 'APPROVED', 'Approved Records'
        PAID = 'PAID', 'Paid Records'
        INVALID = 'INVALID', 'Invalid Records'
        ALL = 'ALL', 'All Records'

    created_by = models.ForeignKey(User, on_delete=models.PROTECT)
    export_type = models.CharField(max_length=20, choices=ExportType.choices)
    filters = models.JSONField(default=dict)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    file_path = models.CharField(max_length=500, blank=True)
    record_count = models.IntegerField(default=0)
    error_message = models.TextField(blank=True)

    class Meta:
        db_table = 'export_jobs'
        ordering = ['-created_at']