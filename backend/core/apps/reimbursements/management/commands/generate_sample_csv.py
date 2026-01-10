"""
apps/reimbursements/management/commands/generate_sample_csv.py
Generate sample CSV file for testing
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
import csv
import random
from datetime import timedelta
from pathlib import Path


class Command(BaseCommand):
    help = 'Generate sample CSV file for testing'

    def add_arguments(self, parser):
        parser.add_argument(
            '--records',
            type=int,
            default=1000,
            help='Number of records to generate'
        )
        parser.add_argument(
            '--output',
            type=str,
            default='sample_reimbursements.csv',
            help='Output file name'
        )

    def handle(self, *args, **options):
        num_records = options['records']
        output_file = options['output']

        departments = ['IT', 'HR', 'Finance', 'Marketing', 'Operations']
        categories = ['TRAVEL', 'MEALS', 'ACCOMMODATION', 'SUPPLIES', 'OTHER']

        with open(output_file, 'w', newline='') as csvfile:
            fieldnames = [
                'employee_id', 'employee_name', 'employee_email',
                'department', 'category', 'amount', 'currency',
                'date_of_expense', 'description', 'receipt_number',
                'project_code'
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            writer.writeheader()

            for i in range(num_records):
                days_ago = random.randint(1, 60)
                amount = round(random.uniform(10, 1000), 2)

                row = {
                    'employee_id': f'EMP{str(i + 1).zfill(4)}',
                    'employee_name': f'Employee {i + 1}',
                    'employee_email': f'employee{i + 1}@example.com',
                    'department': random.choice(departments),
                    'category': random.choice(categories),
                    'amount': amount,
                    'currency': 'USD',
                    'date_of_expense': (
                            timezone.now().date() - timedelta(days=days_ago)
                    ).isoformat(),
                    'description': f'Business expense {i + 1}',
                    'receipt_number': f'REC{str(i + 1).zfill(6)}' if amount > 50 else '',
                    'project_code': f'PRJ{random.randint(1, 10):03d}' if random.random() > 0.5 else ''
                }

                writer.writerow(row)

        file_size = Path(output_file).stat().st_size / 1024 / 1024
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully generated {num_records} records\n'
                f'File: {output_file}\n'
                f'Size: {file_size:.2f} MB'
            )
        )