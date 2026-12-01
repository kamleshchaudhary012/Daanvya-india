"""
Domain Services for DistributionProof.

Pure domain logic for field proof validation, submission & moderation.
Encapsulates:
- Proof creation & attachment to ProjectMilestone and Project
- Strict file validation (Pillow verification, 5MB ceiling, JPG/JPEG/PNG/WebP)
- Strict GPS coordinate ranges (-90..90 lat, -180..180 lng, nullable allowed)
- Beneficiary validation against canonical BeneficiaryDemographic choices
- Financial validation (spent_amount >= 0, isolated JSON expense_breakdown)
- Mass-assignment blocking (submitted_by, status, reviewed_by, admin_notes)
- Proof moderation state transitions:
    SUBMITTED -> UNDER_REVIEW -> VERIFIED
    UNDER_REVIEW -> REVISION_REQUESTED -> SUBMITTED (upon NGO resubmission)
    UNDER_REVIEW -> REJECTED (terminal)
- Database concurrency safety with row-level locking (select_for_update)
- Transaction atomicity
"""

from decimal import Decimal
import json
from typing import Any, Dict, List, Optional
import uuid

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone

from users.image_validators import validate_image_file
from projects.models import (
    BeneficiaryDemographic,
    DistributionProof,
    Project,
    ProjectMilestone,
)


class ProofServiceError(Exception):
    """Base exception for all proof service operations."""
    def __init__(self, message: str = "A distribution proof service error occurred.", code: str = "proof_error", details=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}


class ProofValidationError(ProofServiceError):
    """Raised when domain constraints or input validation fail."""
    def __init__(self, message: str = "Invalid input or constraint violation.", code: str = "validation_error", details=None):
        super().__init__(message, code=code, details=details)


class ProofStateError(ProofServiceError):
    """Raised when an invalid status transition is attempted on a proof."""
    def __init__(self, message: str = "Invalid status transition.", code: str = "invalid_state_transition", details=None):
        super().__init__(message, code=code, details=details)


class ProofOwnershipError(ProofServiceError):
    """Raised when caller does not own the project milestone or NGO profile."""
    def __init__(self, message: str = "Caller does not own this resource.", code: str = "ownership_denied", details=None):
        super().__init__(message, code=code, details=details)


class ProofNotFoundError(ProofServiceError):
    """Raised when a requested project, milestone, or proof is not found."""
    def __init__(self, message: str = "Resource not found or not visible.", code: str = "not_found", details=None):
        super().__init__(message, code=code, details=details)


class ProofPermissionError(ProofServiceError):
    """Raised when an operation is forbidden due to role or unapproved status."""
    def __init__(self, message: str = "Permission denied for this operation.", code: str = "permission_denied", details=None):
        super().__init__(message, code=code, details=details)


class ProofConflictError(ProofServiceError):
    """Raised when a conflict occurs."""
    def __init__(self, message: str = "A conflicting resource already exists.", code: str = "conflict_error", details=None):
        super().__init__(message, code=code, details=details)


# Aliases for backward compatibility with existing tests
CampaignServiceError = ProofServiceError
CampaignValidationError = ProofValidationError
CampaignStateError = ProofStateError
CampaignOwnershipError = ProofOwnershipError
CampaignNotFoundError = ProofNotFoundError
CampaignPermissionError = ProofPermissionError
CampaignConflictError = ProofConflictError


VALID_PROOF_TRANSITIONS = {
    DistributionProof.Status.SUBMITTED: {
        DistributionProof.Status.UNDER_REVIEW,
        DistributionProof.Status.VERIFIED,
        DistributionProof.Status.REVISION_REQUESTED,
        DistributionProof.Status.REJECTED,
    },
    DistributionProof.Status.UNDER_REVIEW: {
        DistributionProof.Status.VERIFIED,
        DistributionProof.Status.REVISION_REQUESTED,
        DistributionProof.Status.REJECTED,
    },
    DistributionProof.Status.REVISION_REQUESTED: {
        DistributionProof.Status.SUBMITTED,  # Resubmission by NGO
    },
    DistributionProof.Status.VERIFIED: set(),  # Terminal state
    DistributionProof.Status.REJECTED: set(),  # Terminal state
}


