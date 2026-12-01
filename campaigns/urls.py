from django.urls import path
from campaigns.monetary_views import (
    NGOMonetaryDonationListView,
    NGOMonetaryDonationReceiptPdfView,
    NGOForm10BDLedgerView,
    NGOForm10BDExportCsvView,
    NGOForm10BEUploadView,
    NGOForm10BEDownloadView,
)
from projects.proof_views import (
    NGODistributionProofListView,
    NGODistributionProofDetailView,
    NGODistributionProofCreateView,
    NGODistributionProofResubmitView,
)

urlpatterns = [
    # Backward compatibility distribution proof endpoints under /api/v1/ngo/campaigns/...
    path('distribution-proofs/', NGODistributionProofListView.as_view(), name='compat_ngo_distribution_proof_list'),
    path('distribution-proofs/<uuid:pk>/', NGODistributionProofDetailView.as_view(), name='compat_ngo_distribution_proof_detail'),
    path('distribution-proofs/<uuid:pk>/resubmit/', NGODistributionProofResubmitView.as_view(), name='compat_ngo_distribution_proof_resubmit'),
    path('milestones/<uuid:pk>/proofs/', NGODistributionProofCreateView.as_view(), name='compat_ngo_milestone_proof_upload'),

    path('monetary-donations/', NGOMonetaryDonationListView.as_view(), name='ngo_monetary_donation_list'),
    path('monetary-donations/<uuid:id>/receipt-pdf/', NGOMonetaryDonationReceiptPdfView.as_view(), name='ngo_monetary_donation_receipt_pdf'),
    path('monetary-donations/<uuid:pk>/receipt-pdf/', NGOMonetaryDonationReceiptPdfView.as_view(), name='ngo_monetary_donation_receipt_pdf_pk'),
    path('compliance/form-10bd/', NGOForm10BDLedgerView.as_view(), name='ngo_form10bd_ledger'),
    path('compliance/form-10bd/export/', NGOForm10BDExportCsvView.as_view(), name='ngo_form10bd_export_csv'),
    path('compliance/donations/<uuid:donation_id>/form-10be/', NGOForm10BEUploadView.as_view(), name='ngo_form10be_upload'),
    path('compliance/donations/<uuid:donation_id>/form-10be/download/', NGOForm10BEDownloadView.as_view(), name='ngo_form10be_download'),
]

