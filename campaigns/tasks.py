import logging
from celery import shared_task
from campaigns.tax_receipt_service import TaxReceiptService

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    name='campaigns.tasks.send_receipt_email_task',
    max_retries=3,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
)
def send_receipt_email_task(self, donation_id: str, is_manual: bool = False):
    """
    Asynchronous Celery background task for 80G tax receipt PDF generation and email delivery.
    Guarantees:
    - Bounded retries (max 3) with exponential backoff.
    - Idempotency protection via TaxReceiptService.
    - Safe logging with masked donor details (never exposes raw PAN).
    - Financial invariance: email delivery failure never impacts monetary donation transaction.
    """
    logger.info(
        "Celery task [send_receipt_email_task] started: donation_id=%s, manual=%s, retry_attempt=%s",
        donation_id, is_manual, self.request.retries
    )
    try:
        result = TaxReceiptService.send_receipt_email(donation_id, is_manual=is_manual)
        if not result.get('success') and not result.get('already_sent'):
            msg = result.get('message', 'Email delivery returned failure status')
            logger.warning(
                "Celery task [send_receipt_email_task] email send returned non-success for donation_id=%s: %s",
                donation_id, msg
            )
        else:
            logger.info(
                "Celery task [send_receipt_email_task] completed successfully for donation_id=%s (already_sent=%s)",
                donation_id, result.get('already_sent', False)
            )
        return result
    except Exception as exc:
        logger.error(
            "Celery task [send_receipt_email_task] encountered unexpected exception for donation_id=%s: %s",
            donation_id, str(exc), exc_info=True
        )
        raise self.retry(exc=exc)

