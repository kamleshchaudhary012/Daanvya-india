from django.contrib import admin
from campaigns.models import (
    MonetaryDonation,
    PaymentTransaction,
    TaxReceiptRecord,
    Form10BECertificate,
)


@admin.register(MonetaryDonation)
class MonetaryDonationAdmin(admin.ModelAdmin):
    list_display = (
        'receipt_number',
        'donor',
        'ngo',
        'project',
        'amount',
        'currency',
        'status',
        'paid_at',
        'created_at',
    )
    list_filter = ('status', 'currency', 'is_anonymous')
    search_fields = ('receipt_number', 'pan_number', 'donor__email', 'donor__full_name')
    readonly_fields = ('receipt_number', 'created_at', 'updated_at')
    ordering = ('-created_at',)


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = (
        'gateway_order_id',
        'gateway_payment_id',
        'gateway',
        'donor',
        'amount',
        'status',
        'created_at',
    )
    list_filter = ('status', 'gateway')
    search_fields = ('gateway_order_id', 'gateway_payment_id', 'donor__email')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)


@admin.register(TaxReceiptRecord)
class TaxReceiptRecordAdmin(admin.ModelAdmin):
    list_display = (
        'receipt_number',
        'receipt_type',
        'financial_year',
        'ngo_legal_name_snapshot',
        'amount',
        'status',
        'issued_at',
    )
    list_filter = ('status', 'receipt_type', 'financial_year')
    search_fields = ('receipt_number', 'donor_name_snapshot', 'ngo_legal_name_snapshot')
    readonly_fields = ('issued_at',)
    ordering = ('-issued_at',)


@admin.register(Form10BECertificate)
class Form10BECertificateAdmin(admin.ModelAdmin):
    list_display = (
        'certificate_number',
        'financial_year',
        'ngo',
        'donor',
        'is_active',
        'uploaded_at',
    )
    list_filter = ('is_active', 'financial_year')
    search_fields = ('certificate_number', 'ngo__legal_name', 'donor__email')
    readonly_fields = ('uploaded_at',)
    ordering = ('-uploaded_at',)
