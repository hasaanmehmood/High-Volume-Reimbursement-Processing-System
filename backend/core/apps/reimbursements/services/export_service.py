"""
apps/reimbursements/services/export_service.py
Service for exporting reimbursement records to CSV
"""
import pandas as pd
import logging
from typing import Dict
from django.core.files.storage import default_storage
from django.utils import timezone
from ..models import ReimbursementRecord, ExportJob

logger = logging.getLogger(__name__)


class ExportService:
    """Service for exporting reimbursement records"""

    def __init__(self, export_job: ExportJob):
        self.export_job = export_job

    def export(self) -> Dict:
        """
        Export records based on job configuration

        Returns:
            Dict with export details
        """
        try:
            logger.info(f"Starting export for job {self.export_job.id}")

            # Get records to export
            records = self._get_records()

            if not records.exists():
                logger.warning(f"No records found for export job {self.export_job.id}")
                return {
                    'file_path': '',
                    'record_count': 0,
                    'message': 'No records found matching criteria'
                }

            # Convert to DataFrame
            df = self._records_to_dataframe(records)

            # Generate file path
            timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
            file_name = f"export_{self.export_job.export_type}_{timestamp}.csv"
            file_path = f"exports/{timezone.now().strftime('%Y/%m/%d')}/{file_name}"

            # Save to storage
            csv_buffer = df.to_csv(index=False)
            full_path = default_storage.save(file_path, csv_buffer)

            logger.info(
                f"Export completed for job {self.export_job.id}: "
                f"{len(df)} records exported to {full_path}"
            )

            return {
                'file_path': full_path,
                'record_count': len(df),
                'message': 'Export completed successfully'
            }

        except Exception as e:
            logger.error(f"Error exporting records for job {self.export_job.id}: {str(e)}", exc_info=True)
            raise

    def _get_records(self):
        """Get records based on export type and filters"""
        queryset = ReimbursementRecord.objects.all()

        # Filter by export type
        if self.export_job.export_type == ExportJob.ExportType.APPROVED:
            queryset = queryset.filter(status=ReimbursementRecord.Status.APPROVED)
        elif self.export_job.export_type == ExportJob.ExportType.PAID:
            queryset = queryset.filter(status=ReimbursementRecord.Status.PAID)
        elif self.export_job.export_type == ExportJob.ExportType.INVALID:
            queryset = queryset.filter(status=ReimbursementRecord.Status.INVALID)
        # ALL type includes all records

        # Apply additional filters
        filters = self.export_job.filters

        if filters.get('batch_id'):
            queryset = queryset.filter(batch_id=filters['batch_id'])

        if filters.get('employee_id'):
            queryset = queryset.filter(employee_id=filters['employee_id'])

        if filters.get('department'):
            queryset = queryset.filter(department=filters['department'])

        if filters.get('category'):
            queryset = queryset.filter(category=filters['category'])

        if filters.get('date_from'):
            queryset = queryset.filter(date_of_expense__gte=filters['date_from'])

        if filters.get('date_to'):
            queryset = queryset.filter(date_of_expense__lte=filters['date_to'])

        if filters.get('min_amount'):
            queryset = queryset.filter(amount__gte=filters['min_amount'])

        if filters.get('max_amount'):
            queryset = queryset.filter(amount__lte=filters['max_amount'])

        return queryset.select_related('batch', 'approved_by').order_by('created_at')

    def _records_to_dataframe(self, records) -> pd.DataFrame:
        """Convert queryset to pandas DataFrame"""
        data = []

        for record in records:
            row = {
                'Record ID': str(record.id),
                'Batch ID': str(record.batch_id),
                'Employee ID': record.employee_id,
                'Employee Name': record.employee_name,
                'Employee Email': record.employee_email,
                'Department': record.department,
                'Category': record.category,
                'Amount': float(record.amount),
                'Currency': record.currency,
                'Date of Expense': record.date_of_expense.isoformat(),
                'Description': record.description,
                'Receipt Number': record.receipt_number,
                'Project Code': record.project_code,
                'Status': record.status,
                'Validation Errors': str(record.validation_errors) if record.validation_errors else '',
                'Approved By': record.approved_by.username if record.approved_by else '',
                'Approved At': record.approved_at.isoformat() if record.approved_at else '',
                'Paid At': record.paid_at.isoformat() if record.paid_at else '',
                'Payment Reference': record.payment_reference,
                'Created At': record.created_at.isoformat(),
            }
            data.append(row)

        return pd.DataFrame(data)