def get_distribution_proof(*args, **kwargs) -> DistributionProof:
    """
    Retrieves a DistributionProof with role-aware and visibility-aware scoping.
    Supports:
      get_distribution_proof(proof_id, user=None)
      get_distribution_proof(proof=p, user=u)
    """
    proof_id = kwargs.pop('proof_id', None)
    proof = kwargs.pop('proof', None)
    user = kwargs.pop('user', None)

    if proof is not None:
        proof_id = proof.id if hasattr(proof, 'id') else proof

    if args:
        first = args[0]
        if hasattr(first, 'email') or hasattr(first, 'is_authenticated'):
            user = first
            if len(args) > 1:
                proof_id = args[1]
        else:
            proof_id = first
            if len(args) > 1:
                user = args[1]

    if hasattr(proof_id, 'id'):
        proof_id = proof_id.id

    try:
        proof_obj = DistributionProof.objects.select_related(
            'milestone', 'milestone__project', 'milestone__project__organization', 'submitted_by', 'reviewed_by'
        ).get(id=proof_id)
    except (DistributionProof.DoesNotExist, ValueError):
        raise ProofNotFoundError("Distribution proof not found.", code="proof_not_found")

    # Admin has global read access
    if user and (getattr(user, 'role', None) == 'ADMIN' or getattr(user, 'is_staff', False)):
        return proof_obj

    # NGO can only read proofs for projects it owns
    if user and getattr(user, 'role', None) == 'NGO':
        if not hasattr(user, 'ngo_profile'):
            raise ProofOwnershipError("Access denied: You do not own this distribution proof.", code="ownership_denied")
        project_org = proof_obj.milestone.project.organization if proof_obj.milestone and proof_obj.milestone.project else None
        if not project_org or project_org.id != user.ngo_profile.id:
            raise ProofOwnershipError("Access denied: You do not own this distribution proof.", code="ownership_denied")
        return proof_obj

    # Donor / Public access: only VERIFIED proofs are visible
    if proof_obj.status == DistributionProof.Status.VERIFIED:
        return proof_obj

    raise ProofNotFoundError("Distribution proof not found or access denied.", code="proof_not_found")


