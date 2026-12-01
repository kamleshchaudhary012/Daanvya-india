from decimal import Decimal
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.pagination import PageNumberPagination
from django.core.exceptions import ValidationError, PermissionDenied
from django.shortcuts import get_object_or_404
from django.db.models import Q

from .models import (
    Project,
    ProjectStatus,
    ProjectCategory,
    ProjectSubcategory,
    AreaType,
    CATEGORY_SUBCATEGORY_MAP,
    CATEGORY_SCHEDULE_VII_MAP,
)
from csr.models import ScheduleVIICategory
from .permissions import IsVillageUser, IsProjectOwner, CanEditProject, IsAdminUserOrReadOnly
from .services import ProjectService
from .serializers import (
    ProjectListSerializer,
    ProjectDetailSerializer,
    ProjectCreateUpdateSerializer,
    ProjectDocumentSerializer,
    ProjectMilestoneSerializer,
    ProjectPhotoSerializer,
    ProjectVerificationSerializer,
)


class MyProjectPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100


class ProjectCreateView(APIView):
    permission_classes = [IsAuthenticated, IsVillageUser]
    parser_classes = [JSONParser]

    def post(self, request):
        serializer = ProjectCreateUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"detail": "Validation failed", "errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            project = ProjectService.create_draft(request.user, serializer.validated_data)
            return Response(
                ProjectDetailSerializer(project).data,
                status=status.HTTP_201_CREATED
            )
        except ValidationError as e:
            return Response({"detail": str(e.message if hasattr(e, 'message') else e)}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionDenied as e:
            return Response({"detail": str(e)}, status=status.HTTP_403_FORBIDDEN)


class MyProjectListView(APIView):
    permission_classes = [IsAuthenticated, IsVillageUser]

    def get(self, request):
        category = request.query_params.get('category')
        subcategory = request.query_params.get('subcategory')
        area_type = request.query_params.get('area_type')
        status_param = request.query_params.get('status')
        search = request.query_params.get('search')
        min_csr = request.query_params.get('min_required_csr')
        max_csr = request.query_params.get('max_required_csr')

        projects = ProjectService.get_my_projects(
            user=request.user,
            category=category,
            subcategory=subcategory,
            area_type=area_type,
            status=status_param,
            search=search,
            min_csr=min_csr,
            max_csr=max_csr,
        )
        stats = ProjectService.get_my_project_stats(request.user)

        paginator = MyProjectPagination()
        page = paginator.paginate_queryset(projects, request)
        if page is not None:
            serializer = ProjectListSerializer(page, many=True)
            response = paginator.get_paginated_response(serializer.data)
            response.data['stats'] = stats
            return response

        serializer = ProjectListSerializer(projects, many=True)
        return Response({
            'count': projects.count(),
            'next': None,
            'previous': None,
            'results': serializer.data,
            'stats': stats,
        }, status=status.HTTP_200_OK)


class ProjectDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, id):
        try:
            project = ProjectService.get_project_detail(request.user, id)
            return Response(ProjectDetailSerializer(project).data, status=status.HTTP_200_OK)
        except PermissionDenied as e:
            return Response({"detail": str(e)}, status=status.HTTP_403_FORBIDDEN)

    def patch(self, request, id):
        serializer = ProjectCreateUpdateSerializer(data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(
                {"detail": "Validation failed", "errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            project = ProjectService.update_project(request.user, id, serializer.validated_data)
            return Response(ProjectDetailSerializer(project).data, status=status.HTTP_200_OK)
        except ValidationError as e:
            return Response({"detail": str(e.message if hasattr(e, 'message') else e)}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionDenied as e:
            return Response({"detail": str(e)}, status=status.HTTP_403_FORBIDDEN)


class ProjectSubmitView(APIView):
    permission_classes = [IsAuthenticated, IsVillageUser]

    def post(self, request, id):
        try:
            project = ProjectService.submit_for_verification(request.user, id)
            return Response(
                {
                    "detail": "Project submitted for administrative verification successfully.",
                    "project": ProjectDetailSerializer(project).data
                },
                status=status.HTTP_200_OK
            )
        except ValidationError as e:
            return Response({"detail": str(e.message if hasattr(e, 'message') else e)}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionDenied as e:
            return Response({"detail": str(e)}, status=status.HTTP_403_FORBIDDEN)


class ProjectWithdrawView(APIView):
    permission_classes = [IsAuthenticated, IsVillageUser]

    def post(self, request, id):
        try:
            project = ProjectService.withdraw_submission(request.user, id)
            return Response(
                {
                    "detail": "Project submission withdrawn and reverted to draft.",
                    "project": ProjectDetailSerializer(project).data
                },
                status=status.HTTP_200_OK
            )
        except ValidationError as e:
            return Response({"detail": str(e.message if hasattr(e, 'message') else e)}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionDenied as e:
            return Response({"detail": str(e)}, status=status.HTTP_403_FORBIDDEN)


class ProjectDocumentUploadView(APIView):
    permission_classes = [IsAuthenticated, IsVillageUser]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, id):
        file_obj = request.FILES.get('file')
        document_type = request.data.get('document_type', 'OTHER')
        notes = request.data.get('notes', '')

        if not file_obj:
            return Response(
                {"detail": "File is required for document upload."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # File size check: 5MB maximum
        if file_obj.size > 5 * 1024 * 1024:
            return Response(
                {"detail": "Uploaded file exceeds the maximum allowed size of 5MB."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            document = ProjectService.add_document(
                user=request.user,
                project_id=id,
                document_type=document_type,
                file_obj=file_obj,
                notes=notes
            )
            return Response(ProjectDocumentSerializer(document).data, status=status.HTTP_201_CREATED)
        except ValidationError as e:
            return Response({"detail": str(e.message if hasattr(e, 'message') else e)}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionDenied as e:
            return Response({"detail": str(e)}, status=status.HTTP_403_FORBIDDEN)


class ProjectDocumentDeleteView(APIView):
    permission_classes = [IsAuthenticated, IsVillageUser]

    def delete(self, request, id, doc_id):
        try:
            ProjectService.delete_document(request.user, id, doc_id)
            return Response({"detail": "Document removed successfully."}, status=status.HTTP_204_NO_CONTENT)
        except ValidationError as e:
            return Response({"detail": str(e.message if hasattr(e, 'message') else e)}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionDenied as e:
            return Response({"detail": str(e)}, status=status.HTTP_403_FORBIDDEN)


class ProjectMilestoneCreateView(APIView):
    permission_classes = [IsAuthenticated, IsVillageUser]
    parser_classes = [JSONParser]

    def post(self, request, id):
        title = request.data.get('title')
        if not title:
            return Response({"detail": "Milestone title is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            milestone = ProjectService.add_milestone(request.user, id, request.data)
            return Response(ProjectMilestoneSerializer(milestone).data, status=status.HTTP_201_CREATED)
        except ValidationError as e:
            return Response({"detail": str(e.message if hasattr(e, 'message') else e)}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionDenied as e:
            return Response({"detail": str(e)}, status=status.HTTP_403_FORBIDDEN)


class ProjectMilestoneDeleteView(APIView):
    permission_classes = [IsAuthenticated, IsVillageUser]

    def delete(self, request, id, mid):
        try:
            ProjectService.delete_milestone(request.user, id, mid)
            return Response({"detail": "Milestone removed successfully."}, status=status.HTTP_204_NO_CONTENT)
        except ValidationError as e:
            return Response({"detail": str(e.message if hasattr(e, 'message') else e)}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionDenied as e:
            return Response({"detail": str(e)}, status=status.HTTP_403_FORBIDDEN)


class ProjectPhotoUploadView(APIView):
    permission_classes = [IsAuthenticated, IsVillageUser]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request, id):
        photos = ProjectService.list_photos(request.user, id)
        serializer = ProjectPhotoSerializer(photos, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request, id):
        file_obj = request.FILES.get('file')
        if not file_obj:
            return Response({"detail": "No photo file provided."}, status=status.HTTP_400_BAD_REQUEST)

        caption = request.data.get('caption', '')
        try:
            photo = ProjectService.add_photo(
                user=request.user,
                project_id=id,
                file_obj=file_obj,
                caption=caption
            )
            return Response(ProjectPhotoSerializer(photo).data, status=status.HTTP_201_CREATED)
        except ValidationError as e:
            return Response({"detail": str(e.message if hasattr(e, 'message') else e)}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionDenied as e:
            return Response({"detail": str(e)}, status=status.HTTP_403_FORBIDDEN)


class ProjectPhotoDeleteView(APIView):
    permission_classes = [IsAuthenticated, IsVillageUser]

    def delete(self, request, id, photo_id):
        try:
            ProjectService.delete_photo(request.user, id, photo_id)
            return Response({"detail": "Photo removed successfully."}, status=status.HTTP_204_NO_CONTENT)
        except ValidationError as e:
            return Response({"detail": str(e.message if hasattr(e, 'message') else e)}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionDenied as e:
            return Response({"detail": str(e)}, status=status.HTTP_403_FORBIDDEN)


class ProjectCategoriesView(APIView):
    """
    GET /api/v1/projects/categories/
    Returns the comprehensive 16 project categories with their allowed subcategories,
    statutory Schedule VII mappings, and area classifications.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        categories_data = []
        for cat_choice in ProjectCategory:
            subcats = CATEGORY_SUBCATEGORY_MAP.get(cat_choice.value, [])
            sched_vii = CATEGORY_SCHEDULE_VII_MAP.get(cat_choice.value)
            categories_data.append({
                'key': cat_choice.value,
                'label': cat_choice.label,
                'schedule_vii_category': sched_vii,
                'subcategories': [
                    {'key': sub.value, 'label': sub.label}
                    for sub in subcats
                ]
            })
        area_types_data = [
            {'key': at.value, 'label': at.label}
            for at in AreaType
        ]
        schedule_vii_choices = [
            {'key': choice[0], 'label': str(choice[1])}
            for choice in ScheduleVIICategory.choices
        ]
        return Response({
            'categories': categories_data,
            'area_types': area_types_data,
            'schedule_vii_categories': schedule_vii_choices,
        }, status=status.HTTP_200_OK)


class PublicProjectListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        status_param = request.query_params.get('status')
        if status_param and status_param.upper() != 'ALL':
            statuses = [s.strip().upper() for s in status_param.split(',') if s.strip()]
            queryset = Project.objects.filter(status__in=statuses)
        else:
            queryset = Project.objects.filter(
                status__in=[
                    ProjectStatus.VERIFIED,
                    ProjectStatus.FUNDED,
                    ProjectStatus.IN_PROGRESS,
                    ProjectStatus.COMPLETED
                ]
            )

        queryset = queryset.select_related('organization', 'posted_by').prefetch_related('documents', 'milestones')

        category = request.query_params.get('category')
        subcategory = request.query_params.get('subcategory')
        area_type = request.query_params.get('area_type')
        state = request.query_params.get('state')
        district = request.query_params.get('district')
        taluka = request.query_params.get('taluka')
        village = request.query_params.get('village')
        city = request.query_params.get('city')
        ward = request.query_params.get('ward')
        min_budget = request.query_params.get('min_budget')
        max_budget = request.query_params.get('max_budget')
        min_required_csr = request.query_params.get('min_required_csr')
        max_required_csr = request.query_params.get('max_required_csr')
        search = request.query_params.get('search')
        ordering = request.query_params.get('ordering', '-created_at')
        match_preferences = request.query_params.get('match_preferences', '').lower() in ('true', '1', 'yes')
        tab = request.query_params.get('tab', '').upper()

        ngo_id = request.query_params.get('ngo_id') or request.query_params.get('organization_id')
        if ngo_id:
            queryset = queryset.filter(organization_id=ngo_id)
        ngo_slug = request.query_params.get('ngo_slug')
        if ngo_slug:
            queryset = queryset.filter(organization__slug=ngo_slug)

        if category and category.upper() != 'ALL':
            queryset = queryset.filter(category=category.upper())
        if subcategory and subcategory.upper() != 'ALL':
            queryset = queryset.filter(subcategory=subcategory.upper())
        if area_type and area_type.upper() not in ['ALL', 'BOTH']:
            queryset = queryset.filter(area_type=area_type.upper())
        if state and state.strip() and state != 'All States':
            queryset = queryset.filter(location_state__iexact=state.strip())
        if district and district.strip():
            queryset = queryset.filter(location_district__iexact=district.strip())
        if taluka and taluka.strip():
            queryset = queryset.filter(location_taluka__icontains=taluka.strip())
        if village and village.strip():
            queryset = queryset.filter(location_village__icontains=village.strip())
        if city and city.strip():
            queryset = queryset.filter(location_city__icontains=city.strip())
        if ward and ward.strip():
            queryset = queryset.filter(location_ward__icontains=ward.strip())
        if min_budget:
            try:
                queryset = queryset.filter(estimated_cost__gte=Decimal(min_budget))
            except Exception:
                pass
        if max_budget:
            try:
                queryset = queryset.filter(estimated_cost__lte=Decimal(max_budget))
            except Exception:
                pass
        if min_required_csr:
            try:
                queryset = queryset.filter(required_csr_funding__gte=Decimal(min_required_csr))
            except Exception:
                pass
        if max_required_csr:
            try:
                queryset = queryset.filter(required_csr_funding__lte=Decimal(max_required_csr))
            except Exception:
                pass

        # Preference matching for Corporate matchmaking
        if (match_preferences or tab == 'RECOMMENDED') and request.user.is_authenticated:
            try:
                from csr.services.matching_service import _resolve_preference
                pref = _resolve_preference(request.user)
                if pref:
                    pref_q = Q()
                    if pref.preferred_categories:
                        pref_q &= (
                            Q(category__in=pref.preferred_categories) |
                            Q(schedule_vii_category__in=pref.preferred_categories)
                        )
                    if pref.preferred_subcategories:
                        pref_q &= Q(subcategory__in=pref.preferred_subcategories)
                    if pref.preferred_area_types and len(pref.preferred_area_types) == 1:
                        pref_q &= Q(area_type=pref.preferred_area_types[0])
                    if not pref.is_nationwide and not pref.has_no_location_pref:
                        loc_q = Q()
                        if pref.preferred_districts:
                            loc_q |= Q(location_district__in=pref.preferred_districts)
                        if pref.preferred_states:
                            loc_q |= Q(location_state__in=pref.preferred_states)
                        if loc_q:
                            pref_q &= loc_q
                    if pref.min_budget and pref.min_budget > Decimal('0.00'):
                        pref_q &= Q(required_csr_funding__gte=pref.min_budget * Decimal('0.75'))
                    if pref.max_budget and pref.max_budget > Decimal('0.00'):
                        pref_q &= Q(required_csr_funding__lte=pref.max_budget * Decimal('1.25'))

                    matched_qs = queryset.filter(pref_q)
                    if matched_qs.exists():
                        queryset = matched_qs
            except Exception:
                pass

        if search and search.strip():
            s = search.strip()
            queryset = queryset.filter(
                Q(title__icontains=s) |
                Q(short_summary__icontains=s) |
                Q(description__icontains=s) |
                Q(location_state__icontains=s) |
                Q(location_district__icontains=s) |
                Q(location_taluka__icontains=s) |
                Q(location_village__icontains=s) |
                Q(location_city__icontains=s) |
                Q(location_ward__icontains=s) |
                Q(organization__display_name__icontains=s) |
                Q(organization__legal_name__icontains=s)
            )

        allowed_orderings = {
            'created_at', '-created_at',
            'estimated_cost', '-estimated_cost',
            'required_csr_funding', '-required_csr_funding',
            'title', '-title'
        }
        if ordering in allowed_orderings:
            queryset = queryset.order_by(ordering)
        else:
            queryset = queryset.order_by('-created_at')

        # Pagination support if requested
        if 'page' in request.query_params or 'page_size' in request.query_params:
            paginator = MyProjectPagination()
            page = paginator.paginate_queryset(queryset, request)
            if page is not None:
                serializer = ProjectListSerializer(page, many=True)
                return paginator.get_paginated_response(serializer.data)

        serializer = ProjectListSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class PublicProjectDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, id):
        project = get_object_or_404(
            Project.objects.filter(
                status__in=[
                    ProjectStatus.VERIFIED,
                    ProjectStatus.FUNDED,
                    ProjectStatus.IN_PROGRESS,
                    ProjectStatus.COMPLETED
                ]
            ).select_related('organization', 'posted_by', 'verified_by').prefetch_related('documents', 'milestones', 'photos'),
            id=id
        )
        serializer = ProjectDetailSerializer(project)
        return Response(serializer.data, status=status.HTTP_200_OK)


class AdminProjectVerifyView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, id):
        return self._handle_verification(request, id)

    def post(self, request, id):
        return self._handle_verification(request, id)

    def _handle_verification(self, request, id):
        if not (request.user.is_staff or getattr(request.user, 'role', None) == 'ADMIN'):
            return Response({"detail": "Admin authorization required."}, status=status.HTTP_403_FORBIDDEN)

        serializer = ProjectVerificationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"detail": "Validation error", "errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        action = serializer.validated_data['action']
        notes = serializer.validated_data.get('notes', '')
        rejection_reason = serializer.validated_data.get('rejection_reason', '')

        try:
            project = ProjectService.verify_project(
                admin_user=request.user,
                project_id=id,
                action=action,
                notes=notes,
                rejection_reason=rejection_reason
            )
            return Response(
                {
                    "detail": f"Project status updated to {project.status}.",
                    "project": ProjectDetailSerializer(project).data
                },
                status=status.HTTP_200_OK
            )
        except ValidationError as e:
            return Response({"detail": str(e.message if hasattr(e, 'message') else e)}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionDenied as e:
            return Response({"detail": str(e)}, status=status.HTTP_403_FORBIDDEN)


# Re-export distribution proof views
from .proof_views import (
    NGODistributionProofListView,
    NGODistributionProofDetailView,
    NGODistributionProofCreateView,
    NGODistributionProofResubmitView,
    AdminDistributionProofListView,
    AdminDistributionProofDetailView,
    AdminDistributionProofStartReviewView,
    AdminDistributionProofVerifyView,
    AdminDistributionProofRequestChangesView,
    AdminDistributionProofRejectView,
    PublicDistributionProofListView,
    PublicDistributionProofDetailView,
)

