import uuid
from unittest.mock import patch, MagicMock
from django.test import TestCase, override_settings
from DaanProject.celery import app as celery_app
from csr.tasks import send_csr_email_task
from campaigns.tasks import send_receipt_email_task


class CeleryTaskQueueTests(TestCase):
    """
    Automated Test Suite for Phase 10:
    Celery + Redis Task Queue Setup, Task Discovery,
    Eager Execution, Retry Configuration, and Error Handling.
    """

    def test_celery_app_configuration(self):
        """Verify Celery application initialization, settings namespace, and task protocols."""
        self.assertIsNotNone(celery_app)
        self.assertEqual(celery_app.main, 'DaanProject')
        self.assertEqual(celery_app.conf.task_serializer, 'json')
        self.assertEqual(celery_app.conf.result_serializer, 'json')
        self.assertIn('json', celery_app.conf.accept_content)
        self.assertTrue(celery_app.conf.task_always_eager)

    def test_task_discovery_and_registration(self):
        """Verify critical background tasks are discovered and registered with Celery."""
        registered_tasks = celery_app.tasks
        self.assertIn('csr.tasks.send_csr_email_task', registered_tasks)
        self.assertIn('campaigns.tasks.send_receipt_email_task', registered_tasks)

    def test_csr_email_task_retry_configuration(self):
        """Verify retry and backoff parameters on send_csr_email_task."""
        self.assertEqual(send_csr_email_task.max_retries, 3)
        self.assertEqual(send_csr_email_task.default_retry_delay, 30)
        self.assertTrue(send_csr_email_task.retry_backoff)

    def test_receipt_email_task_retry_configuration(self):
        """Verify retry and backoff parameters on send_receipt_email_task."""
        self.assertEqual(send_receipt_email_task.max_retries, 3)
        self.assertEqual(send_receipt_email_task.default_retry_delay, 60)
        self.assertTrue(send_receipt_email_task.retry_backoff)

    @patch('csr.tasks.render_to_string')
    def test_csr_email_task_eager_execution(self, mock_render):
        """Verify eager execution of send_csr_email_task dispatches email cleanly."""
        from django.core import mail
        mail.outbox = []
        mock_render.return_value = 'Test email content'

        result = send_csr_email_task.apply(
            args=['test_partner@example.com', 'Test Subject', 'test_template', {'key': 'val'}]
        )

        self.assertTrue(result.successful())
        output = result.result
        self.assertTrue(output['success'])
        self.assertEqual(output['recipient'], 'test_partner@example.com')
        self.assertEqual(output['subject'], 'Test Subject')
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, 'Test Subject')
        self.assertIn('test_partner@example.com', mail.outbox[0].to)

    def test_receipt_email_task_eager_execution_nonexistent_id(self):
        """Verify receipt task handles non-existent donation ID gracefully without crash."""
        random_id = str(uuid.uuid4())
        result = send_receipt_email_task.apply(args=[random_id])

        self.assertTrue(result.successful())
        output = result.result
        self.assertFalse(output['success'])
        self.assertIn('Monetary donation not found', output['message'])