def create_distribution_proof(*args, **kwargs) -> DistributionProof:
    """
    Creates and attaches a new DistributionProof to a ProjectMilestone.
    Supports:
      create_distribution_proof(user, milestone_id, data, photo_file)
      create_distribution_proof(milestone=m, user=u, photo=p, caption=..., ...)
    """
    user = kwargs.pop('user', None)
    milestone = kwargs.pop('milestone', None)
    milestone_id = kwargs.pop('milestone_id', None)
    photo_file = kwargs.pop('photo_file', None) or kwargs.pop('photo', None)
    data = kwargs.pop('data', None)

    if args:
        first = args[0]
        if hasattr(first, 'email') or hasattr(first, 'is_authenticated'):
            user = first
            if len(args) > 1:
                milestone = args[1]
            if len(args) > 2:
                data = args[2]
            if len(args) > 3:
                photo_file = args[3]
        else:
            milestone = first
            if len(args) > 1:
                user = args[1]
            if len(args) > 2:
                data = args[2]
            if len(args) > 3:
                photo_file = args[3]

    if milestone is not None:
        milestone_id = milestone.id if hasattr(milestone, 'id') else milestone

    if data is None:
        data = kwargs
    else:
        data = {**data, **kwargs}

    try:
        m_obj = ProjectMilestone.objects.select_related('project', 'project__organization').get(id=milestone_id)
    except (ProjectMilestone.DoesNotExist, ValueError):
        raise ProofNotFoundError("Milestone not found.", code="milestone_not_found")

    if not user or not user.is_authenticated:
        raise ProofPermissionError("Authentication required.", code="auth_required")

    if getattr(user, 'role', None) != 'NGO' and not user.is_staff:
        raise ProofPermissionError("Only NGO accounts can submit distribution proofs.", code="ngo_role_required")

    if not user.is_staff:
        if not hasattr(user, 'ngo_profile'):
            raise ProofPermissionError("NGO Profile does not exist.", code="no_profile")
        if m_obj.project.organization_id != user.ngo_profile.id:
            raise ProofOwnershipError("Access denied: You do not own this project milestone.", code="ownership_denied")

    if not photo_file:
        raise ProofValidationError("A photo evidence file is required.", code="missing_photo")

    try:
        validate_image_file(photo_file)
    except DjangoValidationError as exc:
        raise ProofValidationError(str(exc), code="invalid_photo")

    caption = (data.get('caption') or '').strip()
    if not caption:
        raise ProofValidationError("A caption describing the field distribution is required.", code="missing_caption")

    latitude = data.get('latitude')
    if latitude is not None and latitude != '':
        try:
            latitude = Decimal(str(latitude))
            if latitude < Decimal('-90.000000') or latitude > Decimal('90.000000'):
                raise ProofValidationError("Latitude must be between -90 and 90 degrees.", code="invalid_latitude")
        except Exception as e:
            if isinstance(e, ProofValidationError):
                raise
            raise ProofValidationError("Invalid latitude format.", code="invalid_latitude")
    else:
        latitude = None

    longitude = data.get('longitude')
    if longitude is not None and longitude != '':
        try:
            longitude = Decimal(str(longitude))
            if longitude < Decimal('-180.000000') or longitude > Decimal('180.000000'):
                raise ProofValidationError("Longitude must be between -180 and 180 degrees.", code="invalid_longitude")
        except Exception as e:
            if isinstance(e, ProofValidationError):
                raise
            raise ProofValidationError("Invalid longitude format.", code="invalid_longitude")
    else:
        longitude = None

    beneficiary_count = data.get('beneficiary_count', 0)
    try:
        beneficiary_count = int(beneficiary_count or 0)
        if beneficiary_count < 0:
            raise ProofValidationError("beneficiary_count cannot be negative.", code="invalid_beneficiary_count")
    except ValueError:
        raise ProofValidationError("beneficiary_count must be an integer.", code="invalid_beneficiary_count")

    beneficiary_type = (data.get('beneficiary_type') or '').strip()
    if beneficiary_type and beneficiary_type not in BeneficiaryDemographic.values:
        raise ProofValidationError(
            f"Invalid beneficiary_type choice '{beneficiary_type}'.",
            code="invalid_beneficiary_type",
        )

    spent_amount = data.get('spent_amount', Decimal('0.00'))
    try:
        spent_amount = Decimal(str(spent_amount or 0))
        if spent_amount < Decimal('0.00'):
            raise ProofValidationError("spent_amount cannot be negative.", code="invalid_spent_amount")
    except Exception as e:
        if isinstance(e, ProofValidationError):
            raise
        raise ProofValidationError("Invalid spent_amount format.", code="invalid_spent_amount")

    expense_breakdown = data.get('expense_breakdown', {})
    if isinstance(expense_breakdown, str):
        try:
            expense_breakdown = json.loads(expense_breakdown)
        except Exception:
            raise ProofValidationError("expense_breakdown must be a valid JSON dictionary.", code="invalid_expense_breakdown")
    if not isinstance(expense_breakdown, dict):
        raise ProofValidationError("expense_breakdown must be a valid JSON dictionary.", code="invalid_expense_breakdown")

    distribution_date = data.get('distribution_date')
    if not distribution_date:
        distribution_date = timezone.now().date()

    with transaction.atomic():
        proof = DistributionProof(
            milestone=m_obj,
            project=m_obj.project,
            submitted_by=user,
            photo=photo_file,
            caption=caption,
            latitude=latitude,
            longitude=longitude,
            location_name=(data.get('location_name') or '').strip(),
            beneficiary_count=beneficiary_count,
            beneficiary_type=beneficiary_type,
            beneficiary_notes=(data.get('beneficiary_notes') or '').strip(),
            spent_amount=spent_amount,
            expense_breakdown=expense_breakdown,
            distribution_date=distribution_date,
            status=DistributionProof.Status.SUBMITTED,
        )
        proof.full_clean()
        proof.save()

    return proof


