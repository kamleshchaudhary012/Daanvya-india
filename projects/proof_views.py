from decimal import Decimal
from django.shortcuts import get_object_or_404
from rest_framework import filters, generics, permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from projects.distribution_proof_service import (
    ProofConflictError,
    ProofNotFoundError,
    ProofOwnershipError,
    ProofPermissionError,
    ProofServiceError,
    ProofStateError,
    ProofValidationError,
    create_distribution_proof,
    get_distribution_proof,
    reject_distribution_proof,
    request_proof_revision,
    resubmit_distribution_proof,
    start_proof_review,
    verify_distribution_proof,
)
from projects.models import DistributionProof, Project, ProjectMilestone
from projects.permissions import IsApprovedNGOOwner
from projects.proof_serializers import (
    AdminProofDecisionSerializer,
    DistributionProofCreateSerializer,
    DistributionProofSerializer,
)


class NGODistributionProofListView(generics.ListAPIView):
    """
    GET: Return distribution proof records belonging to the authenticated NGO across its projects.
    POST: Upload a field distribution proof photo, GPS coordinates, beneficiary
          count/demographics, and expenditure breakdown for a project milestone.
    Multi-tenant isolation: strictly filters by request.user.ngo_profile.
    """
    serializer_class = DistributionProofSerializer
    permission_classes = [permissions.IsAuthenticated, IsApprovedNGOOwner]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['caption', 'location_name', 'beneficiary_notes']
    ordering_fields = ['submitted_at', 'created_at', 'distribution_date', 'spent_amount', 'status']
    ordering = ['-submitted_at']

    def post(self, request, *args, **kwargs):
        create_view = NGODistributionProofCreateView()
        create_view.setup(request, *args, **kwargs)
        return create_view.post(request, *args, **kwargs)


    def get_queryset(self):
        ngo = self.request.user.ngo_profile
        qs = DistributionProof.objects.filter(
            milestone__project__organization=ngo
        ).select_related(
            'milestone', 'milestone__project', 'project', 'submitted_by', 'reviewed_by'
        )

        status_param = self.request.query_params.get('status')
        if status_param and status_param.upper() != 'ALL':
            qs = qs.filter(status=status_param.upper())

        milestone_param = self.request.query_params.get('milestone')
        if milestone_param:
            qs = qs.filter(milestone_id=milestone_param)

        project_param = self.request.query_params.get('project') or self.request.query_params.get('campaign')
        if project_param:
            qs = qs.filter(project_id=project_param)

        return qs


class NGODistributionProofDetailView(generics.RetrieveAPIView):
    """
    GET: Retrieve a single distribution proof belonging to the authenticated NGO.
    """
    serializer_class = DistributionProofSerializer
    permission_classes = [permissions.IsAuthenticated, IsApprovedNGOOwner]

    def get_queryset(self):
        ngo = self.request.user.ngo_profile
        return DistributionProof.objects.filter(
            milestone__project__organization=ngo
        ).select_related('milestone', 'milestone__project', 'project', 'submitted_by', 'reviewed_by')


