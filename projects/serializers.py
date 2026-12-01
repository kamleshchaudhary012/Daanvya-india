from rest_framework import serializers
from .models import (
    Project,
    ProjectDocument,
    ProjectMilestone,
    ProjectPhoto,
    ProjectCategory,
    ProjectSubcategory,
    AreaType,
    CATEGORY_SUBCATEGORY_MAP,
    ProjectStatus,
    ProjectDocumentType,
    MilestoneStatus,
    ProjectVerificationHistory,
)


class ProjectDocumentSerializer(serializers.ModelSerializer):
    document_type_display = serializers.CharField(source='get_document_type_display', read_only=True)
    uploaded_by_name = serializers.CharField(source='uploaded_by.full_name', read_only=True)

    class Meta:
        model = ProjectDocument
        fields = [
            'id',
            'project',
            'document_type',
            'document_type_display',
            'file',
            'notes',
            'uploaded_by',
            'uploaded_by_name',
            'uploaded_at',
        ]
        read_only_fields = ['id', 'project', 'uploaded_by', 'uploaded_at']


class ProjectMilestoneSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = ProjectMilestone
        fields = [
            'id',
            'project',
            'title',
            'description',
            'target_date',
            'order',
            'amount',
            'status',
            'status_display',
            'completed_at',
            'verified_at',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'project', 'created_at', 'updated_at']


class ProjectPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectPhoto
        fields = ['id', 'project', 'file', 'caption', 'uploaded_at']
        read_only_fields = ['id', 'project', 'uploaded_at']


class ProjectListSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    subcategory_display = serializers.CharField(source='get_subcategory_display', read_only=True)
    area_type_display = serializers.CharField(source='get_area_type_display', read_only=True)
    location_display = serializers.CharField(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    organization_name = serializers.CharField(source='organization.display_name', read_only=True)
    organization_darpan_id = serializers.SerializerMethodField()
    document_count = serializers.IntegerField(source='documents.count', read_only=True)
    milestone_count = serializers.IntegerField(source='milestones.count', read_only=True)
    is_csr_ready = serializers.BooleanField(read_only=True)

    class Meta:
        model = Project
        fields = [
            'id',
            'title',
            'short_summary',
            'category',
            'category_display',
            'subcategory',
            'subcategory_display',
            'area_type',
            'area_type_display',
            'location_state',
            'location_district',
            'location_taluka',
            'location_village',
            'location_city',
            'location_ward',
            'location_pincode',
            'location_display',
            'objectives',
            'expected_impact',
            'beneficiaries_count',
            'target_beneficiaries',
            'beneficiaries_description',
            'estimated_cost',
            'required_csr_funding',
            'timeline_months',
            'schedule_vii_category',
            'status',
            'status_display',
            'is_csr_ready',
            'organization_name',
            'organization_darpan_id',
            'document_count',
            'milestone_count',
            'created_at',
            'updated_at',
        ]

    def get_organization_darpan_id(self, obj):
        if hasattr(obj.organization, 'legal_info') and obj.organization.legal_info:
            return getattr(obj.organization.legal_info, 'darpan_id', '')
        return ''


class ProjectVerificationHistorySerializer(serializers.ModelSerializer):
    actor_email = serializers.SerializerMethodField()

    class Meta:
        model = ProjectVerificationHistory
        fields = [
            'id',
            'action',
            'from_status',
            'to_status',
            'actor_type',
            'actor_email',
            'notes',
            'created_at',
        ]
        read_only_fields = fields

    def get_actor_email(self, obj):
        if obj.actor_type == 'NGO' and obj.actor:
            return obj.actor.email
        elif obj.actor_type == 'ADMIN':
            return 'DAANVYA INDIA Compliance Officer'
        return 'System'


class ProjectDetailSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    subcategory_display = serializers.CharField(source='get_subcategory_display', read_only=True)
    area_type_display = serializers.CharField(source='get_area_type_display', read_only=True)
    location_display = serializers.CharField(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    organization_name = serializers.CharField(source='organization.display_name', read_only=True)
    organization_darpan_id = serializers.SerializerMethodField()
    posted_by_name = serializers.CharField(source='posted_by.full_name', read_only=True)
    verified_by_name = serializers.CharField(source='verified_by.full_name', read_only=True)
    is_csr_ready = serializers.BooleanField(read_only=True)
    
    documents = ProjectDocumentSerializer(many=True, read_only=True)
    milestones = ProjectMilestoneSerializer(many=True, read_only=True)
    photos = ProjectPhotoSerializer(many=True, read_only=True)
    verification_history = ProjectVerificationHistorySerializer(many=True, read_only=True)
    funded_details = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            'id',
            'title',
            'short_summary',
            'description',
            'category',
            'category_display',
            'subcategory',
            'subcategory_display',
            'area_type',
            'area_type_display',
            'location_state',
            'location_district',
            'location_taluka',
            'location_village',
            'location_city',
            'location_ward',
            'location_pincode',
            'location_display',
            'objectives',
            'expected_impact',
            'beneficiaries_count',
            'target_beneficiaries',
            'beneficiaries_description',
            'estimated_cost',
            'required_csr_funding',
            'timeline_months',
            'schedule_vii_category',
            'status',
            'status_display',
            'is_csr_ready',
            'verification_notes',
            'rejection_reason',
            'posted_by',
            'posted_by_name',
            'organization',
            'organization_name',
            'organization_darpan_id',
            'verified_by',
            'verified_by_name',
            'verified_at',
            'funded_at',
            'completed_at',
            'documents',
            'milestones',
            'photos',
            'verification_history',
            'funded_details',
            'created_at',
            'updated_at',
        ]

    def get_organization_darpan_id(self, obj):
        if hasattr(obj.organization, 'legal_info') and obj.organization.legal_info:
            return getattr(obj.organization.legal_info, 'darpan_id', '')
        return ''

    def get_funded_details(self, obj):
        if obj.status in [ProjectStatus.FUNDED, ProjectStatus.IN_PROGRESS, ProjectStatus.COMPLETED]:
            try:
                from csr.models import CSRPartnership
                partnership = CSRPartnership.objects.filter(ngo=obj.organization).first()
                if partnership:
                    return {
                        'partnership_code': partnership.partnership_code,
                        'company_name': partnership.company.company_name,
                        'agreed_funding': str(partnership.agreed_funding_amount),
                        'disbursed_amount': str(partnership.disbursed_amount_reported),
                        'status': partnership.status,
                        'execution_start_date': str(partnership.execution_start_date) if partnership.execution_start_date else None,
                        'target_completion_date': str(partnership.target_completion_date) if partnership.target_completion_date else None,
                        'has_mou': bool(partnership.signed_mou_document),
                    }
            except Exception:
                pass
        return None


class MilestoneInputSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    description = serializers.CharField(required=False, allow_blank=True, default='')
    target_date = serializers.DateField(required=False, allow_null=True, default=None)
    order = serializers.IntegerField(required=False, default=1)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, default=0.00)