def resubmit_distribution_proof(*args, **kwargs) -> DistributionProof:
    """
    Resubmits an existing DistributionProof that was in REVISION_REQUESTED status.
    """
    ngo_user = kwargs.pop('user', None)
    proof = kwargs.pop('proof', None)
    proof_id = kwargs.pop('proof_id', None)
    photo_file = kwargs.pop('photo_file', None) or kwargs.pop('photo', None)
    data = kwargs.pop('data', None)

    if args:
        first = args[0]
        if hasattr(first, 'email') or hasattr(first, 'is_authenticated'):
            ngo_user = first
            if len(args) > 1:
                proof = args[1]
            if len(args) > 2:
                data = args[2]
            if len(args) > 3:
                photo_file = args[3]
        else:
            proof = first
            if len(args) > 1:
                ngo_user = args[1]
            if len(args) > 2:
                data = args[2]
            if len(args) > 3:
                photo_file = args[3]

    if proof is not None:
        proof_id = proof.id if hasattr(proof, 'id') else proof

    if data is None:
        data = kwargs
    else:
        data = {**data, **kwargs}

    with transaction.atomic():
        try:
            proof_obj = DistributionProof.objects.select_for_update().select_related(
                'milestone', 'milestone__project', 'milestone__project__organization'
            ).get(id=proof_id)
        except (DistributionProof.DoesNotExist, ValueError):
            raise ProofNotFoundError("Distribution proof not found.", code="proof_not_found")

        if not ngo_user or not ngo_user.is_authenticated:
            raise ProofPermissionError("Authentication required.", code="auth_required")

        if not ngo_user.is_staff:
            if not hasattr(ngo_user, 'ngo_profile'):
                raise ProofPermissionError("NGO Profile does not exist.", code="no_profile")
            if proof_obj.milestone.project.organization_id != ngo_user.ngo_profile.id:
                raise ProofOwnershipError("Access denied: You do not own this distribution proof.", code="ownership_denied")

        if proof_obj.status != DistributionProof.Status.REVISION_REQUESTED:
            raise ProofStateError(
                f"Cannot resubmit proof in status '{proof_obj.status}'. Resubmission is only allowed for REVISION_REQUESTED proofs.",
                code="resubmit_disallowed",
            )

        if photo_file:
            try:
                validate_image_file(photo_file)
            except DjangoValidationError as exc:
                raise ProofValidationError(str(exc), code="invalid_photo")
            proof_obj.photo = photo_file

        if 'caption' in data and data['caption'].strip():
            proof_obj.caption = data['caption'].strip()

        if 'latitude' in data:
            lat = data['latitude']
            if lat is not None and lat != '':
                lat = Decimal(str(lat))
                if lat < Decimal('-90.000000') or lat > Decimal('90.000000'):
                    raise ProofValidationError("Latitude must be between -90 and 90 degrees.", code="invalid_latitude")
                proof_obj.latitude = lat
            else:
                proof_obj.latitude = None

        if 'longitude' in data:
            lng = data['longitude']
            if lng is not None and lng != '':
                lng = Decimal(str(lng))
                if lng < Decimal('-180.000000') or lng > Decimal('180.000000'):
                    raise ProofValidationError("Longitude must be between -180 and 180 degrees.", code="invalid_longitude")
                proof_obj.longitude = lng
            else:
                proof_obj.longitude = None

        if 'beneficiary_count' in data:
            b_count = int(data['beneficiary_count'])
            if b_count < 0:
                raise ProofValidationError("beneficiary_count cannot be negative.", code="invalid_beneficiary_count")
            proof_obj.beneficiary_count = b_count

        if 'beneficiary_type' in data:
            b_type = data['beneficiary_type']
            if b_type and b_type not in BeneficiaryDemographic.values:
                raise ProofValidationError("Invalid beneficiary_type choice.", code="invalid_beneficiary_type")
            proof_obj.beneficiary_type = b_type

        if 'beneficiary_notes' in data:
            proof_obj.beneficiary_notes = data['beneficiary_notes']

        if 'spent_amount' in data:
            spent = Decimal(str(data['spent_amount']))
            if spent < Decimal('0.00'):
                raise ProofValidationError("spent_amount cannot be negative.", code="invalid_spent_amount")
            proof_obj.spent_amount = spent

        if 'expense_breakdown' in data:
            exp_data = data['expense_breakdown']
            if isinstance(exp_data, str):
                try:
                    exp_data = json.loads(exp_data)
                except Exception:
                    raise ProofValidationError("expense_breakdown must be a valid JSON dictionary.", code="invalid_expense_breakdown")
            if not isinstance(exp_data, dict):
                raise ProofValidationError("expense_breakdown must be a valid JSON dictionary.", code="invalid_expense_breakdown")
            proof_obj.expense_breakdown = exp_data

        if 'distribution_date' in data and data['distribution_date']:
            proof_obj.distribution_date = data['distribution_date']

        proof_obj.status = DistributionProof.Status.SUBMITTED
        proof_obj.submitted_at = timezone.now()
        proof_obj.full_clean()
        proof_obj.save()

    return proof_obj


