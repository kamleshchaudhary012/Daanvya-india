from django.urls import path, include
from campaigns.monetary_views import (
    AdminMonetaryDonationListView,
    AdminMonetaryDonationReceiptPdfView,
    AdminForm10BDLedgerView,
    AdminForm10BDExportCsvView,
    AdminForm10BEDownloadView,
)

urlpatterns = [
    # Admin distribution proof moderation routes under /api/v1/admin/campaigns/...
    path('distribution-proofs/', include('projects.proof_admin_urls')),

    path('monetary-donations/', AdminMonetaryDonationListView.as_view(), name='admin_monetary_donation_list'),
    path('monetary-donations/<uuid:id>/receipt-pdf/', AdminMonetaryDonationReceiptPdfView.as_view(), name='admin_monetary_donation_receipt_pdf'),
    path('monetary-donations/<uuid:pk>/receipt-pdf/', AdminMonetaryDonationReceiptPdfView.as_view(), name='admin_monetary_donation_receipt_pdf_pk'),
    path('compliance/form-10bd/', AdminForm10BDLedgerView.as_view(), name='admin_form10bd_ledger'),
    path('compliance/form-10bd/export/', AdminForm10BDExportCsvView.as_view(), name='admin_form10bd_export_csv'),
    path('compliance/donations/<uuid:donation_id>/form-10be/', AdminForm10BEDownloadView.as_view(), name='admin_form10be_download'),
]

