from django.urls import path
from projects.proof_views import (
    AdminDistributionProofListView,
    AdminDistributionProofDetailView,
    AdminDistributionProofStartReviewView,
    AdminDistributionProofVerifyView,
    AdminDistributionProofRequestChangesView,
    AdminDistributionProofRejectView,
)

urlpatterns = [
    path('', AdminDistributionProofListView.as_view(), name='admin_distribution_proof_list'),
    path('<uuid:pk>/', AdminDistributionProofDetailView.as_view(), name='admin_distribution_proof_detail'),
    path('<uuid:pk>/start-review/', AdminDistributionProofStartReviewView.as_view(), name='admin_distribution_proof_start_review'),
    path('<uuid:pk>/verify/', AdminDistributionProofVerifyView.as_view(), name='admin_distribution_proof_verify'),
    path('<uuid:pk>/request-changes/', AdminDistributionProofRequestChangesView.as_view(), name='admin_distribution_proof_request_changes'),
    path('<uuid:pk>/reject/', AdminDistributionProofRejectView.as_view(), name='admin_distribution_proof_reject'),
]