def start_proof_review(*args, **kwargs) -> DistributionProof:
    """
    Transitions proof from SUBMITTED to UNDER_REVIEW.
    Supports:
      start_proof_review(admin_user, proof_id, admin_notes=None)
    """
    admin_user = kwargs.pop('admin_user', None)
    proof = kwargs.pop('proof', None)
    proof_id = kwargs.pop('proof_id', None)
    admin_notes = kwargs.pop('admin_notes', None)

    if proof is not None:
        proof_id = proof.id if hasattr(proof, 'id') else proof

    if args:
        first = args[0]
        if hasattr(first, 'email') or hasattr(first, 'is_authenticated'):
            admin_user = first
            if len(args) > 1:
                proof = args[1]
            if len(args) > 2:
                admin_notes = args[2]
        else:
            proof = first
            if len(args) > 1:
                admin_user = args[1]
            if len(args) > 2:
                admin_notes = args[2]

    if proof is not None:
        proof_id = proof.id if hasattr(proof, 'id') else proof

    if not admin_user or (getattr(admin_user, 'role', None) != 'ADMIN' and not getattr(admin_user, 'is_staff', False)):
        raise ProofPermissionError("Only Platform Administrators can review distribution proofs.", code="admin_required")

    with transaction.atomic():
        try:
            proof_obj = DistributionProof.objects.select_for_update().get(id=proof_id)
        except (DistributionProof.DoesNotExist, ValueError):
            raise ProofNotFoundError("Distribution proof not found.", code="proof_not_found")

        if proof_obj.status != DistributionProof.Status.SUBMITTED:
            raise ProofStateError(
                f"Cannot start review on proof in status '{proof_obj.status}'. Must be SUBMITTED.",
                code="invalid_state_transition",
            )

        proof_obj.status = DistributionProof.Status.UNDER_REVIEW
        proof_obj.reviewed_by = admin_user
        proof_obj.reviewed_at = timezone.now()
        if admin_notes:
            proof_obj.admin_notes = admin_notes
        proof_obj.save()

    return proof_obj


def verify_distribution_proof(*args, **kwargs) -> DistributionProof:
    """
    Approves and verifies a field distribution proof.
    Transitions: UNDER_REVIEW -> VERIFIED or SUBMITTED -> VERIFIED
    """
    admin_user = kwargs.pop('admin_user', None)
    proof = kwargs.pop('proof', None)
    proof_id = kwargs.pop('proof_id', None)
    admin_notes = kwargs.pop('admin_notes', None)

    if proof is not None:
        proof_id = proof.id if hasattr(proof, 'id') else proof

    if args:
        first = args[0]
        if hasattr(first, 'email') or hasattr(first, 'is_authenticated'):
            admin_user = first
            if len(args) > 1:
                proof = args[1]
            if len(args) > 2:
                admin_notes = args[2]
        else:
            proof = first
            if len(args) > 1:
                admin_user = args[1]
            if len(args) > 2:
                admin_notes = args[2]

    if proof is not None:
        proof_id = proof.id if hasattr(proof, 'id') else proof

    if not admin_user or (getattr(admin_user, 'role', None) != 'ADMIN' and not getattr(admin_user, 'is_staff', False)):
        raise ProofPermissionError("Only Platform Administrators can verify distribution proofs.", code="admin_required")

    with transaction.atomic():
        try:
            proof_obj = DistributionProof.objects.select_for_update().select_related('milestone').get(id=proof_id)
        except (DistributionProof.DoesNotExist, ValueError):
            raise ProofNotFoundError("Distribution proof not found.", code="proof_not_found")

        allowed = VALID_PROOF_TRANSITIONS.get(proof_obj.status, set())
        if DistributionProof.Status.VERIFIED not in allowed:
            raise ProofStateError(
                f"Cannot verify proof from status '{proof_obj.status}'.",
                code="invalid_state_transition",
            )

        proof_obj.status = DistributionProof.Status.VERIFIED
        proof_obj.reviewed_by = admin_user
        proof_obj.reviewed_at = timezone.now()
        if admin_notes:
            proof_obj.admin_notes = admin_notes
        proof_obj.save()

    return proof_obj


