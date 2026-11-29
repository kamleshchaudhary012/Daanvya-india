"""
DaanProject/celery.py — Celery Application Initialization
==========================================================
Configures Celery distributed task queue for DAANVYA INDIA.
Autodiscovers tasks across all installed Django applications.
"""

import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'DaanProject.settings')

app = Celery('DaanProject')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Diagnostic task for verifying Celery worker health."""
    print(f'Celery Debug Task: {self.request.id}')