class ProjectCreateUpdateSerializer(serializers.ModelSerializer):
    milestones = MilestoneInputSerializer(many=True, required=False, default=list)

    class Meta:
        model = Project
        fields = [
            'title',
            'short_summary',
            'description',
            'category',
            'subcategory',
            'area_type',
            'location_state',
            'location_district',
            'location_taluka',
            'location_village',
            'location_city',
            'location_ward',
            'location_pincode',
            'objectives',
            'expected_impact',
            'beneficiaries_count',
            'target_beneficiaries',
            'beneficiaries_description',
            'estimated_cost',
            'required_csr_funding',
            'timeline_months',
            'schedule_vii_category',
            'milestones',
        ]

    def validate_title(self, value):
        if len(value.strip()) < 5:
            raise serializers.ValidationError("Project title must be at least 5 characters long.")
        return value.strip()

    def validate_estimated_cost(self, value):
        if value <= 0:
            raise serializers.ValidationError("Estimated project budget must be greater than zero.")
        return value

    def validate_timeline_months(self, value):
        if value <= 0:
            raise serializers.ValidationError("Project timeline must be at least 1 month.")
        return value

    def validate(self, attrs):
        category = attrs.get('category') or getattr(self.instance, 'category', None)
        subcategory = attrs.get('subcategory') or getattr(self.instance, 'subcategory', None)
        area_type = attrs.get('area_type') or getattr(self.instance, 'area_type', AreaType.RURAL)
        cost = attrs.get('estimated_cost') or getattr(self.instance, 'estimated_cost', None)
        funding = attrs.get('required_csr_funding') if 'required_csr_funding' in attrs else getattr(self.instance, 'required_csr_funding', None)

        if funding is not None and cost is not None:
            if funding > cost:
                raise serializers.ValidationError({
                    'required_csr_funding': "Required CSR support cannot exceed the total estimated project budget."
                })
            if funding < 0:
                raise serializers.ValidationError({
                    'required_csr_funding': "Required CSR funding cannot be negative."
                })

        # Category and Subcategory dependent validation
        if category and subcategory:
            allowed = CATEGORY_SUBCATEGORY_MAP.get(category, [])
            if subcategory not in allowed:
                allowed_labels = [s.label for s in allowed]
                raise serializers.ValidationError({
                    'subcategory': f"Invalid subcategory '{subcategory}' for category '{category}'. Allowed: {', '.join(allowed_labels)}"
                })

        # Location validation based on area_type
        state = attrs.get('location_state') or getattr(self.instance, 'location_state', '')
        district = attrs.get('location_district') or getattr(self.instance, 'location_district', '')
        if not state.strip():
            raise serializers.ValidationError({'location_state': "State is required."})
        if not district.strip():
            raise serializers.ValidationError({'location_district': "District is required."})

        if area_type == AreaType.RURAL:
            taluka = attrs.get('location_taluka') or getattr(self.instance, 'location_taluka', '')
            village = attrs.get('location_village') or getattr(self.instance, 'location_village', '')
            if not taluka.strip():
                raise serializers.ValidationError({'location_taluka': "Taluka / Tehsil is required for Rural projects."})
            if not village.strip():
                raise serializers.ValidationError({'location_village': "Gram Panchayat / Village is required for Rural projects."})
        elif area_type == AreaType.URBAN:
            city = attrs.get('location_city') or getattr(self.instance, 'location_city', '')
            ward = attrs.get('location_ward') or getattr(self.instance, 'location_ward', '')
            if not city.strip():
                raise serializers.ValidationError({'location_city': "City / Town is required for Urban projects."})
            if not ward.strip():
                raise serializers.ValidationError({'location_ward': "Ward / Zone is required for Urban projects."})

        # Default short_summary if not provided
        if not attrs.get('short_summary'):
            desc = attrs.get('description', '')
            attrs['short_summary'] = desc[:280] if desc else attrs.get('title', '')[:280]

        # Default required_csr_funding to estimated_cost if not supplied or zero
        if 'required_csr_funding' not in attrs or attrs.get('required_csr_funding') is None or attrs.get('required_csr_funding') == 0:
            if cost is not None:
                attrs['required_csr_funding'] = cost

        # Sync target_beneficiaries and beneficiaries_description
        target_ben = attrs.get('target_beneficiaries') or attrs.get('beneficiaries_description', '')
        if target_ben:
            attrs['target_beneficiaries'] = target_ben
            attrs['beneficiaries_description'] = target_ben

        return attrs


class ProjectVerificationSerializer(serializers.Serializer):
    action = serializers.CharField()
    notes = serializers.CharField(required=False, allow_blank=True, default='')
    rejection_reason = serializers.CharField(required=False, allow_blank=True, default='')

    def validate_action(self, value):
        normalized = value.strip().upper().replace(' ', '_')
        allowed_actions = [
            'APPROVE', 'VERIFY',
            'REJECT',
            'REQUEST_CHANGES', 'DOCS_PENDING', 'REQUEST_DOCS',
            'START_REVIEW', 'UNDER_REVIEW',
            'ADD_TO_VERIFY', 'ADD_TO_QUEUE',
        ]
        if normalized not in allowed_actions:
            raise serializers.ValidationError(
                f"Action '{value}' is invalid. Allowed actions: {', '.join(allowed_actions)}"
            )
        return normalized


# Re-export proof serializers
from .proof_serializers import (
    DistributionProofSerializer,
    DistributionProofCreateSerializer,
    AdminProofDecisionSerializer,
)