def request_proof_revision(*args, **kwargs) -> DistributionProof:
    """
    Requests revisions from the NGO regarding proof evidence (UNDER_REVIEW -> REVISION_REQUESTED).
    """
    admin_user = kwargs.pop('admin_user', None)
    proof = kwargs.pop('proof', None)
    proof_id = kwargs.pop('proof_id', None)
    rejection_reason = kwargs.pop('rejection_reason', None)
    admin_notes = kwargs.pop('admin_notes', None)

    if proof is not None:
        proof_id = proof.id if hasattr(proof, 'id') else proof

    if args:
        first = args[0]
        if hasattr(first, 'email') or hasattr(first, 'is_authenticated'):
            admin_user = first
            if len(args) > 1:
                proof = args[1]
            if len(args) > 2:
                rejection_reason = args[2]
            if len(args) > 3:
                admin_notes = args[3]
        else:
            proof = first
            if len(args) > 1:
                admin_user = args[1]
            if len(args) > 2:
                rejection_reason = args[2]
            if len(args) > 3:
                admin_notes = args[3]

    if proof is not None:
        proof_id = proof.id if hasattr(proof, 'id') else proof

    if not admin_user or (getattr(admin_user, 'role', None) != 'ADMIN' and not getattr(admin_user, 'is_staff', False)):
        raise ProofPermissionError("Only Platform Administrators can request proof revisions.", code="admin_required")

    if not rejection_reason or not rejection_reason.strip():
        raise ProofValidationError("A rejection_reason explaining the requested revision is required.", code="missing_reason")

    with transaction.atomic():
        try:
            proof_obj = DistributionProof.objects.select_for_update().select_related('milestone').get(id=proof_id)
        except (DistributionProof.DoesNotExist, ValueError):
            raise ProofNotFoundError("Distribution proof not found.", code="proof_not_found")

        allowed = VALID_PROOF_TRANSITIONS.get(proof_obj.status, set())
        if DistributionProof.Status.REVISION_REQUESTED not in allowed:
            raise ProofStateError(
                f"Cannot request revision on proof from status '{proof_obj.status}'.",
                code="invalid_state_transition",
            )

        proof_obj.status = DistributionProof.Status.REVISION_REQUESTED
        proof_obj.reviewed_by = admin_user
        proof_obj.reviewed_at = timezone.now()
        proof_obj.rejection_reason = rejection_reason.strip()
        if admin_notes:
            proof_obj.admin_notes = admin_notes
        proof_obj.save()

    return proof_obj


def reject_distribution_proof(*args, **kwargs) -> DistributionProof:
    """
    Formally rejects a fraudulent, illegitimate, or duplicate distribution proof.
    """
    admin_user = kwargs.pop('admin_user', None)
    proof = kwargs.pop('proof', None)
    proof_id = kwargs.pop('proof_id', None)
    rejection_reason = kwargs.pop('rejection_reason', None)
    admin_notes = kwargs.pop('admin_notes', None)

    if proof is not None:
        proof_id = proof.id if hasattr(proof, 'id') else proof

    if args:
        first = args[0]
        if hasattr(first, 'email') or hasattr(first, 'is_authenticated'):
            admin_user = first
            if len(args) > 1:
                proof = args[1]
            if len(args) > 2:
                rejection_reason = args[2]
            if len(args) > 3:
                admin_notes = args[3]
        else:
            proof = first
            if len(args) > 1:
                admin_user = args[1]
            if len(args) > 2:
                rejection_reason = args[2]
            if len(args) > 3:
                admin_notes = args[3]

    if proof is not None:
        proof_id = proof.id if hasattr(proof, 'id') else proof

    if not admin_user or (getattr(admin_user, 'role', None) != 'ADMIN' and not getattr(admin_user, 'is_staff', False)):
        raise ProofPermissionError("Only Platform Administrators can reject distribution proofs.", code="admin_required")

    if not rejection_reason or not rejection_reason.strip():
        raise ProofValidationError("A rejection_reason explaining why the proof was rejected is required.", code="missing_reason")

    with transaction.atomic():
        try:
            proof_obj = DistributionProof.objects.select_for_update().select_related('milestone').get(id=proof_id)
        except (DistributionProof.DoesNotExist, ValueError):
            raise ProofNotFoundError("Distribution proof not found.", code="proof_not_found")

        allowed = VALID_PROOF_TRANSITIONS.get(proof_obj.status, set())
        if DistributionProof.Status.REJECTED not in allowed:
            raise ProofStateError(
                f"Cannot reject proof from status '{proof_obj.status}'.",
                code="invalid_state_transition",
            )

        proof_obj.status = DistributionProof.Status.REJECTED
        proof_obj.reviewed_by = admin_user
        proof_obj.reviewed_at = timezone.now()
        proof_obj.rejection_reason = rejection_reason.strip()
        if admin_notes:
            proof_obj.admin_notes = admin_notes
        proof_obj.save()

    return proof_obj
