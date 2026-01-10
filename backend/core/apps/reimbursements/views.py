"""
apps/reimbursements/views.py
REST API Views with comprehensive error handling
"""
import logging
from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from django.db.models import Sum, Count, Q
from django.db import transaction
from django.core.files.storage import default_storage
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend

from .models import (
    UploadBatch, ReimbursementRecord, ValidationRule,
    ProcessingTask, ExportJob
)
from .serializers import (
    UploadBatchSerializer, UploadBatchCreateSerializer,
    ReimbursementRecordSerializer, ReimbursementRecordListSerializer,
    ValidationRuleSerializer, ProcessingTaskSerializer,
    ExportJobSerializer, ExportJobCreateSerializer,
    ApproveReimbursementSerializer, MarkPaidSerializer,
    DashboardStatsSerializer
)
from .tasks import process_uploaded_file, export_records

logger = logging.getLogger(__name__)


class UploadBatchViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing upload batches

    list: Get all batches
    retrieve: Get specific batch details
    upload: Upload new CSV file
    records: Get records for a batch
    """
    queryset = UploadBatch.objects.all()
    serializer_class = UploadBatchSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter, filters.SearchFilter]
    filterset_fields = ['status', 'uploaded_by']
    ordering_fields = ['created_at', 'file_name', 'total_records']
    ordering = ['-created_at']
    search_fields = ['file_name']

    def get_queryset(self):
        """Filter batches based on user permissions"""
        queryset = super().get_queryset()
        user = self.request.user

        # Admins see all, users see only their uploads
        if not user.is_staff:
            queryset = queryset.filter(uploaded_by=user)

        return queryset.select_related('uploaded_by')

    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def upload(self, request):
        """
        Upload CSV file for processing

        Body:
            - file: CSV file
            - idempotency_key: Unique key for idempotent uploads
        """
        serializer = UploadBatchCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        file = serializer.validated_data['file']
        idempotency_key = serializer.validated_data['idempotency_key']

        try:
            # Check if batch with idempotency key already exists
            existing_batch = UploadBatch.objects.filter(
                idempotency_key=idempotency_key
            ).first()

            if existing_batch:
                return Response(
                    {
                        'message': 'Batch with this idempotency key already exists',
                        'batch': UploadBatchSerializer(existing_batch).data
                    },
                    status=status.HTTP_200_OK
                )

            # Save file
            file_path = default_storage.save(
                f'uploads/{timezone.now().strftime("%Y/%m/%d")}/{file.name}',
                file
            )

            # Create batch
            batch = UploadBatch.objects.create(
                uploaded_by=request.user,
                file_name=file.name,
                file_path=file_path,
                file_size=file.size,
                idempotency_key=idempotency_key
            )

            # Trigger async processing
            task = process_uploaded_file.delay(str(batch.id))

            # Create processing task record
            ProcessingTask.objects.create(
                task_id=task.id,
                task_type=ProcessingTask.TaskType.FILE_UPLOAD,
                batch=batch
            )

            logger.info(
                f"File uploaded successfully: {file.name} by {request.user.username}",
                extra={'batch_id': str(batch.id), 'task_id': task.id}
            )

            return Response(
                {
                    'message': 'File uploaded successfully',
                    'batch': UploadBatchSerializer(batch).data,
                    'task_id': task.id
                },
                status=status.HTTP_201_CREATED
            )

        except Exception as e:
            logger.error(f"Error uploading file: {str(e)}", exc_info=True)
            return Response(
                {'error': 'Failed to upload file', 'detail': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['get'])
    def records(self, request, pk=None):
        """
        Get records for a specific batch

        Query params:
            - status: Filter by record status
            - page: Page number
            - page_size: Results per page
        """
        batch = self.get_object()
        records = batch.records.all()

        # Filter by status if provided
        status_filter = request.query_params.get('status')
        if status_filter:
            records = records.filter(status=status_filter)

        # Pagination
        page = self.paginate_queryset(records)
        if page is not None:
            serializer = ReimbursementRecordListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = ReimbursementRecordListSerializer(records, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def retry(self, request, pk=None):
        """Retry processing for a failed batch"""
        batch = self.get_object()

        if batch.status not in [UploadBatch.Status.FAILED]:
            return Response(
                {'error': 'Only failed batches can be retried'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Reset batch status
        batch.status = UploadBatch.Status.PENDING
        batch.error_message = ''
        batch.save()

        # Trigger processing
        task = process_uploaded_file.delay(str(batch.id))

        return Response({
            'message': 'Batch retry initiated',
            'task_id': task.id
        })


class ReimbursementRecordViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing reimbursement records

    list: Get all records
    retrieve: Get specific record details
    approve: Approve records
    mark_paid: Mark records as paid
    """
    queryset = ReimbursementRecord.objects.all()
    serializer_class = ReimbursementRecordSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter, filters.SearchFilter]
    filterset_fields = ['status', 'category', 'department', 'employee_id']
    ordering_fields = ['created_at', 'amount', 'date_of_expense']
    ordering = ['-created_at']
    search_fields = ['employee_name', 'employee_id', 'description']

    def get_queryset(self):
        """Filter records based on user permissions"""
        queryset = super().get_queryset()
        user = self.request.user

        # Admins see all, users see only their uploaded batches
        if not user.is_staff:
            queryset = queryset.filter(batch__uploaded_by=user)

        return queryset.select_related('batch', 'approved_by')

    def get_serializer_class(self):
        """Use lighter serializer for list view"""
        if self.action == 'list':
            return ReimbursementRecordListSerializer
        return ReimbursementRecordSerializer

    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated])
    @transaction.atomic
    def approve(self, request):
        """
        Approve multiple reimbursement records

        Body:
            - record_ids: List of record UUIDs
        """
        serializer = ApproveReimbursementSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        record_ids = serializer.validated_data['record_ids']

        # Lock records for update
        records = ReimbursementRecord.objects.select_for_update().filter(
            id__in=record_ids,
            status=ReimbursementRecord.Status.VALID
        )

        approved_count = 0
        errors = []

        for record in records:
            try:
                record.approve(request.user)
                approved_count += 1
            except Exception as e:
                errors.append({
                    'record_id': str(record.id),
                    'error': str(e)
                })

        logger.info(
            f"Approved {approved_count} records by {request.user.username}",
            extra={'approved_count': approved_count, 'total_requested': len(record_ids)}
        )

        return Response({
            'message': f'Approved {approved_count} records',
            'approved_count': approved_count,
            'errors': errors
        })

    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated])
    @transaction.atomic
    def mark_paid(self, request):
        """
        Mark multiple records as paid

        Body:
            - record_ids: List of record UUIDs
            - payment_reference: Payment reference number
        """
        serializer = MarkPaidSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        record_ids = serializer.validated_data['record_ids']
        payment_reference = serializer.validated_data['payment_reference']

        # Lock records for update
        records = ReimbursementRecord.objects.select_for_update().filter(
            id__in=record_ids,
            status=ReimbursementRecord.Status.APPROVED
        )

        paid_count = 0
        errors = []

        for record in records:
            try:
                record.mark_paid(payment_reference)
                paid_count += 1
            except Exception as e:
                errors.append({
                    'record_id': str(record.id),
                    'error': str(e)
                })

        logger.info(
            f"Marked {paid_count} records as paid by {request.user.username}",
            extra={'paid_count': paid_count, 'payment_reference': payment_reference}
        )

        return Response({
            'message': f'Marked {paid_count} records as paid',
            'paid_count': paid_count,
            'payment_reference': payment_reference,
            'errors': errors
        })


