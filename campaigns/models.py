import os
import uuid
import datetime
import random
import string
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from ngo.models import NGOProfile


def campaign_cover_path(instance, filename):
    return f'campaign_covers/{filename}'


def distribution_proof_path(instance, filename):
    return f'distribution_proofs/{filename}'


def generate_monetary_receipt_number():
    date_str = datetime.date.today().strftime('%Y%m%d')
    rand_str = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f'DG-M-{date_str}-{rand_str}'


class MonetaryDonation(models.Model):
    class Status(models.TextChoices):
        PENDING   = 'PENDING',   _('Pending Payment')
        SUCCESS   = 'SUCCESS',   _('Payment Successful')
        FAILED    = 'FAILED',    _('Payment Failed')
        CANCELLED = 'CANCELLED', _('Payment Cancelled')
        REFUNDED  = 'REFUNDED',  _('Refunded')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    donor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='monetary_donations',
        db_index=True,
        help_text=_('Authenticated donor who initiated this monetary contribution.'),
    )
    ngo = models.ForeignKey(
        'ngo.NGOProfile',
        on_delete=models.PROTECT,
        related_name='monetary_donations',
        null=True,
        blank=True,
        db_index=True,
        help_text=_('Target NGO receiving this monetary contribution.'),
    )
    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.SET_NULL,
        related_name='monetary_donations',
        null=True,
        blank=True,
        db_index=True,
        help_text=_('Target project receiving this monetary contribution, if applicable.'),
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('10.00'))],
        help_text=_('Validated monetary donation amount in INR (minimum ₹10.00).'),
    )
    currency = models.CharField(
        max_length=10,
        default='INR',
        help_text=_('Currency code (e.g. INR).'),
    )
    receipt_number = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        help_text=_('Human-readable unique donation receipt reference (e.g. DG-M-YYYYMMDD-XXXXX).'),
    )
    pan_number = models.CharField(
        max_length=10,
        blank=True,
        default='',
        help_text=_('Donor PAN for tax compliance (stored securely).'),
    )
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
        help_text=_('Status of the monetary donation.'),
    )
    paid_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text=_('Timestamp when payment was successfully verified.'),
    )
    is_anonymous = models.BooleanField(
        default=False,
        help_text=_('Whether donor chose to keep their identity anonymous to the public.'),
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Monetary Donation')
        verbose_name_plural = _('Monetary Donations')
        ordering = ['-created_at']

    def __init__(self, *args, **kwargs):
        if 'campaign' in kwargs:
            camp = kwargs.pop('campaign')
            if camp:
                if hasattr(camp, 'organization'):
                    kwargs.setdefault('ngo', camp.organization)
                    kwargs.setdefault('project', camp)
                elif hasattr(camp, 'ngo'):
                    kwargs.setdefault('ngo', camp.ngo)
                    kwargs.setdefault('project', camp)
        super().__init__(*args, **kwargs)

    @property
    def campaign(self):
        return self.project

    @campaign.setter
    def campaign(self, value):
        self.project = value
        if value:
            if hasattr(value, 'organization') and not self.ngo_id:
                self.ngo = value.organization
            elif hasattr(value, 'ngo') and not self.ngo_id:
                self.ngo = value.ngo

    @property
    def campaign_id(self):
        return self.project_id

    def __str__(self):
        return f'{self.receipt_number} — ₹{self.amount} ({self.status})'


class PaymentTransaction(models.Model):
    class Gateway(models.TextChoices):
        RAZORPAY = 'RAZORPAY', _('Razorpay')

    class Status(models.TextChoices):
        ORDER_CREATED        = 'ORDER_CREATED',        _('Order Created')
        PAYMENT_ATTEMPTED    = 'PAYMENT_ATTEMPTED',    _('Payment Attempted')
        VERIFICATION_PENDING = 'VERIFICATION_PENDING', _('Verification Pending')
        SUCCESS              = 'SUCCESS',              _('Success')
        FAILED               = 'FAILED',               _('Failed')
        CANCELLED            = 'CANCELLED',            _('Cancelled')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    donation = models.ForeignKey(
        MonetaryDonation,
        on_delete=models.CASCADE,
        related_name='transactions',
        db_index=True,
    )
    donor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='payment_transactions',
        db_index=True,
    )
    gateway = models.CharField(
        max_length=30,
        choices=Gateway.choices,
        default=Gateway.RAZORPAY,
    )
    gateway_order_id = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        help_text=_('Gateway-provided order ID (e.g. order_xxx).'),
    )
    gateway_payment_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        unique=True,
        db_index=True,
        help_text=_('Gateway-provided payment ID (e.g. pay_xxx).'),
    )
    gateway_signature = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text=_('Gateway cryptographic verification signature.'),
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('10.00'))],
    )
    currency = models.CharField(
        max_length=10,
        default='INR',
    )
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.ORDER_CREATED,
        db_index=True,
    )
    error_code = models.CharField(max_length=100, blank=True, default='')
    error_description = models.TextField(blank=True, default='')
    gateway_response_payload = models.JSONField(blank=True, default=dict)
    idempotency_key = models.CharField(max_length=100, blank=True, default='', db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Payment Transaction')
        verbose_name_plural = _('Payment Transactions')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.gateway} {self.gateway_order_id} — ₹{self.amount} ({self.status})'


class GatewayWebhookEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_id = models.CharField(max_length=100, unique=True, db_index=True)
    event_type = models.CharField(max_length=100, db_index=True)
    gateway = models.CharField(max_length=30, default='RAZORPAY')
    payload = models.JSONField(default=dict)
    is_processed = models.BooleanField(default=False)
    processed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Gateway Webhook Event')
        verbose_name_plural = _('Gateway Webhook Events')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.gateway} Webhook {self.event_id} ({self.event_type}) - Processed: {self.is_processed}'


class TaxReceiptRecord(models.Model):
    class ReceiptType(models.TextChoices):
        EIGHTY_G = 'EIGHTY_G', _('80G Tax Exemption Receipt')
        STANDARD = 'STANDARD', _('Standard Payment Receipt')

    class Status(models.TextChoices):
        ISSUED    = 'ISSUED',    _('Issued')
        CANCELLED = 'CANCELLED', _('Cancelled')
        REVOKED   = 'REVOKED',   _('Revoked')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    donation = models.OneToOneField(
        MonetaryDonation,
        on_delete=models.PROTECT,
        related_name='tax_receipt',
        db_index=True,
    )
    receipt_number = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        help_text=_('Authoritative unique receipt number corresponding to donation.'),
    )
    receipt_type = models.CharField(
        max_length=20,
        choices=ReceiptType.choices,
        default=ReceiptType.STANDARD,
        db_index=True,
    )
    financial_year = models.CharField(
        max_length=15,
        help_text=_('Indian Financial Year e.g. FY 2026-27.'),
    )

    # Immutable Snapshot Fields
    donor_name_snapshot = models.CharField(max_length=255)
    donor_pan_masked_snapshot = models.CharField(max_length=10, blank=True, default='')
    donor_email_snapshot = models.CharField(max_length=255)
    ngo_legal_name_snapshot = models.CharField(max_length=255)
    ngo_pan_snapshot = models.CharField(max_length=10)
    ngo_80g_number_snapshot = models.CharField(max_length=50, blank=True, default='')
    ngo_80g_validity_snapshot = models.DateField(null=True, blank=True)
    ngo_12a_number_snapshot = models.CharField(max_length=50, blank=True, default='')
    ngo_darpan_id_snapshot = models.CharField(max_length=50, blank=True, default='')
    ngo_address_snapshot = models.TextField(blank=True, default='')
    campaign_title_snapshot = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text=_('Snapshot of project or purpose title at issuance.'),
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    amount_in_words = models.CharField(max_length=255)
    payment_gateway_ref_snapshot = models.CharField(max_length=100, blank=True, default='')
    donation_paid_at_snapshot = models.DateTimeField(null=True, blank=True)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ISSUED,
        db_index=True,
    )
    issued_at = models.DateTimeField(auto_now_add=True)
    document_hash = models.CharField(
        max_length=64,
        blank=True,
        default='',
        help_text=_('SHA-256 integrity hash of verified receipt document.'),
    )
    pdf_file = models.FileField(
        upload_to='tax_receipts/%Y/%m/',
        null=True,
        blank=True,
        help_text=_('Rendered receipt PDF file.'),
    )
    download_count = models.PositiveIntegerField(
        default=0,
        help_text=_('Number of times this receipt PDF has been downloaded.'),
    )
    last_downloaded_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text=_('Timestamp of the most recent download.'),
    )
    email_sent = models.BooleanField(
        default=False,
        help_text=_('Whether official receipt email has been dispatched.'),
    )
    email_send_count = models.PositiveIntegerField(
        default=0,
        help_text=_('Total count of receipt email dispatches (automatic + manual).'),
    )
    last_email_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text=_('Timestamp of most recent receipt email delivery.'),
    )
    last_email_error = models.TextField(
        blank=True,
        default='',
        help_text=_('Error message if the latest email dispatch attempt failed.'),
    )

    class Meta:
        verbose_name = _('Tax Receipt Record')
        verbose_name_plural = _('Tax Receipt Records')
        ordering = ['-issued_at']

    def __str__(self):
        return f'{self.receipt_type} {self.receipt_number} — ₹{self.amount} ({self.status})'


