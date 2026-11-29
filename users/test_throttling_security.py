"""
Phase 10 — Authentication Throttling & Rate Limiting Security Tests
===================================================================
Verifies that authentication endpoints enforce rate limiting against brute force,
return standard HTTP 429 Too Many Requests responses, public endpoints remain accessible,
and protected endpoints reject unauthenticated requests.
"""

from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model

User = get_user_model()


@override_settings(
    REST_FRAMEWORK={
        'DEFAULT_AUTHENTICATION_CLASSES': [
            'rest_framework_simplejwt.authentication.JWTAuthentication',
            'rest_framework.authentication.SessionAuthentication',
        ],
        'DEFAULT_PERMISSION_CLASSES': [
            'rest_framework.permissions.IsAuthenticated',
        ],
        'DEFAULT_THROTTLE_CLASSES': [
            'rest_framework.throttling.AnonRateThrottle',
            'rest_framework.throttling.UserRateThrottle',
        ],
        'DEFAULT_THROTTLE_RATES': {
            'anon': '100/minute',
            'user': '500/minute',
            'login': '3/minute',
            'register': '3/minute',
            'password_reset': '2/minute',
        },
    }
)
class TestAuthenticationThrottling(APITestCase):

    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            email='rate_test@daanvya.org',
            password='SecurePassword123!',
            role=User.Role.DONOR,
        )
        self.login_url = reverse('auth_login')
        self.register_url = reverse('auth_register')
        self.password_reset_url = reverse('auth_password_reset')
        self.me_url = reverse('auth_me')

    def tearDown(self):
        cache.clear()

    def test_01_login_throttling_returns_429(self):
        """Repeated login attempts trigger 429 Too Many Requests when rate limit is exceeded."""
        payload = {'email': 'rate_test@daanvya.org', 'password': 'WrongPassword!'}
        # 3 allowed per minute
        for _ in range(3):
            res = self.client.post(self.login_url, payload)
            self.assertIn(res.status_code, [status.HTTP_401_UNAUTHORIZED, status.HTTP_200_OK])

        # 4th request must be throttled
        throttled_res = self.client.post(self.login_url, payload)
        self.assertEqual(throttled_res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertIn('throttled', throttled_res.data['detail'].lower())

    def test_02_registration_throttling_returns_429(self):
        """Automated bulk registration attempts trigger 429 Too Many Requests."""
        for i in range(3):
            payload = {
                'email': f'reg_user_{i}@example.com',
                'password': 'StrongPassword123!',
                'password_confirm': 'StrongPassword123!',
                'role': 'DONOR',
            }
            res = self.client.post(self.register_url, payload)
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        # 4th registration request must be throttled
        throttled_payload = {
            'email': 'reg_user_excess@example.com',
            'password': 'StrongPassword123!',
            'password_confirm': 'StrongPassword123!',
            'role': 'DONOR',
        }
        res_throttled = self.client.post(self.register_url, throttled_payload)
        self.assertEqual(res_throttled.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_03_password_reset_throttling_returns_429(self):
        """Repeated password reset requests trigger 429 to prevent email spamming."""
        payload = {'email': 'rate_test@daanvya.org'}
        # 2 allowed per minute
        for _ in range(2):
            res = self.client.post(self.password_reset_url, payload)
            self.assertEqual(res.status_code, status.HTTP_200_OK)

        # 3rd request must be throttled
        throttled_res = self.client.post(self.password_reset_url, payload)
        self.assertEqual(throttled_res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_04_public_endpoints_accessible_to_anonymous_users(self):
        """Public registration and login endpoints remain accessible to unauthenticated users."""
        payload = {
            'email': 'new_public_user@example.com',
            'password': 'StrongPassword123!',
            'password_confirm': 'StrongPassword123!',
            'role': 'DONOR',
        }
        res = self.client.post(self.register_url, payload)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_05_protected_endpoints_reject_unauthenticated_requests(self):
        """Protected profile endpoint rejects unauthenticated request with 401."""
        res = self.client.get(self.me_url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_06_authenticated_users_retain_access(self):
        """Authenticated users successfully access protected endpoints."""
        self.client.force_authenticate(user=self.user)
        res = self.client.get(self.me_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['email'], 'rate_test@daanvya.org')

