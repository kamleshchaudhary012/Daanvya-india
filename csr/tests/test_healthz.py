"""
Tests for Platform Health Check Endpoint
========================================
Validates that /healthz/ endpoint returns 200 OK with database connectivity status.
"""

from django.test import TestCase, Client


class HealthCheckTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_healthz_endpoint_returns_200_ok(self):
        response = self.client.get('/healthz/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "connected"})

