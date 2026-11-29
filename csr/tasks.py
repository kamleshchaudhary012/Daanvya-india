"""
csr/tasks.py — Celery Tasks for Corporate CSR Module
=====================================================
Asynchronous background tasks for CSR bilateral notification emails.
Enforces bounded retries, exponential backoff, and idempotency safeguards.
"""

import logging
from typing import Dict, Any, Optional
from celery import shared_task
from django.conf import settings
from django.core.cache import cache
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

logger = logging.getLogger('csr.tasks')


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=30,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=300,
    retry_jitter=True,
)
def send_csr_email_task(
    self,
    recipient_email: str,
    subject: str,
    template_base_name: str,
    context: Dict[str, Any],
    idempotency_key: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Renders and dispatches a multi-part CSR notification email asynchronously.
    Guarantees idempotency when an idempotency_key is provided.
    """
    if not recipient_email or not recipient_email.strip():
        logger.warning("send_csr_email_task skipped: Empty recipient email.")
        return {"success": False, "skipped": True, "reason": "Empty recipient email."}

    # Idempotency check: prevent duplicate dispatch within 24 hours
    if idempotency_key:
        cache_key = f"idemp_csr_email_{idempotency_key}"
        # cache.add returns False if the key already exists
        if not cache.add(cache_key, "dispatched", timeout=86400):
            logger.info("send_csr_email_task skipped duplicate execution. Key=%s", idempotency_key)
            return {"success": True, "duplicate": True, "idempotency_key": idempotency_key}

    from_email = getattr(settings, "DEFAULT_FROM_EMAIL", "DAANVYA INDIA <noreply@daanvya.org>")

    try:
        html_template = f"emails/csr/{template_base_name}.html"
        txt_template = f"emails/csr/{template_base_name}.txt"

        html_body = render_to_string(html_template, context)
        text_body = render_to_string(txt_template, context)

        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_body,
            from_email=from_email,
            to=[recipient_email.strip()],
        )
        msg.attach_alternative(html_body, "text/html")
        msg.send(fail_silently=False)

        logger.info(
            "send_csr_email_task delivered. Subject='%s', Recipient='%s', TaskId=%s",
            subject,
            recipient_email,
            self.request.id,
        )
        return {
            "success": True,
            "recipient": recipient_email.strip(),
            "subject": subject,
            "template": template_base_name,
            "task_id": self.request.id,
        }
    except Exception as exc:
        logger.error(
            "send_csr_email_task failed attempt %s/%s. Subject='%s', Recipient='%s', Error=%s",
            self.request.retries + 1,
            self.max_retries + 1,
            subject,
            recipient_email,
            str(exc),
        )
        # If max retries reached, do not re-raise to prevent infinite crash loop
        if self.request.retries >= self.max_retries:
            logger.error(
                "send_csr_email_task exhausted all %s retries for Recipient='%s'",
                self.max_retries,
                recipient_email,
            )
            return {
                "success": False,
                "error": str(exc),
                "recipient": recipient_email.strip(),
                "retries_exhausted": True,
            }
        raise exc

