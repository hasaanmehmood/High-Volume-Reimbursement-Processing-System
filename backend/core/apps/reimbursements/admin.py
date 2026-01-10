"""
apps/reimbursements/admin.py
Django Admin configuration with enhanced features
"""
from django.contrib import admin
from django.db.models import Sum, Count
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe

from .models import (
    UploadBatch, ReimbursementRecord, ValidationRule,
    ProcessingTask, ExportJob
)


@admin.register(UploadBatch)
class UploadBatchAdmin(admin.ModelAdmin):
    list_display = [
        'file_name', 'uploaded_by', 'status', 'total_records',
        'valid_records', 'invalid_records', 'progress_bar',
        'total_amount', 'created_at'
    ]
    list_filter = ['status', 'created_at', 'uploaded_by']
    search_fields = ['file_name', 'uploaded_by__username']
    readonly_fields = [
        'id', 'file_size', 'status', 'total_records',
        'processed_records', 'valid_records', 'invalid_records',
        'total_amount', 'processing_started_at',
        'processing_completed_at', 'created_at', 'updated_at'
    ]
    date_hierarchy = 'created_at'

    fieldsets = (
        ('File Information', {
            'fields': ('id', 'file_name', 'file_path', 'file_size', 'uploaded_by')
        }),
        ('Processing Status', {
            'fields': (
                'status', 'idempotency_key', 'processing_started_at',
                'processing_completed_at', 'error_message'
            )
        }),
        ('Statistics', {
            'fields': (
                'total_records', 'processed_records', 'valid_records',
                'invalid_records', 'total_amount'
            )
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def progress_bar(self, obj):
        percentage = obj.progress_percentage
        color = 'green' if percentage == 100 else 'blue'
        return format_html(
            '<div style="width:100px; border:1px solid #ccc;">'
            '<div style="width:{}px; background-color:{}; height:20px;"></div>'
            '</div> {}%',
            int(percentage),
            color,
            int(percentage)
        )

    progress_bar.short_description = 'Progress'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not request.user.is_superuser:
            qs = qs.filter(uploaded_by=request.user)
        return qs.select_related('uploaded_by')


class ValidationErrorFilter(admin.SimpleListFilter):
    title = 'Has Validation Errors'
    parameter_name = 'has_errors'

    def lookups(self, request, model_admin):
        return (
            ('yes', 'Yes'),
            ('no', 'No'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'yes':
            return queryset.exclude(validation_errors=[])
        if self.value() == 'no':
            return queryset.filter(validation_errors=[])


@admin.register(ReimbursementRecord)
class ReimbursementRecordAdmin(admin.ModelAdmin):
    list_display = [
        'employee_name', 'employee_id', 'department', 'category',
        'colored_amount', 'date_of_expense', 'colored_status',
        'approved_by', 'batch_link'
    ]
    list_filter = [
        'status', 'category', 'department', ValidationErrorFilter,
        'date_of_expense', 'created_at'
    ]
    search_fields = [
        'employee_id', 'employee_name', 'employee_email',
        'description', 'receipt_number'
    ]
    readonly_fields = [
        'id', 'batch', 'row_number', 'validation_errors',
        'approved_by', 'approved_at', 'paid_at',
        'created_at', 'updated_at'
    ]
    date_hierarchy = 'date_of_expense'

    fieldsets = (
        ('Employee Information', {
            'fields': ('employee_id', 'employee_name', 'employee_email', 'department')
        }),
        ('Expense Details', {
            'fields': (
                'category', 'amount', 'currency', 'date_of_expense',
                'description', 'receipt_number', 'project_code'
            )
        }),
        ('Status & Validation', {
            'fields': ('status', 'validation_errors')
        }),
        ('Approval Information', {
            'fields': ('approved_by', 'approved_at', 'paid_at', 'payment_reference')
        }),
        ('Batch Information', {
            'fields': ('batch', 'row_number'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    actions = ['approve_selected_records', 'export_selected']

    def colored_status(self, obj):
        colors = {
            'PENDING': 'orange',
            'VALID': 'green',
            'INVALID': 'red',
            'APPROVED': 'blue',
            'PAID': 'purple'
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.status
        )

    colored_status.short_description = 'Status'

    def colored_amount(self, obj):
        color = 'red' if obj.amount > 5000 else 'green'
        return format_html(
            '<span style="color: {};">${}</span>',
            color,
            obj.amount
        )

    colored_amount.short_description = 'Amount'
    colored_amount.admin_order_field = 'amount'

    def batch_link(self, obj):
        url = reverse('admin:reimbursements_uploadbatch_change', args=[obj.batch.id])
        return format_html('<a href="{}">{}</a>', url, obj.batch.file_name)

    batch_link.short_description = 'Batch'

    def approve_selected_records(self, request, queryset):
        valid_records = queryset.filter(status=ReimbursementRecord.Status.VALID)
        count = 0
        for record in valid_records:
            try:
                record.approve(request.user)
                count += 1
            except Exception as e:
                self.message_user(request, f'Error approving {record}: {e}', level='error')

        self.message_user(request, f'Successfully approved {count} records')

    approve_selected_records.short_description = 'Approve selected valid records'

    def export_selected(self, request, queryset):
        # Implement export logic
        self.message_user(request, f'Export functionality coming soon')

    export_selected.short_description = 'Export selected records'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not request.user.is_superuser:
            qs = qs.filter(batch__uploaded_by=request.user)
        return qs.select_related('batch', 'approved_by')


@admin.register(ValidationRule)
class ValidationRuleAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'rule_type', 'category', 'is_active',
        'priority', 'created_at'
    ]
    list_filter = ['is_active', 'rule_type', 'category']
    search_fields = ['name', 'description']
    list_editable = ['is_active', 'priority']

    fieldsets = (
        ('Rule Information', {
            'fields': ('name', 'description', 'rule_type', 'category')
        }),
        ('Configuration', {
            'fields': ('parameters', 'is_active', 'priority')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(ProcessingTask)
class ProcessingTaskAdmin(admin.ModelAdmin):
    list_display = [
        'task_id', 'task_type', 'status', 'batch_link',
        'retry_count', 'max_retries', 'created_at'
    ]
    list_filter = ['status', 'task_type', 'created_at']
    search_fields = ['task_id']
    readonly_fields = [
        'task_id', 'result', 'started_at', 'completed_at',
        'created_at', 'updated_at'
    ]
    date_hierarchy = 'created_at'

    def batch_link(self, obj):
        if obj.batch:
            url = reverse('admin:reimbursements_uploadbatch_change', args=[obj.batch.id])
            return format_html('<a href="{}">{}</a>', url, obj.batch.file_name)
        return '-'

    batch_link.short_description = 'Batch'


@admin.register(ExportJob)
class ExportJobAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'export_type', 'status', 'record_count',
        'created_by', 'created_at'
    ]
    list_filter = ['status', 'export_type', 'created_at']
    search_fields = ['id', 'created_by__username']
    readonly_fields = [
        'id', 'file_path', 'record_count', 'error_message',
        'created_at', 'updated_at'
    ]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not request.user.is_superuser:
            qs = qs.filter(created_by=request.user)
        return qs.select_related('created_by')


# Customize Admin Site
admin.site.site_header = 'Reimbursement System Administration'
admin.site.site_title = 'Reimbursement Admin'
admin.site.index_title = 'Dashboard'