class DashboardViewSet(viewsets.ViewSet):
    """Dashboard statistics and analytics"""
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """
        Get dashboard statistics

        Returns comprehensive statistics about the system
        """
        user = request.user

        # Base queryset filtering
        if user.is_staff:
            batches = UploadBatch.objects.all()
            records = ReimbursementRecord.objects.all()
        else:
            batches = UploadBatch.objects.filter(uploaded_by=user)
            records = ReimbursementRecord.objects.filter(batch__uploaded_by=user)

        # Calculate statistics
        stats = {
            'total_batches': batches.count(),
            'active_batches': batches.filter(
                status__in=[UploadBatch.Status.PROCESSING, UploadBatch.Status.VALIDATING]
            ).count(),
            'total_records': records.count(),
            'pending_validation': records.filter(status=ReimbursementRecord.Status.PENDING).count(),
            'pending_approval': records.filter(status=ReimbursementRecord.Status.VALID).count(),
            'approved_records': records.filter(status=ReimbursementRecord.Status.APPROVED).count(),
            'paid_records': records.filter(status=ReimbursementRecord.Status.PAID).count(),
        }

        # Calculate amounts
        approved_records = records.filter(status=ReimbursementRecord.Status.APPROVED)
        paid_records = records.filter(status=ReimbursementRecord.Status.PAID)
        pending_records = records.filter(status=ReimbursementRecord.Status.VALID)

        stats.update({
            'total_amount_pending': float(pending_records.aggregate(
                total=Sum('amount')
            )['total'] or 0),
            'total_amount_approved': float(approved_records.aggregate(
                total=Sum('amount')
            )['total'] or 0),
            'total_amount_paid': float(paid_records.aggregate(
                total=Sum('amount')
            )['total'] or 0),
        })

        # Failed tasks
        if user.is_staff:
            stats['failed_tasks'] = ProcessingTask.objects.filter(
                status=ProcessingTask.Status.FAILED
            ).count()
            stats['dead_letter_tasks'] = ProcessingTask.objects.filter(
                status=ProcessingTask.Status.DEAD_LETTER
            ).count()

        serializer = DashboardStatsSerializer(stats)
        return Response(serializer.data)


class ExportJobViewSet(viewsets.ModelViewSet):
    """ViewSet for managing export jobs"""
    queryset = ExportJob.objects.all()
    serializer_class = ExportJobSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['status', 'export_type']
    ordering = ['-created_at']

    def get_queryset(self):
        """Filter exports based on user permissions"""
        queryset = super().get_queryset()
        user = self.request.user

        if not user.is_staff:
            queryset = queryset.filter(created_by=user)

        return queryset.select_related('created_by')

    def create(self, request):
        """Create new export job"""
        serializer = ExportJobCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        # Create export job
        job = ExportJob.objects.create(
            created_by=request.user,
            export_type=serializer.validated_data['export_type'],
            filters=serializer.validated_data.get('filters', {})
        )

        # Trigger async export
        task = export_records.delay(str(job.id))

        logger.info(
            f"Export job created by {request.user.username}",
            extra={'job_id': str(job.id), 'task_id': task.id}
        )

        return Response(
            {
                'message': 'Export job created',
                'job': ExportJobSerializer(job).data,
                'task_id': task.id
            },
            status=status.HTTP_201_CREATED
        )


class ValidationRuleViewSet(viewsets.ModelViewSet):
    """ViewSet for managing validation rules"""
    queryset = ValidationRule.objects.all()
    serializer_class = ValidationRuleSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['is_active', 'rule_type', 'category']
    ordering = ['-priority', 'name']