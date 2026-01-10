"""
apps/reimbursements/management/commands/seed_data.py
Seed database with sample data for testing
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from decimal import Decimal
import random
from datetime import timedelta

from apps.reimbursements.models import (
    UploadBatch, ReimbursementRecord, ValidationRule
)

User = get_user_model()


class Command(BaseCommand):
    help = 'Seed database with sample data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--records',
            type=int,
            default=100,
            help='Number of records to create'
        )

    def handle(self, *args, **options):
        num_records = options['records']

        self.stdout.write('Seeding database...')

        # Create test user
        user, created = User.objects.get_or_create(
            username='testuser',
            defaults={
                'email': 'test@example.com',
                'is_staff': True,
                'is_superuser': True
            }
        )
        if created:
            user.set_password('testpass123')
            user.save()
            self.stdout.write(self.style.SUCCESS('Created test user'))

        # Create batch
        batch = UploadBatch.objects.create(
            uploaded_by=user,
            file_name='sample_data.csv',
            file_path='uploads/sample_data.csv',
            file_size=1024 * 100,
            idempotency_key=f'seed_{timezone.now().timestamp()}',
            status=UploadBatch.Status.COMPLETED,
            total_records=num_records
        )

        self.stdout.write(f'Created batch: {batch.id}')

        # Sample data
        departments = ['IT', 'HR', 'Finance', 'Marketing', 'Operations']
        categories = [c.value for c in ReimbursementRecord.Category]

        # Create records
        records = []
        for i in range(num_records):
            days_ago = random.randint(1, 60)
            amount = Decimal(random.uniform(10, 1000)).quantize(Decimal('0.01'))

            record = ReimbursementRecord(
                batch=batch,
                employee_id=f'EMP{str(i + 1).zfill(4)}',
                employee_name=f'Employee {i + 1}',
                employee_email=f'employee{i + 1}@example.com',
                department=random.choice(departments),
                category=random.choice(categories),
                amount=amount,
                currency='USD',
                date_of_expense=timezone.now().date() - timedelta(days=days_ago),
                description=f'Sample reimbursement {i + 1}',
                receipt_number=f'REC{str(i + 1).zfill(6)}' if amount > 50 else '',
                status=random.choice([
                    ReimbursementRecord.Status.VALID,
                    ReimbursementRecord.Status.VALID,
                    ReimbursementRecord.Status.VALID,
                    ReimbursementRecord.Status.INVALID
                ]),
                row_number=i + 1
            )
            records.append(record)

        ReimbursementRecord.objects.bulk_create(records, batch_size=500)

        # Update batch statistics
        valid_count = sum(1 for r in records if r.status == ReimbursementRecord.Status.VALID)
        invalid_count = len(records) - valid_count
        total_amount = sum(r.amount for r in records)

        batch.processed_records = num_records
        batch.valid_records = valid_count
        batch.invalid_records = invalid_count
        batch.total_amount = total_amount
        batch.save()

        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created {num_records} records\n'
                f'Valid: {valid_count}\n'
                f'Invalid: {invalid_count}\n'
                f'Total Amount: ${total_amount}'
            )
        )