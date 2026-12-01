from django.urls import path
from ngo.views import (
    NGOProfileMeView,
    NGOProfileCreateView,
    NGOLogoUploadView,
    NGOAddressMeView,
    NGOLegalMeView,
    NGOBankMeView,
    NGOLeadershipListCreateView,
    NGOLeadershipDetailView,
    NGODocumentListCreateView,
    NGODocumentDetailView,
    NGODocumentDownloadView,
    NGOSubmitView,
    NGOHistoryView,
)
from projects.proof_views import (
    NGODistributionProofListView,
    NGODistributionProofDetailView,
    NGODistributionProofCreateView,
    NGODistributionProofResubmitView,
)

urlpatterns = [
    path('profile/me/', NGOProfileMeView.as_view(), name='ngo_profile_me'),
    path('profile/logo/', NGOLogoUploadView.as_view(), name='ngo_profile_logo'),
    path('profile/', NGOProfileCreateView.as_view(), name='ngo_profile_create'),
    path('address/me/', NGOAddressMeView.as_view(), name='ngo_address_me'),
    path('legal/me/', NGOLegalMeView.as_view(), name='ngo_legal_me'),
    path('bank/me/', NGOBankMeView.as_view(), name='ngo_bank_me'),
    path('leadership/', NGOLeadershipListCreateView.as_view(), name='ngo_leadership_list_create'),
    path('leadership/<uuid:pk>/', NGOLeadershipDetailView.as_view(), name='ngo_leadership_detail'),
    path('documents/', NGODocumentListCreateView.as_view(), name='ngo_document_list_create'),
    path('documents/<uuid:pk>/', NGODocumentDetailView.as_view(), name='ngo_document_detail'),
    path('documents/<uuid:pk>/download/', NGODocumentDownloadView.as_view(), name='ngo_document_download'),
    path('submit/', NGOSubmitView.as_view(), name='ngo_submit'),
    path('history/', NGOHistoryView.as_view(), name='ngo_history'),

    # Distribution Proofs / Field Impact Reports
    path('distribution-proofs/', NGODistributionProofListView.as_view(), name='ngo_distribution_proof_list'),
    path('distribution-proofs/<uuid:pk>/', NGODistributionProofDetailView.as_view(), name='ngo_distribution_proof_detail'),
    path('distribution-proofs/<uuid:pk>/resubmit/', NGODistributionProofResubmitView.as_view(), name='ngo_distribution_proof_resubmit'),
    path('milestones/<uuid:pk>/proofs/', NGODistributionProofCreateView.as_view(), name='ngo_milestone_proof_upload'),

    # Backward compatibility with /api/v1/ngo/campaigns/...
    path('campaigns/distribution-proofs/', NGODistributionProofListView.as_view(), name='ngo_campaigns_distribution_proof_list'),
    path('campaigns/distribution-proofs/<uuid:pk>/', NGODistributionProofDetailView.as_view(), name='ngo_campaigns_distribution_proof_detail'),
    path('campaigns/milestones/<uuid:pk>/proofs/', NGODistributionProofCreateView.as_view(), name='ngo_campaigns_milestone_proof_upload'),
]


