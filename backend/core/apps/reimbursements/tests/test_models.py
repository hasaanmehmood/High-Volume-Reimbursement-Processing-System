"""
apps/reimbursements/tests/test_models.py
Comprehensive model tests
"""
import pytest
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import date, timedelta
from ..models import (
    UploadBatch, ReimbursementRecord, ValidationRule,
    ProcessingTask, ExportJob
)

User = get_user_model()


@pytest.mark.django_db
class TestUploadBatch(TestCase):
    """Test UploadBatch model"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

    def test_create_batch(self):
        """Test batch creation"""
        batch = UploadBatch.objects.create(
            uploaded_by=self.user,
            file_name='test.csv',
            file_path='/path/to/test.csv',
            file_size=1024,
            idempotency_key='test_key_123'
        )

        assert batch.status == UploadBatch.Status.PENDING
        assert batch.total_records == 0
        assert batch.progress_percentage == 0

    def test_idempotency_key_unique(self):
        """Test idempotency key uniqueness"""
        UploadBatch.objects.create(
            uploaded_by=self.user,
            file_name='test1.csv',
            file_path='/path/to/test1.csv',
            file_size=1024,
            idempotency_key='unique_key'
        )

        with pytest.raises(Exception):
            UploadBatch.objects.create(
                uploaded_by=self.user,
                file_name='test2.csv',
                file_path='/path/to/test2.csv',
                file_size=1024,
                idempotency_key='unique_key'
            )

    def test_mark_processing(self):
        """Test marking batch as processing"""
        batch = UploadBatch.objects.create(
            uploaded_by=self.user,
            file_name='test.csv',
            file_path='/path/to/test.csv',
            file_size=1024,
            idempotency_key='test_key'
        )

        batch.mark_processing()
        batch.refresh_from_db()

        assert batch.status == UploadBatch.Status.PROCESSING
        assert batch.processing_started_at is not None

    def test_progress_percentage(self):
        """Test progress percentage calculation"""
        batch = UploadBatch.objects.create(
            uploaded_by=self.user,
            file_name='test.csv',
            file_path='/path/to/test.csv',
            file_size=1024,
            total_records=100,
            processed_records=50,
            idempotency_key='test_key'
        )

        assert batch.progress_percentage == 50.0


@pytest.mark.django_db
class TestReimbursementRecord(TestCase):
    """Test ReimbursementRecord model"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

        self.batch = UploadBatch.objects.create(
            uploaded_by=self.user,
            file_name='test.csv',
            file_path='/path/to/test.csv',
            file_size=1024,
            idempotency_key='test_batch'
        )

    def test_create_record(self):
        """Test record creation"""
        record = ReimbursementRecord.objects.create(
            batch=self.batch,
            employee_id='EMP001',
            employee_name='John Doe',
            employee_email='john@example.com',
            department='IT',
            category=ReimbursementRecord.Category.SUPPLIES,
            amount=Decimal('100.00'),
            currency='USD',
            date_of_expense=date.today(),
            description='Office supplies',
            row_number=1
        )

        assert record.status == ReimbursementRecord.Status.PENDING
        assert record.amount == Decimal('100.00')

    def test_approve_valid_record(self):
        """Test approving a valid record"""
        record = ReimbursementRecord.objects.create(
            batch=self.batch,
            employee_id='EMP001',
            employee_name='John Doe',
            employee_email='john@example.com',
            department='IT',
            category=ReimbursementRecord.Category.SUPPLIES,
            amount=Decimal('100.00'),
            currency='USD',
            date_of_expense=date.today(),
            description='Office supplies',
            status=ReimbursementRecord.Status.VALID,
            row_number=1
        )

        record.approve(self.user)
        record.refresh_from_db()

        assert record.status == ReimbursementRecord.Status.APPROVED
        assert record.approved_by == self.user
        assert record.approved_at is not None

    def test_approve_invalid_record_raises_error(self):
        """Test that approving invalid record raises error"""
        record = ReimbursementRecord.objects.create(
            batch=self.batch,
            employee_id='EMP001',
            employee_name='John Doe',
            employee_email='john@example.com',
            department='IT',
            category=ReimbursementRecord.Category.SUPPLIES,
            amount=Decimal('100.00'),
            currency='USD',
            date_of_expense=date.today(),
            description='Office supplies',
            status=ReimbursementRecord.Status.INVALID,
            row_number=1
        )

        with pytest.raises(ValueError):
            record.approve(self.user)

    def test_mark_paid(self):
        """Test marking record as paid"""
        record = ReimbursementRecord.objects.create(
            batch=self.batch,
            employee_id='EMP001',
            employee_name='John Doe',
            employee_email='john@example.com',
            department='IT',
            category=ReimbursementRecord.Category.SUPPLIES,
            amount=Decimal('100.00'),
            currency='USD',
            date_of_expense=date.today(),
            description='Office supplies',
            status=ReimbursementRecord.Status.APPROVED,
            row_number=1
        )

        record.mark_paid('PAY123456')
        record.refresh_from_db()

        assert record.status == ReimbursementRecord.Status.PAID
        assert record.payment_reference == 'PAY123456'
        assert record.paid_at is not None

    def test_unique_batch_row_constraint(self):
        """Test unique constraint on batch and row_number"""
        ReimbursementRecord.objects.create(
            batch=self.batch,
            employee_id='EMP001',
            employee_name='John Doe',
            employee_email='john@example.com',
            department='IT',
            category=ReimbursementRecord.Category.SUPPLIES,
            amount=Decimal('100.00'),
            currency='USD',
            date_of_expense=date.today(),
            description='Office supplies',
            row_number=1
        )

        with pytest.raises(Exception):
            ReimbursementRecord.objects.create(
                batch=self.batch,
                employee_id='EMP002',
                employee_name='Jane Doe',
                employee_email='jane@example.com',
                department='HR',
                category=ReimbursementRecord.Category.SUPPLIES,
                amount=Decimal('50.00'),
                currency='USD',
                date_of_expense=date.today(),
                description='Office supplies',
                row_number=1  # Duplicate row number
            )