class NGODistributionProofCreateView(generics.GenericAPIView):
    """
    POST: Upload a field distribution proof photo, GPS coordinates, beneficiary
          count/demographics, and expenditure breakdown for a project milestone.
          Supports milestone pk either in URL or in request body/form-data.
    """
    serializer_class = DistributionProofCreateSerializer
    permission_classes = [permissions.IsAuthenticated, IsApprovedNGOOwner]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request, pk=None):
        milestone_id = pk or request.data.get('milestone') or request.data.get('milestone_id')
        if not milestone_id:
            return Response(
                {'detail': 'milestone identifier is required.', 'code': 'missing_milestone'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ngo = request.user.ngo_profile
        milestone = get_object_or_404(
            ProjectMilestone.objects.select_related('project'),
            pk=milestone_id,
            project__organization=ngo,
        )

        serializer = self.get_serializer(data=request.data, context={'request': request, 'milestone': milestone})
        serializer.is_valid(raise_exception=True)

        photo = serializer.validated_data.pop('photo', None) or request.FILES.get('photo')
        if not photo:
            return Response(
                {'detail': 'A photo file is required.', 'code': 'missing_photo'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            proof = create_distribution_proof(
                milestone=milestone,
                user=request.user,
                photo=photo,
                **serializer.validated_data,
            )
        except (ProofValidationError, ProofConflictError, ProofStateError) as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_400_BAD_REQUEST)
        except (ProofOwnershipError, ProofPermissionError) as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_403_FORBIDDEN)
        except ProofNotFoundError as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_404_NOT_FOUND)

        out_serializer = DistributionProofSerializer(proof, context={'request': request})
        return Response(out_serializer.data, status=status.HTTP_201_CREATED)


class NGODistributionProofResubmitView(generics.GenericAPIView):
    """
    POST: Resubmit a distribution proof after revision was requested by admin.
    """
    permission_classes = [permissions.IsAuthenticated, IsApprovedNGOOwner]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request, pk):
        ngo = request.user.ngo_profile
        proof = get_object_or_404(
            DistributionProof.objects.select_related('milestone__project'),
            pk=pk,
            milestone__project__organization=ngo,
        )

        serializer = DistributionProofCreateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        photo = serializer.validated_data.pop('photo', None) or request.FILES.get('photo')

        try:
            updated_proof = resubmit_distribution_proof(
                proof=proof,
                user=request.user,
                photo_file=photo,
                data=serializer.validated_data,
            )
        except (ProofValidationError, ProofConflictError, ProofStateError) as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_400_BAD_REQUEST)
        except (ProofOwnershipError, ProofPermissionError) as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_403_FORBIDDEN)
        except ProofNotFoundError as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_404_NOT_FOUND)

        out_serializer = DistributionProofSerializer(updated_proof, context={'request': request})
        return Response(out_serializer.data, status=status.HTTP_200_OK)


# ============================================================================
# Admin Distribution Proof Moderation Views
# ============================================================================

class AdminDistributionProofListView(generics.ListAPIView):
    """
    GET: Admin moderation queue containing DistributionProof records across all NGOs/projects.
    """
    serializer_class = DistributionProofSerializer
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = [
        'caption',
        'location_name',
        'beneficiary_notes',
        'milestone__title',
        'project__title',
        'project__organization__display_name',
    ]
    ordering_fields = ['submitted_at', 'created_at', 'distribution_date', 'spent_amount', 'status']
    ordering = ['-submitted_at']

    def get_queryset(self):
        qs = DistributionProof.objects.all().select_related(
            'milestone', 'milestone__project', 'project', 'project__organization', 'submitted_by', 'reviewed_by'
        )
        status_param = self.request.query_params.get('status')
        if status_param and status_param.upper() != 'ALL':
            qs = qs.filter(status=status_param.upper())

        ngo_param = self.request.query_params.get('ngo')
        if ngo_param:
            qs = qs.filter(project__organization_id=ngo_param)

        project_param = self.request.query_params.get('project') or self.request.query_params.get('campaign')
        if project_param:
            qs = qs.filter(project_id=project_param)

        return qs


class AdminDistributionProofDetailView(generics.RetrieveAPIView):
    """
    GET: Retrieve comprehensive DistributionProof data for administrative inspection.
    """
    serializer_class = DistributionProofSerializer
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    queryset = DistributionProof.objects.all().select_related(
        'milestone', 'milestone__project', 'project', 'project__organization', 'submitted_by', 'reviewed_by'
    )


class AdminDistributionProofStartReviewView(generics.GenericAPIView):
    """
    POST: Begin administrative review (SUBMITTED -> UNDER_REVIEW).
    """
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    serializer_class = AdminProofDecisionSerializer

    def post(self, request, pk):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        admin_notes = serializer.validated_data.get('admin_notes', '')

        try:
            proof = start_proof_review(
                admin_user=request.user,
                proof_id=pk,
                admin_notes=admin_notes,
            )
        except (ProofValidationError, ProofConflictError, ProofStateError) as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_400_BAD_REQUEST)
        except (ProofOwnershipError, ProofPermissionError) as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_403_FORBIDDEN)
        except ProofNotFoundError as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_404_NOT_FOUND)

        out_serializer = DistributionProofSerializer(proof, context={'request': request})
        return Response(out_serializer.data, status=status.HTTP_200_OK)


