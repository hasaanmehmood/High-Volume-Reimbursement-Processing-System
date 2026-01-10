"""
apps/reimbursements/serializers.py
DRF Serializers with validation
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    UploadBatch, ReimbursementRecord, ValidationRule,
    ProcessingTask, ExportJob
)

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']
        read_only_fields = ['id']


class ValidationRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = ValidationRule
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class ReimbursementRecordSerializer(serializers.ModelSerializer):
    approved_by_details = UserSerializer(source='approved_by', read_only=True)

    class Meta:
        model = ReimbursementRecord
        fields = [
            'id', 'batch', 'employee_id', 'employee_name', 'employee_email',
            'department', 'category', 'amount', 'currency', 'date_of_expense',
            'description', 'receipt_number', 'project_code', 'status',
            'validation_errors', 'approved_by', 'approved_by_details',
            'approved_at', 'paid_at', 'payment_reference', 'row_number',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'batch', 'status', 'validation_errors', 'approved_by',
            'approved_at', 'paid_at', 'payment_reference', 'created_at', 'updated_at'
        ]


class ReimbursementRecordListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list views"""

    class Meta:
        model = ReimbursementRecord
        fields = [
            'id', 'employee_id', 'employee_name', 'department',
            'category', 'amount', 'currency', 'date_of_expense',
            'status', 'created_at'
        ]


class BatchStatisticsSerializer(serializers.Serializer):
    """Statistics for a batch"""
    total_records = serializers.IntegerField()
    processed_records = serializers.IntegerField()
    valid_records = serializers.IntegerField()
    invalid_records = serializers.IntegerField()
    approved_records = serializers.IntegerField()
    total_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    approved_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    progress_percentage = serializers.FloatField()


class UploadBatchSerializer(serializers.ModelSerializer):
    uploaded_by_details = UserSerializer(source='uploaded_by', read_only=True)
    progress_percentage = serializers.FloatField(read_only=True)
    statistics = serializers.SerializerMethodField()

    class Meta:
        model = UploadBatch
        fields = [
            'id', 'uploaded_by', 'uploaded_by_details', 'file_name',
            'file_size', 'status', 'total_records', 'processed_records',
            'valid_records', 'invalid_records', 'total_amount',
            'processing_started_at', 'processing_completed_at',
            'error_message', 'progress_percentage', 'statistics',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'status', 'total_records', 'processed_records',
            'valid_records', 'invalid_records', 'total_amount',
            'processing_started_at', 'processing_completed_at',
            'error_message', 'created_at', 'updated_at'
        ]

    def get_statistics(self, obj):
        from django.db.models import Sum, Count, Q

        approved = obj.records.filter(status=ReimbursementRecord.Status.APPROVED)

        return {
            'total_records': obj.total_records,
            'processed_records': obj.processed_records,
            'valid_records': obj.valid_records,
            'invalid_records': obj.invalid_records,
            'approved_records': approved.count(),
            'total_amount': float(obj.total_amount),
            'approved_amount': float(approved.aggregate(
                total=Sum('amount')
            )['total'] or 0),
            'progress_percentage': obj.progress_percentage
        }


class UploadBatchCreateSerializer(serializers.Serializer):
    """Serializer for batch upload initiation"""
    file = serializers.FileField()
    idempotency_key = serializers.CharField(max_length=100)

    def validate_file(self, value):
        # Validate file type
        if not value.name.endswith('.csv'):
            raise serializers.ValidationError("Only CSV files are allowed")

        # Validate file size (max 100MB)
        if value.size > 100 * 1024 * 1024:
            raise serializers.ValidationError("File size must not exceed 100MB")

        return value

    def validate_idempotency_key(self, value):
        # Check if batch with this key already exists
        if UploadBatch.objects.filter(idempotency_key=value).exists():
            raise serializers.ValidationError(
                "A batch with this idempotency key already exists"
            )
        return value


class ProcessingTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProcessingTask
        fields = [
            'id', 'task_id', 'task_type', 'batch', 'status',
            'retry_count', 'max_retries', 'error_message',
            'result', 'started_at', 'completed_at', 'created_at'
        ]
        read_only_fields = [
            'id', 'status', 'retry_count', 'error_message',
            'result', 'started_at', 'completed_at', 'created_at'
        ]


class ExportJobSerializer(serializers.ModelSerializer):
    created_by_details = UserSerializer(source='created_by', read_only=True)

    class Meta:
        model = ExportJob
        fields = [
            'id', 'created_by', 'created_by_details', 'export_type',
            'filters', 'status', 'file_path', 'record_count',
            'error_message', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'created_by', 'status', 'file_path',
            'record_count', 'error_message', 'created_at', 'updated_at'
        ]


class ExportJobCreateSerializer(serializers.Serializer):
    """Serializer for creating export jobs"""
    export_type = serializers.ChoiceField(choices=ExportJob.ExportType.choices)
    filters = serializers.JSONField(required=False, default=dict)

    def validate_filters(self, value):
        # Validate filter structure
        allowed_filters = [
            'batch_id', 'employee_id', 'department', 'category',
            'status', 'date_from', 'date_to', 'min_amount', 'max_amount'
        ]

        for key in value.keys():
            if key not in allowed_filters:
                raise serializers.ValidationError(
                    f"Invalid filter: {key}. Allowed filters: {', '.join(allowed_filters)}"
                )

        return value


class ApproveReimbursementSerializer(serializers.Serializer):
    """Serializer for approving reimbursements"""
    record_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1
    )

    def validate_record_ids(self, value):
        # Check if all records exist and are valid
        records = ReimbursementRecord.objects.filter(id__in=value)

        if records.count() != len(value):
            raise serializers.ValidationError("Some records do not exist")

        invalid_records = records.exclude(status=ReimbursementRecord.Status.VALID)
        if invalid_records.exists():
            raise serializers.ValidationError(
                "Only valid records can be approved"
            )

        return value


class MarkPaidSerializer(serializers.Serializer):
    """Serializer for marking reimbursements as paid"""
    record_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1
    )
    payment_reference = serializers.CharField(max_length=100)

    def validate_record_ids(self, value):
        # Check if all records exist and are approved
        records = ReimbursementRecord.objects.filter(id__in=value)

        if records.count() != len(value):
            raise serializers.ValidationError("Some records do not exist")

        unapproved_records = records.exclude(status=ReimbursementRecord.Status.APPROVED)
        if unapproved_records.exists():
            raise serializers.ValidationError(
                "Only approved records can be marked as paid"
            )

        return value


class DashboardStatsSerializer(serializers.Serializer):
    """Dashboard statistics"""
    total_batches = serializers.IntegerField()
    active_batches = serializers.IntegerField()
    total_records = serializers.IntegerField()
    pending_validation = serializers.IntegerField()
    pending_approval = serializers.IntegerField()
    approved_records = serializers.IntegerField()
    paid_records = serializers.IntegerField()
    total_amount_pending = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_amount_approved = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_amount_paid = serializers.DecimalField(max_digits=15, decimal_places=2)
    failed_tasks = serializers.IntegerField()
    dead_letter_tasks = serializers.IntegerField()