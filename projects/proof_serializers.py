import json
from decimal import Decimal
from typing import Optional

from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from projects.models import (
    BeneficiaryDemographic,
    DistributionProof,
    Project,
    ProjectMilestone,
)
from users.image_validators import validate_image_file


class DistributionProofSerializer(serializers.ModelSerializer):
    """
    Authoritative detail serializer for field DistributionProof entities.
    Protects admin notes, reviewer fields, status, and submitter from client tampering.
    """
    milestone_title = serializers.CharField(source='milestone.title', read_only=True)
    project_id = serializers.UUIDField(source='milestone.project_id', read_only=True)
    project_title = serializers.CharField(source='project.title', read_only=True)
    campaign_id = serializers.UUIDField(source='project.id', read_only=True)
    campaign_title = serializers.CharField(source='project.title', read_only=True)
    photo_url = serializers.SerializerMethodField(read_only=True)
    beneficiary_type_display = serializers.CharField(source='get_beneficiary_type_display', read_only=True)
    submitted_by_name = serializers.CharField(source='submitted_by.full_name', read_only=True)
    reviewed_by_name = serializers.CharField(source='reviewed_by.full_name', read_only=True)

    class Meta:
        model = DistributionProof
        fields = [
            'id',
            'milestone',
            'milestone_title',
            'project',
            'project_id',
            'project_title',
            'campaign_id',
            'campaign_title',
            'photo',
            'photo_url',
            'caption',
            'latitude',
            'longitude',
            'location_name',
            'beneficiary_count',
            'beneficiary_type',
            'beneficiary_type_display',
            'beneficiary_notes',
            'spent_amount',
            'expense_breakdown',
            'distribution_date',
            'status',
            'submitted_by',
            'submitted_by_name',
            'submitted_at',
            'reviewed_by',
            'reviewed_by_name',
            'reviewed_at',
            'admin_notes',
            'rejection_reason',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'project',
            'project_id',
            'project_title',
            'campaign_id',
            'campaign_title',
            'milestone_title',
            'photo_url',
            'beneficiary_type_display',
            'status',
            'submitted_by',
            'submitted_by_name',
            'submitted_at',
            'reviewed_by',
            'reviewed_by_name',
            'reviewed_at',
            'admin_notes',
            'rejection_reason',
            'created_at',
            'updated_at',
        ]

    def get_photo_url(self, obj) -> Optional[str]:
        if obj.photo and hasattr(obj.photo, 'url'):
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.photo.url)
            return obj.photo.url
        return None

    def validate_photo(self, value):
        if value:
            try:
                validate_image_file(value)
            except DjangoValidationError as e:
                raise serializers.ValidationError(list(e.messages) if hasattr(e, 'messages') else str(e))
        return value

    def validate_latitude(self, value):
        if value is not None:
            if value < Decimal('-90.000000') or value > Decimal('90.000000'):
                raise serializers.ValidationError(_("Latitude must be between -90 and 90 degrees."))
        return value

    def validate_longitude(self, value):
        if value is not None:
            if value < Decimal('-180.000000') or value > Decimal('180.000000'):
                raise serializers.ValidationError(_("Longitude must be between -180 and 180 degrees."))
        return value

    def validate_beneficiary_count(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError(_("beneficiary_count cannot be negative."))
        return value

    def validate_beneficiary_type(self, value):
        if value and value not in BeneficiaryDemographic.values:
            raise serializers.ValidationError(
                _(f"Invalid demographic '{value}'. Allowed: {list(BeneficiaryDemographic.values)}.")
            )
        return value

    def validate_spent_amount(self, value):
        if value is not None and value < Decimal('0.00'):
            raise serializers.ValidationError(_("spent_amount cannot be negative."))
        return value

    def validate_expense_breakdown(self, value):
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except Exception:
                raise serializers.ValidationError(_("expense_breakdown must be a valid JSON object."))
        if not isinstance(value, dict):
            raise serializers.ValidationError(_("expense_breakdown must be a JSON object (dictionary)."))
        return value

    def validate(self, data):
        # Explicit adversarial sanitization: strip client tampering
        for forbidden in ['status', 'submitted_by', 'reviewed_by', 'reviewed_at', 'admin_notes', 'rejection_reason']:
            if forbidden in self.initial_data:
                data.pop(forbidden, None)
        return data


class DistributionProofCreateSerializer(serializers.ModelSerializer):
    """
    Lightweight upload serializer for NGO field report submission.
    """
    class Meta:
        model = DistributionProof
        fields = [
            'photo',
            'caption',
            'latitude',
            'longitude',
            'location_name',
            'beneficiary_count',
            'beneficiary_type',
            'beneficiary_notes',
            'spent_amount',
            'expense_breakdown',
            'distribution_date',
        ]

    def validate_photo(self, value):
        if not value:
            raise serializers.ValidationError(_("A field distribution photo is required."))
        try:
            validate_image_file(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(list(e.messages) if hasattr(e, 'messages') else str(e))
        return value

    def validate_latitude(self, value):
        if value is not None:
            if value < Decimal('-90.000000') or value > Decimal('90.000000'):
                raise serializers.ValidationError(_("Latitude must be between -90 and 90 degrees."))
        return value

    def validate_longitude(self, value):
        if value is not None:
            if value < Decimal('-180.000000') or value > Decimal('180.000000'):
                raise serializers.ValidationError(_("Longitude must be between -180 and 180 degrees."))
        return value

    def validate_beneficiary_count(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError(_("beneficiary_count cannot be negative."))
        return value

    def validate_beneficiary_type(self, value):
        if value and value not in BeneficiaryDemographic.values:
            raise serializers.ValidationError(
                _(f"Invalid demographic '{value}'. Allowed: {list(BeneficiaryDemographic.values)}.")
            )
        return value

    def validate_spent_amount(self, value):
        if value is not None and value < Decimal('0.00'):
            raise serializers.ValidationError(_("spent_amount cannot be negative."))
        return value

    def validate_expense_breakdown(self, value):
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except Exception:
                raise serializers.ValidationError(_("expense_breakdown must be a valid JSON object."))
        if not isinstance(value, dict):
            raise serializers.ValidationError(_("expense_breakdown must be a JSON object (dictionary)."))
        return value


class AdminProofDecisionSerializer(serializers.Serializer):
    """
    Serializer for admin moderation actions (start-review, verify, request-changes, reject).
    """
    admin_notes = serializers.CharField(required=False, allow_blank=True, default='')
    rejection_reason = serializers.CharField(required=False, allow_blank=True, default='')
