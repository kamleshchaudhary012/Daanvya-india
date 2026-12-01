import re
from decimal import Decimal, InvalidOperation
from rest_framework import serializers
from django.utils.translation import gettext_lazy as _
from campaigns.models import (
    MonetaryDonation,
    PaymentTransaction,
    TaxReceiptRecord,
    Form10BECertificate,
    validate_form10be_pdf,
    generate_monetary_receipt_number,
)
from ngo.models import NGOProfile
from projects.models import Project

PAN_REGEX = re.compile(r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$')


class MonetaryContributionValidationSerializer(serializers.Serializer):
    amount = serializers.CharField(
        required=True,
        error_messages={'required': _('Contribution amount is required.')},
    )
    project = serializers.UUIDField(required=False, allow_null=True)
    campaign = serializers.UUIDField(required=False, allow_null=True)
    ngo = serializers.UUIDField(required=False, allow_null=True)
    pan_number = serializers.CharField(required=False, allow_blank=True, max_length=10)
    idempotency_key = serializers.CharField(required=False, allow_blank=True, max_length=64)

    def validate_amount(self, value):
        if value is None or str(value).strip() == '':
            raise serializers.ValidationError(_('Minimum monetary contribution amount is ₹10.'))

        val_str = str(value).strip()
        if not re.match(r'^\d+(\.\d{1,2})?$', val_str):
            raise serializers.ValidationError(_('Minimum monetary contribution amount is ₹10.'))

        try:
            amt = Decimal(val_str)
        except (InvalidOperation, TypeError, ValueError):
            raise serializers.ValidationError(_('Minimum monetary contribution amount is ₹10.'))

        if amt < Decimal('10.00'):
            raise serializers.ValidationError(_('Minimum monetary contribution amount is ₹10.'))

        if amt > Decimal('100000000.00'):
            raise serializers.ValidationError(_('Contribution amount exceeds allowable single transaction limit.'))

        return amt.quantize(Decimal('0.01'))

    def validate_pan_number(self, value):
        if not value:
            return ''
        cleaned = value.strip().upper()
        if not PAN_REGEX.match(cleaned):
            raise serializers.ValidationError(_('Enter a valid 10-character PAN format (e.g. ABCDE1234F).'))
        return cleaned

    def validate(self, data):
        project_id = data.get('project')
        campaign_id = data.get('campaign')
        ngo_id = data.get('ngo')

        target_id = project_id or campaign_id

        if target_id:
            # Check if target_id corresponds to a Project
            project = Project.objects.select_related('organization').filter(pk=target_id).first()
            if project:
                if project.status not in [Project.Status.APPROVED, Project.Status.COMPLETED] or not project.is_active:
                    raise serializers.ValidationError({
                        'project': _('The specified project is not currently active for contributions.')
                    })
                if project.ngo.status != NGOProfile.Status.APPROVED or not project.ngo.is_active:
                    raise serializers.ValidationError({
                        'project': _('The organization running this project is not currently active or verified.')
                    })
                data['project_obj'] = project
                data['ngo_obj'] = project.ngo
                return data

            # Check if target_id corresponds directly to an NGO
            ngo = NGOProfile.objects.filter(pk=target_id).first()
            if ngo:
                if ngo.status != NGOProfile.Status.APPROVED or not ngo.is_active:
                    raise serializers.ValidationError({
                        'ngo': _('The specified NGO is not currently active or verified.')
                    })
                data['ngo_obj'] = ngo
                data['project_obj'] = None
                return data

            # If neither project nor NGO was found by ID
            raise serializers.ValidationError({'project': _('The specified project or organization does not exist.')})

        elif ngo_id:
            try:
                ngo = NGOProfile.objects.get(pk=ngo_id)
            except NGOProfile.DoesNotExist:
                raise serializers.ValidationError({'ngo': _('The specified NGO does not exist.')})

            if ngo.status != NGOProfile.Status.APPROVED or not ngo.is_active:
                raise serializers.ValidationError({
                    'ngo': _('The specified NGO is not currently active or verified.')
                })

            data['ngo_obj'] = ngo
            data['project_obj'] = Project.objects.filter(
                organization=ngo,
                status=Project.Status.VERIFIED
            ).order_by('-created_at').first()

        else:
            project = Project.objects.filter(
                status=Project.Status.VERIFIED,
                organization__status=NGOProfile.Status.APPROVED,
                organization__is_active=True
            ).order_by('-created_at').first()

            if project:
                data['project_obj'] = project
                data['ngo_obj'] = project.organization
            else:
                ngo = NGOProfile.objects.filter(status=NGOProfile.Status.APPROVED, is_active=True).first()
                if ngo:
                    data['ngo_obj'] = ngo
                    data['project_obj'] = None

        return data


class MonetaryDonationCreateOrderSerializer(serializers.Serializer):
    project = serializers.UUIDField(required=False, allow_null=True)
    campaign = serializers.UUIDField(required=False, allow_null=True)
    ngo = serializers.UUIDField(required=False, allow_null=True)
    amount = serializers.CharField(required=True)
    pan_number = serializers.CharField(required=False, allow_blank=True, max_length=10)
    is_anonymous = serializers.BooleanField(required=False, default=False)
    idempotency_key = serializers.CharField(required=False, allow_blank=True, max_length=100)

    def validate_amount(self, value):
        if value is None or str(value).strip() == '':
            raise serializers.ValidationError(_('Minimum monetary contribution amount is ₹10.'))

        val_str = str(value).strip()
        if not re.match(r'^\d+(\.\d{1,2})?$', val_str):
            raise serializers.ValidationError(_('Minimum monetary contribution amount is ₹10.'))

        try:
            amt = Decimal(val_str)
        except (InvalidOperation, TypeError, ValueError):
            raise serializers.ValidationError(_('Minimum monetary contribution amount is ₹10.'))

        if amt < Decimal('10.00'):
            raise serializers.ValidationError(_('Minimum monetary contribution amount is ₹10.'))

        if amt > Decimal('100000000.00'):
            raise serializers.ValidationError(_('Contribution amount exceeds allowable single transaction limit.'))

        return amt.quantize(Decimal('0.01'))

    def validate_pan_number(self, value):
        if not value:
            return ''
        cleaned = value.strip().upper()
        if not PAN_REGEX.match(cleaned):
            raise serializers.ValidationError(_('Enter a valid 10-character PAN format (e.g. ABCDE1234F).'))
        return cleaned

    def validate(self, data):
        project_id = data.get('project')
        campaign_id = data.get('campaign')
        ngo_id = data.get('ngo')

        target_id = project_id or campaign_id

        if target_id:
            project = Project.objects.select_related('organization').filter(pk=target_id).first()
            if project:
                if project.status not in [Project.Status.APPROVED, Project.Status.COMPLETED] or not project.is_active:
                    raise serializers.ValidationError({
                        'project': _('The specified project is not currently active for contributions.')
                    })
                if project.ngo.status != NGOProfile.Status.APPROVED or not project.ngo.is_active:
                    raise serializers.ValidationError({
                        'project': _('The organization running this project is not currently active or verified.')
                    })
                data['project_obj'] = project
                data['ngo_obj'] = project.ngo
                return data

            ngo = NGOProfile.objects.filter(pk=target_id).first()
            if ngo:
                if ngo.status != NGOProfile.Status.APPROVED or not ngo.is_active:
                    raise serializers.ValidationError({
                        'ngo': _('The specified NGO is not currently active or verified.')
                    })
                data['ngo_obj'] = ngo
                data['project_obj'] = None
                return data

            raise serializers.ValidationError({'project': _('The specified project or organization does not exist.')})

        elif ngo_id:
            try:
                ngo = NGOProfile.objects.get(pk=ngo_id)
            except NGOProfile.DoesNotExist:
                raise serializers.ValidationError({'ngo': _('The specified NGO does not exist.')})

            if ngo.status != NGOProfile.Status.APPROVED or not ngo.is_active:
                raise serializers.ValidationError({
                    'ngo': _('The specified NGO is not currently active or verified.')
                })

            data['ngo_obj'] = ngo
            data['project_obj'] = Project.objects.filter(
                organization=ngo,
                status=Project.Status.VERIFIED
            ).order_by('-created_at').first()

        else:
            project = Project.objects.filter(
                status=Project.Status.VERIFIED,
                organization__status=NGOProfile.Status.APPROVED,
                organization__is_active=True
            ).order_by('-created_at').first()

            if project:
                data['project_obj'] = project
                data['ngo_obj'] = project.organization
            else:
                ngo = NGOProfile.objects.filter(status=NGOProfile.Status.APPROVED, is_active=True).first()
                if not ngo:
                    raise serializers.ValidationError({
                        'ngo': _('A valid project or verified NGO must be specified for contributions.')
                    })
                data['ngo_obj'] = ngo
                data['project_obj'] = None

        return data


class MonetaryDonationVerifyPaymentSerializer(serializers.Serializer):
    donation_id = serializers.UUIDField(required=True)
    razorpay_order_id = serializers.CharField(required=True)
    razorpay_payment_id = serializers.CharField(required=True)
    razorpay_signature = serializers.CharField(required=True)


class MonetaryDonationReadSerializer(serializers.ModelSerializer):
    project_title = serializers.SerializerMethodField()
    campaign_title = serializers.SerializerMethodField()
    campaign_slug = serializers.SerializerMethodField()
    ngo_name = serializers.SerializerMethodField()
    pan_masked = serializers.SerializerMethodField()
    has_form_10be = serializers.SerializerMethodField()
    form_10be_certificate_number = serializers.SerializerMethodField()
    gateway_transaction_reference = serializers.SerializerMethodField()
    gateway_order_reference = serializers.SerializerMethodField()
    tax_receipt_status = serializers.SerializerMethodField()
    tax_receipt_sha256 = serializers.SerializerMethodField()
    verification_source = serializers.SerializerMethodField()
    settlement_status = serializers.SerializerMethodField()
    settlement_status_display = serializers.SerializerMethodField()
    fund_utilization_notice = serializers.SerializerMethodField()

    class Meta:
        model = MonetaryDonation
        fields = [
            'id',
            'receipt_number',
            'amount',
            'currency',
            'status',
            'paid_at',
            'ngo',
            'project',
            'project_title',
            'campaign_title',
            'campaign_slug',
            'ngo_name',
            'pan_masked',
            'has_form_10be',
            'form_10be_certificate_number',
            'gateway_transaction_reference',
            'gateway_order_reference',
            'tax_receipt_status',
            'tax_receipt_sha256',
            'verification_source',
            'settlement_status',
            'settlement_status_display',
            'fund_utilization_notice',
            'is_anonymous',
            'created_at',
        ]
        read_only_fields = fields

    def get_project_title(self, obj):
        if obj.project:
            return obj.project.title
        if obj.ngo:
            return getattr(obj.ngo, 'display_name', getattr(obj.ngo, 'legal_name', 'General Social Impact'))
        return 'General Social Impact'

    def get_campaign_title(self, obj):
        return self.get_project_title(obj)

    def get_campaign_slug(self, obj):
        if obj.project:
            return str(obj.project.id)
        return ''

    def get_ngo_name(self, obj):
        ngo = obj.ngo or (obj.project.ngo if obj.project else None)
        if ngo:
            return getattr(ngo, 'display_name', getattr(ngo, 'legal_name', ''))
        return ''

    def get_pan_masked(self, obj):
        if obj.pan_number and len(obj.pan_number) == 10:
            return f'******{obj.pan_number[-4:]}'
        return None

    def get_has_form_10be(self, obj):
        return hasattr(obj, 'form_10be') and getattr(obj.form_10be, 'is_active', False)

    def get_form_10be_certificate_number(self, obj):
        if hasattr(obj, 'form_10be') and getattr(obj.form_10be, 'is_active', False):
            return obj.form_10be.certificate_number
        return None

    def get_gateway_transaction_reference(self, obj):
        tx = obj.transactions.first()
        return tx.gateway_payment_id if tx and tx.gateway_payment_id else None

    def get_gateway_order_reference(self, obj):
        tx = obj.transactions.first()
        return tx.gateway_order_id if tx and tx.gateway_order_id else None

    def get_tax_receipt_status(self, obj):
        if hasattr(obj, 'tax_receipt') and obj.tax_receipt:
            return obj.tax_receipt.status
        return 'ISSUED' if obj.status == MonetaryDonation.Status.SUCCESS else 'NOT_ISSUED'

    def get_tax_receipt_sha256(self, obj):
        if hasattr(obj, 'tax_receipt') and obj.tax_receipt:
            return obj.tax_receipt.document_hash or None
        return None

    def get_verification_source(self, obj):
        if obj.status == MonetaryDonation.Status.SUCCESS:
            return 'RAZORPAY_HMAC_SHA256'
        return 'UNVERIFIED'

    def get_settlement_status(self, obj):
        return 'NOT_AVAILABLE_PENDING_VERIFICATION'

    def get_settlement_status_display(self, obj):
        return 'Settlement information not available / pending verification with payment gateway and NGO bank account'

    def get_fund_utilization_notice(self, obj):
        return 'Payment verified via payment gateway. NGO fund disbursement is tracked via verified project milestones.'


class Form10BEUploadSerializer(serializers.Serializer):
    certificate_number = serializers.CharField(
        max_length=100,
        required=True,
        error_messages={'required': _('Official Form 10BE Certificate / Acknowledgement Number is required.')}
    )
    file = serializers.FileField(
        required=True,
        validators=[validate_form10be_pdf],
        error_messages={'required': _('Form 10BE certificate PDF file is required.')}
    )

    def validate_certificate_number(self, value):
        val = str(value).strip()
        if not val:
            raise serializers.ValidationError(_('Certificate number cannot be blank.'))
        if any(c in val for c in ['\r', '\n', '\0']):
            raise serializers.ValidationError(_('Certificate number contains invalid control characters.'))
        return val


class Form10BECertificateReadSerializer(serializers.ModelSerializer):
    donation_id = serializers.UUIDField(source='donation.id', read_only=True)
    receipt_number = serializers.CharField(source='donation.receipt_number', read_only=True)

    class Meta:
        model = Form10BECertificate
        fields = [
            'id',
            'donation_id',
            'receipt_number',
            'financial_year',
            'certificate_number',
            'original_filename',
            'file_size_bytes',
            'document_hash',
            'uploaded_at',
            'is_active',
            'download_count',
            'last_downloaded_at',
            'notification_sent',
            'notification_send_count',
            'last_notification_sent_at',
        ]
        read_only_fields = fields


class NGOMonetaryDonationReadSerializer(serializers.ModelSerializer):
    project_title = serializers.SerializerMethodField()
    campaign_title = serializers.SerializerMethodField()
    campaign_slug = serializers.SerializerMethodField()
    donor_name = serializers.SerializerMethodField()

    class Meta:
        model = MonetaryDonation
        fields = [
            'id',
            'receipt_number',
            'amount',
            'currency',
            'status',
            'paid_at',
            'ngo',
            'project',
            'project_title',
            'campaign_title',
            'campaign_slug',
            'donor_name',
            'is_anonymous',
            'created_at',
        ]
        read_only_fields = fields

    def get_project_title(self, obj):
        if obj.project:
            return obj.project.title
        if obj.ngo:
            return getattr(obj.ngo, 'display_name', getattr(obj.ngo, 'legal_name', 'General Social Impact'))
        return 'General Social Impact'

    def get_campaign_title(self, obj):
        return self.get_project_title(obj)

    def get_campaign_slug(self, obj):
        if obj.project:
            return str(obj.project.id)
        return ''

    def get_donor_name(self, obj):
        if obj.is_anonymous:
            return 'Anonymous Donor'
        return obj.donor.full_name or obj.donor.email or 'Verified Donor'


class AdminMonetaryDonationReadSerializer(serializers.ModelSerializer):
    project_title = serializers.SerializerMethodField()
    campaign_title = serializers.SerializerMethodField()
    campaign_slug = serializers.SerializerMethodField()
    ngo_name = serializers.SerializerMethodField()
    donor_name = serializers.SerializerMethodField()
    donor_email = serializers.SerializerMethodField()
    gateway_order_id = serializers.SerializerMethodField()
    gateway_payment_id = serializers.SerializerMethodField()
    gateway_transaction_reference = serializers.SerializerMethodField()
    tax_receipt_status = serializers.SerializerMethodField()
    tax_receipt_sha256 = serializers.SerializerMethodField()
    verification_source = serializers.SerializerMethodField()
    settlement_status = serializers.SerializerMethodField()
    settlement_status_display = serializers.SerializerMethodField()
    has_form_10be = serializers.SerializerMethodField()
    form_10be_certificate_number = serializers.SerializerMethodField()

    class Meta:
        model = MonetaryDonation
        fields = [
            'id',
            'receipt_number',
            'amount',
            'currency',
            'status',
            'paid_at',
            'ngo',
            'project',
            'project_title',
            'campaign_title',
            'campaign_slug',
            'ngo_name',
            'donor_name',
            'donor_email',
            'is_anonymous',
            'gateway_order_id',
            'gateway_payment_id',
            'gateway_transaction_reference',
            'tax_receipt_status',
            'tax_receipt_sha256',
            'verification_source',
            'settlement_status',
            'settlement_status_display',
            'has_form_10be',
            'form_10be_certificate_number',
            'created_at',
        ]
        read_only_fields = fields

    def get_project_title(self, obj):
        if obj.project:
            return obj.project.title
        if obj.ngo:
            return getattr(obj.ngo, 'display_name', getattr(obj.ngo, 'legal_name', 'General Social Impact'))
        return 'General Social Impact'

    def get_campaign_title(self, obj):
        return self.get_project_title(obj)

    def get_campaign_slug(self, obj):
        if obj.project:
            return str(obj.project.id)
        return ''

    def get_ngo_name(self, obj):
        ngo = obj.ngo or (obj.project.ngo if obj.project else None)
        if ngo:
            return getattr(ngo, 'display_name', getattr(ngo, 'legal_name', ''))
        return ''

    def get_donor_name(self, obj):
        if obj.is_anonymous:
            return f"Anonymous ({obj.donor.full_name or obj.donor.email})"
        return obj.donor.full_name or obj.donor.email

    def get_donor_email(self, obj):
        return obj.donor.email

    def get_gateway_order_id(self, obj):
        tx = obj.transactions.first()
        return tx.gateway_order_id if tx else None

    def get_gateway_payment_id(self, obj):
        tx = obj.transactions.first()
        return tx.gateway_payment_id if tx else None

    def get_gateway_transaction_reference(self, obj):
        tx = obj.transactions.first()
        return tx.gateway_payment_id if tx and tx.gateway_payment_id else None

    def get_tax_receipt_status(self, obj):
        if hasattr(obj, 'tax_receipt') and obj.tax_receipt:
            return obj.tax_receipt.status
        return 'ISSUED' if obj.status == MonetaryDonation.Status.SUCCESS else 'NOT_ISSUED'

    def get_tax_receipt_sha256(self, obj):
        if hasattr(obj, 'tax_receipt') and obj.tax_receipt:
            return obj.tax_receipt.document_hash or None
        return None

    def get_verification_source(self, obj):
        if obj.status == MonetaryDonation.Status.SUCCESS:
            return 'RAZORPAY_HMAC_SHA256'
        return 'UNVERIFIED'

    def get_settlement_status(self, obj):
        return 'NOT_AVAILABLE_PENDING_VERIFICATION'

    def get_settlement_status_display(self, obj):
        return 'Settlement information not available / pending verification with payment gateway and NGO bank account'

    def get_has_form_10be(self, obj):
        return hasattr(obj, 'form_10be') and getattr(obj.form_10be, 'is_active', False)

    def get_form_10be_certificate_number(self, obj):
        if hasattr(obj, 'form_10be') and getattr(obj.form_10be, 'is_active', False):
            return obj.form_10be.certificate_number
        return None