@pytest.mark.django_db
class TestProcessingTask(TestCase):
    """Test ProcessingTask model"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

        self.batch = UploadBatch.objects.create(
            uploaded_by=self.user,
            file_name='test.csv',
            file_path='/path/to/test.csv',
            file_size=1024,
            idempotency_key='test_batch'
        )

    def test_create_task(self):
        """Test task creation"""
        task = ProcessingTask.objects.create(
            task_id='test_task_123',
            task_type=ProcessingTask.TaskType.FILE_UPLOAD,
            batch=self.batch
        )

        assert task.status == ProcessingTask.Status.QUEUED
        assert task.retry_count == 0

    def test_increment_retry(self):
        """Test retry increment"""
        task = ProcessingTask.objects.create(
            task_id='test_task_123',
            task_type=ProcessingTask.TaskType.FILE_UPLOAD,
            batch=self.batch,
            max_retries=3
        )

        task.increment_retry()
        assert task.retry_count == 1
        assert task.status == ProcessingTask.Status.QUEUED

        task.increment_retry()
        task.increment_retry()
        task.increment_retry()

        assert task.retry_count == 4
        assert task.status == ProcessingTask.Status.DEAD_LETTER


"""
apps/reimbursements/tests/test_api.py
API endpoint tests
"""


@pytest.mark.django_db
class TestBatchAPI(TestCase):
    """Test Batch API endpoints"""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.force_login(self.user)

    def test_list_batches(self):
        """Test listing batches"""
        # Create test batches
        for i in range(3):
            UploadBatch.objects.create(
                uploaded_by=self.user,
                file_name=f'test{i}.csv',
                file_path=f'/path/to/test{i}.csv',
                file_size=1024,
                idempotency_key=f'test_key_{i}'
            )

        response = self.client.get('/api/reimbursements/batches/')

        assert response.status_code == 200
        data = response.json()
        assert len(data['results']) == 3

    def test_upload_file_requires_authentication(self):
        """Test upload requires authentication"""
        client = Client()  # Unauthenticated client
        response = client.post('/api/reimbursements/batches/upload/')

        assert response.status_code == 401