def validate_form10be_pdf(value):
    """
    Validates uploaded Form 10BE certificate file:
    - Maximum 5 MB file size.
    - PDF extension only.
    - Genuine PDF binary magic bytes (%PDF-).
    """
    ext = os.path.splitext(value.name)[1].lower()
    if ext != '.pdf':
        raise ValidationError(_('Unsupported file format. Only official PDF certificates (.pdf) are accepted.'))

    if value.size > 5 * 1024 * 1024:
        raise ValidationError(_('Form 10BE certificate file size cannot exceed 5 MB.'))

    # Read binary magic bytes
    try:
        current_pos = value.tell() if hasattr(value, 'tell') else 0
        value.seek(0)
        header = value.read(5)
        value.seek(current_pos)
        if not header.startswith(b'%PDF'):
            raise ValidationError(_('The uploaded file is not a valid PDF document.'))
    except Exception as e:
        if isinstance(e, ValidationError):
            raise
        raise ValidationError(_('Unable to verify PDF integrity. Please upload a valid PDF document.'))


def form_10be_upload_path(instance, filename):
    """
    Stores Form 10BE certificate with randomized UUID path:
    form_10be_certificates/{ngo_id}/{financial_year}/{uuid}.pdf
    Original filename is NEVER used as storage path for security.
    """
    fy_clean = str(instance.financial_year).replace(' ', '_').replace('/', '_')
    return f'form_10be_certificates/{instance.ngo_id}/{fy_clean}/{uuid.uuid4()}.pdf'


class Form10BECertificate(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    donation = models.OneToOneField(
        MonetaryDonation,
        on_delete=models.PROTECT,
        related_name='form_10be',
        help_text=_('The verified Section 80G monetary donation this Form 10BE belongs to.'),
    )
    ngo = models.ForeignKey(
        'ngo.NGOProfile',
        on_delete=models.PROTECT,
        related_name='form_10be_certificates',
        help_text=_('The issuing NGO that uploaded this official certificate.'),
    )
    donor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='donor_form_10be_certificates',
        help_text=_('The authenticated donor who received this certificate.'),
    )
    financial_year = models.CharField(
        max_length=20,
        db_index=True,
        help_text=_('Financial Year for which the certificate was issued (e.g. FY 2026-27).'),
    )
    certificate_number = models.CharField(
        max_length=100,
        db_index=True,
        help_text=_('Official Form 10BE Certificate / Acknowledgement Number from ITD.'),
    )
    pdf_file = models.FileField(
        upload_to=form_10be_upload_path,
        validators=[validate_form10be_pdf],
        help_text=_('Official Form 10BE PDF. Stored securely with randomized UUID path.'),
    )
    original_filename = models.CharField(
        max_length=255,
        help_text=_('Original filename as uploaded by NGO (display metadata only).'),
    )
    file_size_bytes = models.PositiveIntegerField(
        help_text=_('Server-computed file size in bytes.'),
    )
    document_hash = models.CharField(
        max_length=64,
        help_text=_('SHA-256 integrity checksum of the certificate PDF.'),
    )
    uploaded_at = models.DateTimeField(
        auto_now_add=True,
        help_text=_('Timestamp when certificate was uploaded.'),
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='+',
        help_text=_('User account that uploaded this certificate.'),
    )
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text=_('Whether this certificate is the active version.'),
    )
    download_count = models.PositiveIntegerField(
        default=0,
        help_text=_('Number of times this Form 10BE PDF has been downloaded.'),
    )
    last_downloaded_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text=_('Timestamp of the most recent download.'),
    )
    notification_sent = models.BooleanField(
        default=False,
        db_index=True,
        help_text=_('Whether donor notification email has been dispatched.'),
    )
    notification_send_count = models.PositiveIntegerField(
        default=0,
        help_text=_('Total count of notification email dispatches (initial + revision).'),
    )
    last_notification_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text=_('Timestamp of most recent notification email delivery.'),
    )
    last_notification_error = models.TextField(
        blank=True,
        default='',
        help_text=_('Error message if the latest notification dispatch attempt failed.'),
    )

    class Meta:
        verbose_name = _('Form 10BE Certificate')
        verbose_name_plural = _('Form 10BE Certificates')
        ordering = ['-uploaded_at']

    def __str__(self):
        return f'Form 10BE {self.certificate_number} — {self.donation.receipt_number} ({self.financial_year})'
