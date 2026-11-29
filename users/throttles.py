"""
users/throttles.py — Authentication and Security Throttles
===========================================================
Defines scoped rate-limiting throttles for login, registration, and password reset.
Dynamically respects Django settings overrides for testing and runtime environment configuration.
"""

from django.conf import settings
from rest_framework.settings import api_settings
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class ScopedDynamicAnonThrottle(AnonRateThrottle):
    """Anon throttle that dynamically reads rates from Django REST_FRAMEWORK settings."""

    def get_rate(self):
        rf_settings = getattr(settings, 'REST_FRAMEWORK', {})
        rates = rf_settings.get('DEFAULT_THROTTLE_RATES', {})
        if self.scope in rates:
            return rates[self.scope]
        return api_settings.DEFAULT_THROTTLE_RATES.get(self.scope, '10/minute')


class LoginRateThrottle(ScopedDynamicAnonThrottle):
    """Throttles brute-force login attempts by IP address."""
    scope = 'login'


class RegisterRateThrottle(ScopedDynamicAnonThrottle):
    """Throttles automated registration attempts by IP address."""
    scope = 'register'


class PasswordResetRateThrottle(ScopedDynamicAnonThrottle):
    """Throttles password reset requests to prevent email bombing."""
    scope = 'password_reset'


class SensitiveActionRateThrottle(UserRateThrottle):
    """Throttles high-frequency sensitive user operations."""
    scope = 'sensitive_action'

    def get_rate(self):
        rf_settings = getattr(settings, 'REST_FRAMEWORK', {})
        rates = rf_settings.get('DEFAULT_THROTTLE_RATES', {})
        if self.scope in rates:
            return rates[self.scope]
        return api_settings.DEFAULT_THROTTLE_RATES.get(self.scope, '30/minute')
