"""
tests/load/stress_test.py
Stress testing for file uploads
"""
from locust import HttpUser, task, between, events
import os
import tempfile
import csv


@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Create test CSV file before load test starts"""
    print("Creating test CSV file...")

    # Create a temporary CSV file
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as f:
        writer = csv.writer(f)

        # Write header
        writer.writerow([
            'employee_id', 'employee_name', 'employee_email',
            'department', 'category', 'amount', 'currency',
            'date_of_expense', 'description', 'receipt_number'
        ])

        # Write 1000 sample records
        for i in range(1000):
            writer.writerow([
                f'EMP{str(i + 1).zfill(4)}',
                f'Employee {i + 1}',
                f'employee{i + 1}@example.com',
                'IT',
                'SUPPLIES',
                '150.00',
                'USD',
                '2024-01-15',
                f'Test expense {i + 1}',
                f'REC{str(i + 1).zfill(6)}'
            ])

        global TEST_CSV_FILE
        TEST_CSV_FILE = f.name

    print(f"Test CSV file created: {TEST_CSV_FILE}")


class FileUploadUser(HttpUser):
    """Simulates users uploading CSV files"""

    wait_time = between(5, 10)  # Longer wait between uploads

    def on_start(self):
        """Login"""
        response = self.client.post("/api/auth/token/", json={
            "username": "testuser",
            "password": "testpass123"
        })

        if response.status_code == 200:
            self.token = response.json().get("access")
            self.headers = {"Authorization": f"Bearer {self.token}"}
        else:
            self.token = None
            self.headers = {}

    @task
    def upload_file(self):
        """Upload CSV file"""
        if not hasattr(self, 'token') or not self.token:
            return

        import time
        idempotency_key = f"load_test_{time.time()}_{random.randint(1000, 9999)}"

        with open(TEST_CSV_FILE, 'rb') as f:
            files = {
                'file': ('test_reimbursements.csv', f, 'text/csv')
            }
            data = {
                'idempotency_key': idempotency_key
            }

            response = self.client.post(
                "/api/reimbursements/batches/upload/",
                headers=self.headers,
                files=files,
                data=data,
                name="File Upload",
                timeout=300  # 5 minutes timeout
            )

            if response.status_code == 201:
                print(f"Upload successful: {idempotency_key}")
            else:
                print(f"Upload failed: {response.status_code}")

