"""
DaanProject/__init__.py
Ensures the Celery app is loaded when Django starts so that @shared_task will use it.
"""

from .celery import app as celery_app

__all__ = ('celery_app',)

