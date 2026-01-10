"""
tests/load/spike_test.py
Spike testing configuration - sudden traffic increase
"""


class SpikeTestUser(HttpUser):
    """Simulates sudden spike in traffic"""

    wait_time = between(0.1, 0.5)  # Very short wait time

    def on_start(self):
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

    @task(20)
    def rapid_dashboard_access(self):
        """Rapid dashboard requests"""
        self.client.get(
            "/api/reimbursements/dashboard/stats/",
            headers=self.headers
        )

    @task(15)
    def rapid_list_access(self):
        """Rapid list requests"""
        self.client.get(
            "/api/reimbursements/batches/",
            headers=self.headers
        )

    @task(10)
    def rapid_record_access(self):
        """Rapid record requests"""
        self.client.get(
            "/api/reimbursements/records/",
            headers=self.headers
        )


# Run configurations
"""
# Normal load test
locust -f locustfile.py --users 100 --spawn-rate 10 --run-time 10m

# Stress test with file uploads
locust -f stress_test.py --users 10 --spawn-rate 2 --run-time 5m

# Spike test
locust -f spike_test.py --users 500 --spawn-rate 100 --run-time 2m

# With web UI
locust -f locustfile.py --host=http://localhost:8000
"""