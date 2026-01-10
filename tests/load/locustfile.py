"""
tests/load/locustfile.py
Load testing configuration for performance validation
"""
from locust import HttpUser, task, between
import random
import json
from io import BytesIO


class ReimbursementUser(HttpUser):
    """Simulates a user interacting with the reimbursement system"""

    wait_time = between(1, 3)  # Wait 1-3 seconds between tasks

    def on_start(self):
        """Called when a user starts - performs login"""
        # Login to get JWT token
        response = self.client.post("/api/auth/token/", json={
            "username": "testuser",
            "password": "testpass123"
        })

        if response.status_code == 200:
            self.token = response.json().get("access")
            self.headers = {
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json"
            }
        else:
            self.token = None
            self.headers = {}

    @task(5)
    def view_dashboard(self):
        """View dashboard statistics"""
        self.client.get(
            "/api/reimbursements/dashboard/stats/",
            headers=self.headers,
            name="Dashboard Stats"
        )

    @task(10)
    def list_batches(self):
        """List upload batches"""
        self.client.get(
            "/api/reimbursements/batches/",
            headers=self.headers,
            name="List Batches"
        )

    @task(8)
    def list_records(self):
        """List reimbursement records with filters"""
        status = random.choice(['VALID', 'APPROVED', 'PENDING', ''])
        self.client.get(
            f"/api/reimbursements/records/?status={status}",
            headers=self.headers,
            name="List Records"
        )

    @task(3)
    def view_batch_details(self):
        """View specific batch details"""
        # In real scenario, you'd fetch actual batch IDs
        # For load testing, we simulate with random IDs
        self.client.get(
            "/api/reimbursements/batches/",
            headers=self.headers,
            name="Batch Details"
        )

    @task(2)
    def approve_records(self):
        """Approve reimbursement records"""
        # Simulate approving records
        record_ids = [
            "00000000-0000-0000-0000-000000000001",
            "00000000-0000-0000-0000-000000000002"
        ]

        self.client.post(
            "/api/reimbursements/records/approve/",
            headers=self.headers,
            json={"record_ids": record_ids},
            name="Approve Records"
        )

    @task(1)
    def create_export(self):
        """Create export job"""
        export_data = {
            "export_type": random.choice(["APPROVED", "PAID", "ALL"]),
            "filters": {
                "department": random.choice(["IT", "HR", "Finance", ""])
            }
        }

        self.client.post(
            "/api/reimbursements/export/",
            headers=self.headers,
            json=export_data,
            name="Create Export"
        )


class AdminUser(HttpUser):
    """Simulates an admin user with heavier operations"""

    wait_time = between(2, 5)
    weight = 1  # Less common than regular users

    def on_start(self):
        """Login as admin"""
        response = self.client.post("/api/auth/token/", json={
            "username": "admin",
            "password": "adminpass123"
        })

        if response.status_code == 200:
            self.token = response.json().get("access")
            self.headers = {
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json"
            }
        else:
            self.token = None
            self.headers = {}

    @task(3)
    def view_all_batches(self):
        """View all batches (admin only)"""
        self.client.get(
            "/api/reimbursements/batches/?page_size=100",
            headers=self.headers,
            name="Admin - All Batches"
        )

    @task(2)
    def view_failed_tasks(self):
        """View failed processing tasks"""
        self.client.get(
            "/api/reimbursements/dashboard/stats/",
            headers=self.headers,
            name="Admin - Failed Tasks"
        )

    @task(1)
    def bulk_approve(self):
        """Bulk approve records"""
        # Simulate bulk approval
        record_ids = [f"00000000-0000-0000-0000-{str(i).zfill(12)}" for i in range(50)]

        self.client.post(
            "/api/reimbursements/records/approve/",
            headers=self.headers,
            json={"record_ids": record_ids},
            name="Admin - Bulk Approve"
        )