class AdminDistributionProofVerifyView(generics.GenericAPIView):
    """
    POST: Verify/Approve a distribution proof (UNDER_REVIEW / SUBMITTED -> VERIFIED).
    """
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    serializer_class = AdminProofDecisionSerializer

    def post(self, request, pk):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        admin_notes = serializer.validated_data.get('admin_notes', '')

        try:
            proof = verify_distribution_proof(
                admin_user=request.user,
                proof_id=pk,
                admin_notes=admin_notes,
            )
        except (ProofValidationError, ProofConflictError, ProofStateError) as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_400_BAD_REQUEST)
        except (ProofOwnershipError, ProofPermissionError) as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_403_FORBIDDEN)
        except ProofNotFoundError as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_404_NOT_FOUND)

        out_serializer = DistributionProofSerializer(proof, context={'request': request})
        return Response(out_serializer.data, status=status.HTTP_200_OK)


class AdminDistributionProofRequestChangesView(generics.GenericAPIView):
    """
    POST: Request revisions on proof evidence (UNDER_REVIEW -> REVISION_REQUESTED).
    """
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    serializer_class = AdminProofDecisionSerializer

    def post(self, request, pk):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        rejection_reason = serializer.validated_data.get('rejection_reason', '').strip()
        if not rejection_reason:
            return Response(
                {'detail': 'A rejection_reason explaining the requested revision is required.', 'code': 'missing_reason'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        admin_notes = serializer.validated_data.get('admin_notes', '')

        try:
            proof = request_proof_revision(
                admin_user=request.user,
                proof_id=pk,
                rejection_reason=rejection_reason,
                admin_notes=admin_notes,
            )
        except (ProofValidationError, ProofConflictError, ProofStateError) as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_400_BAD_REQUEST)
        except (ProofOwnershipError, ProofPermissionError) as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_403_FORBIDDEN)
        except ProofNotFoundError as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_404_NOT_FOUND)

        out_serializer = DistributionProofSerializer(proof, context={'request': request})
        return Response(out_serializer.data, status=status.HTTP_200_OK)


class AdminDistributionProofRejectView(generics.GenericAPIView):
    """
    POST: Formally reject a fraudulent or illegitimate proof (UNDER_REVIEW -> REJECTED).
    """
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    serializer_class = AdminProofDecisionSerializer

    def post(self, request, pk):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        rejection_reason = serializer.validated_data.get('rejection_reason', '').strip()
        if not rejection_reason:
            return Response(
                {'detail': 'A rejection_reason explaining why the proof was rejected is required.', 'code': 'missing_reason'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        admin_notes = serializer.validated_data.get('admin_notes', '')

        try:
            proof = reject_distribution_proof(
                admin_user=request.user,
                proof_id=pk,
                rejection_reason=rejection_reason,
                admin_notes=admin_notes,
            )
        except (ProofValidationError, ProofConflictError, ProofStateError) as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_400_BAD_REQUEST)
        except (ProofOwnershipError, ProofPermissionError) as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_403_FORBIDDEN)
        except ProofNotFoundError as exc:
            return Response({'detail': exc.message, 'code': exc.code}, status=status.HTTP_404_NOT_FOUND)

        out_serializer = DistributionProofSerializer(proof, context={'request': request})
        return Response(out_serializer.data, status=status.HTTP_200_OK)


# ============================================================================
# Public Proof Views
# ============================================================================

class PublicDistributionProofListView(generics.ListAPIView):
    """
    GET: List verified distribution proofs for a project.
    """
    serializer_class = DistributionProofSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        project_id = self.kwargs.get('project_id') or self.kwargs.get('campaign_id')
        qs = DistributionProof.objects.filter(status=DistributionProof.Status.VERIFIED)
        if project_id:
            qs = qs.filter(project_id=project_id)
        return qs.select_related('milestone', 'project', 'submitted_by')


class PublicDistributionProofDetailView(generics.RetrieveAPIView):
    """
    GET: Retrieve verified distribution proof by ID.
    """
    serializer_class = DistributionProofSerializer
    permission_classes = [permissions.AllowAny]
    queryset = DistributionProof.objects.filter(status=DistributionProof.Status.VERIFIED).select_related(
        'milestone', 'project', 'submitted_by'
    )
