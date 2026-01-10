"""
apps/reimbursements/services/file_processor.py
Chunked file processing service with memory optimization
"""
import pandas as pd
import logging
from typing import Generator, Dict, List
from decimal import Decimal
from django.db import transaction
from django.core.files.uploadedfile import UploadedFile
from ..models import UploadBatch, ReimbursementRecord

logger = logging.getLogger(__name__)


class FileProcessorService:
    """Service for processing large CSV files in chunks"""

    CHUNK_SIZE = 1000  # Process 1000 rows at a time
    REQUIRED_COLUMNS = [
        'employee_id', 'employee_name', 'employee_email',
        'department', 'category', 'amount', 'currency',
        'date_of_expense', 'description'
    ]

    def __init__(self, batch: UploadBatch):
        self.batch = batch
        self.errors = []

    def validate_headers(self, df: pd.DataFrame) -> bool:
        """Validate CSV headers"""
        missing_columns = set(self.REQUIRED_COLUMNS) - set(df.columns)

        if missing_columns:
            self.errors.append(
                f"Missing required columns: {', '.join(missing_columns)}"
            )
            return False

        return True

    def process_file(self, file_path: str) -> Dict:
        """
        Process CSV file in chunks for memory efficiency

        Returns:
            Dict with processing statistics
        """
        try:
            logger.info(f"Starting file processing for batch {self.batch.id}")

            # Mark batch as processing
            self.batch.mark_processing()

            total_records = 0
            processed_records = 0
            valid_records = 0
            invalid_records = 0
            total_amount = Decimal('0.00')

            # Read file in chunks
            for chunk_df in self._read_csv_chunks(file_path):
                # Validate headers on first chunk
                if total_records == 0:
                    if not self.validate_headers(chunk_df):
                        raise ValueError(f"Invalid CSV format: {', '.join(self.errors)}")

                # Process chunk
                chunk_result = self._process_chunk(
                    chunk_df,
                    row_offset=total_records
                )

                total_records += len(chunk_df)
                processed_records += chunk_result['processed']
                valid_records += chunk_result['valid']
                invalid_records += chunk_result['invalid']
                total_amount += chunk_result['total_amount']

                # Update batch progress
                self._update_batch_progress(
                    total_records=total_records,
                    processed_records=processed_records,
                    valid_records=valid_records,
                    invalid_records=invalid_records,
                    total_amount=total_amount
                )

                logger.info(
                    f"Processed chunk for batch {self.batch.id}: "
                    f"{processed_records}/{total_records} records"
                )

            # Mark batch as completed
            self.batch.mark_completed()

            result = {
                'success': True,
                'total_records': total_records,
                'processed_records': processed_records,
                'valid_records': valid_records,
                'invalid_records': invalid_records,
                'total_amount': float(total_amount)
            }

            logger.info(f"Completed file processing for batch {self.batch.id}: {result}")
            return result

        except Exception as e:
            logger.error(f"Error processing file for batch {self.batch.id}: {str(e)}", exc_info=True)
            self._mark_batch_failed(str(e))
            raise

    def _read_csv_chunks(self, file_path: str) -> Generator[pd.DataFrame, None, None]:
        """Read CSV file in chunks"""
        try:
            # Use chunksize parameter for memory-efficient reading
            for chunk in pd.read_csv(
                    file_path,
                    chunksize=self.CHUNK_SIZE,
                    dtype=str,  # Read all as strings initially
                    na_values=['', 'NA', 'N/A', 'null', 'NULL'],
                    keep_default_na=True
            ):
                # Clean column names
                chunk.columns = chunk.columns.str.strip().str.lower().str.replace(' ', '_')
                yield chunk

        except Exception as e:
            logger.error(f"Error reading CSV file: {str(e)}")
            raise ValueError(f"Failed to read CSV file: {str(e)}")

    @transaction.atomic
    def _process_chunk(self, df: pd.DataFrame, row_offset: int) -> Dict:
        """Process a single chunk of records"""
        records_to_create = []
        processed = 0
        valid = 0
        invalid = 0
        total_amount = Decimal('0.00')

        for idx, row in df.iterrows():
            try:
                # Parse and validate row
                record_data = self._parse_row(row, row_offset + idx + 1)

                # Basic validation (detailed validation happens in validation service)
                is_valid = self._basic_validation(record_data)

                if is_valid:
                    record_data['status'] = ReimbursementRecord.Status.PENDING
                    valid += 1
                    total_amount += Decimal(str(record_data['amount']))
                else:
                    record_data['status'] = ReimbursementRecord.Status.INVALID
                    invalid += 1

                records_to_create.append(ReimbursementRecord(**record_data))
                processed += 1

            except Exception as e:
                logger.warning(f"Error processing row {row_offset + idx + 1}: {str(e)}")
                # Create invalid record with error
                records_to_create.append(
                    ReimbursementRecord(
                        batch=self.batch,
                        employee_id=row.get('employee_id', 'UNKNOWN'),
                        employee_name=row.get('employee_name', 'UNKNOWN'),
                        employee_email=row.get('employee_email', 'unknown@example.com'),
                        department=row.get('department', 'UNKNOWN'),
                        category=ReimbursementRecord.Category.OTHER,
                        amount=Decimal('0.00'),
                        currency='USD',
                        date_of_expense='2000-01-01',
                        description='Parse error',
                        status=ReimbursementRecord.Status.INVALID,
                        validation_errors=[{'error': str(e)}],
                        row_number=row_offset + idx + 1
                    )
                )
                invalid += 1
                processed += 1

        # Bulk create records
        if records_to_create:
            ReimbursementRecord.objects.bulk_create(
                records_to_create,
                batch_size=500,
                ignore_conflicts=True
            )

        return {
            'processed': processed,
            'valid': valid,
            'invalid': invalid,
            'total_amount': total_amount
        }

    def _parse_row(self, row: pd.Series, row_number: int) -> Dict:
        """Parse a single row into record data"""
        return {
            'batch': self.batch,
            'employee_id': str(row['employee_id']).strip(),
            'employee_name': str(row['employee_name']).strip(),
            'employee_email': str(row['employee_email']).strip().lower(),
            'department': str(row['department']).strip(),
            'category': str(row['category']).strip().upper(),
            'amount': Decimal(str(row['amount'])),
            'currency': str(row.get('currency', 'USD')).strip().upper(),
            'date_of_expense': pd.to_datetime(row['date_of_expense']).date(),
            'description': str(row['description']).strip(),
            'receipt_number': str(row.get('receipt_number', '')).strip(),
            'project_code': str(row.get('project_code', '')).strip(),
            'row_number': row_number,
            'validation_errors': []
        }

    def _basic_validation(self, record_data: Dict) -> bool:
        """Perform basic validation on record data"""
        errors = []

        # Validate required fields
        if not record_data['employee_id']:
            errors.append({'field': 'employee_id', 'error': 'Required field missing'})

        if not record_data['employee_email'] or '@' not in record_data['employee_email']:
            errors.append({'field': 'employee_email', 'error': 'Invalid email format'})

        # Validate amount
        if record_data['amount'] <= 0:
            errors.append({'field': 'amount', 'error': 'Amount must be greater than 0'})

        # Validate category
        valid_categories = [c.value for c in ReimbursementRecord.Category]
        if record_data['category'] not in valid_categories:
            errors.append({
                'field': 'category',
                'error': f"Invalid category. Must be one of: {', '.join(valid_categories)}"
            })

        if errors:
            record_data['validation_errors'] = errors
            return False

        return True

    @transaction.atomic
    def _update_batch_progress(self, **kwargs):
        """Update batch processing progress"""
        UploadBatch.objects.filter(id=self.batch.id).update(**kwargs)
        self.batch.refresh_from_db()

    @transaction.atomic
    def _mark_batch_failed(self, error_message: str):
        """Mark batch as failed"""
        self.batch.status = UploadBatch.Status.FAILED
        self.batch.error_message = error_message
        self.batch.save(update_fields=['status', 'error_message', 'updated_at'])