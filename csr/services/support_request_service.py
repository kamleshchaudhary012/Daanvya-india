"""
CSR Support Request Service
===========================
Manages corporate Expressions of Interest (EOIs) / support requests, duplicate prevention,
NGO review acceptance workflows, and automated partnership initialization.
"""

from datetime import timedelta
from decimal import Decimal
import re
from typing import Optional, Dict, Any, Tuple
from django.db import models, transaction
from django.utils import timezone
from django.utils.text import slugify
from django.contrib.auth import get_user_model

from ngo.models import NGOProfile
from csr.models import (
    CSRSupportRequest,
    CSRSupportRequestStatus,
    CSRRequirement,
    CSRRequirementStatus,
    CompanyProfile,
    CompanyVerificationStatus,
    CSRAuditEntityType,
)
from csr.services.exceptions import (
    CSRValidationError,
    CSRStateError,
    CSROwnershipError,
    CSRNotFoundError,
    CSRConflictError,
    CSRPermissionError,
)
from csr.services.audit_service import record_verification_event
from csr.services.partnership_service import create_partnership_from_request

User = get_user_model()


def _validate_verified_company_user(user) -> CompanyProfile:
    """Validate user is an authenticated, active COMPANY with an APPROVED CompanyProfile."""
    if not user or not getattr(user, 'is_authenticated', False):
        raise CSROwnershipError("Authentication required.", code="unauthenticated")
    if not getattr(user, 'is_active', False):
        raise CSROwnershipError("User account is inactive.", code="inactive_user")
    if getattr(user, 'role', None) != 'COMPANY':
        raise CSROwnershipError("User does not have the COMPANY role.", code="invalid_role")

    company = CompanyProfile.objects.filter(user=user).first()
    if not company:
        raise CSROwnershipError("No company profile found for this user account.", code="company_profile_not_found")

    if company.verification_status != CompanyVerificationStatus.APPROVED:
        raise CSRPermissionError(
            f"Only verified corporate accounts can submit CSR support requests. Current status: '{company.verification_status}'.",
            code="company_not_verified",
        )

    return company


def _validate_ngo_user(user):
    """Validate user is an authenticated, active NGO with an APPROVED, active NGOProfile."""
    if not user or not getattr(user, 'is_authenticated', False):
        raise CSROwnershipError("Authentication required.", code="unauthenticated")
    if not getattr(user, 'is_active', False):
        raise CSROwnershipError("User account is inactive.", code="inactive_user")
    if getattr(user, 'role', None) != 'NGO':
        raise CSROwnershipError("User does not have the NGO role.", code="invalid_role")

    ngo_profile = NGOProfile.objects.filter(user=user).first()
    if not ngo_profile:
        raise CSROwnershipError("No NGO profile found for this user account.", code="ngo_profile_not_found")

    if ngo_profile.status != NGOProfile.Status.APPROVED:
        raise CSROwnershipError(
            "NGO account is not approved for CSR operations.",
            code="ngo_not_approved",
        )

    if not getattr(ngo_profile, 'is_active', False):
        raise CSROwnershipError(
            "NGO account is inactive.",
            code="ngo_inactive",
        )

    # Statutory CSR Eligibility Check (P0-1 Defect Fix)
    legal = getattr(ngo_profile, 'legal_info', None)
    if not legal or not legal.is_csr_eligible:
        raise CSROwnershipError(
            "NGO account does not satisfy statutory CSR eligibility criteria (CSR-1, 3-year track record, and 12A+80G or 10(23C)).",
            code="ngo_csr_ineligible",
        )

    # Admin CSR Verification Check
    verif = getattr(ngo_profile, 'verification', None)
    if not verif or not verif.is_csr_verified:
        raise CSROwnershipError(
            "NGO account has not received administrative CSR verification approval.",
            code="ngo_csr_not_verified",
        )

    return ngo_profile


def _is_support_request_participant(user, request: CSRSupportRequest) -> bool:
    """Check if the user is the author company, the requirement's owning NGO, or an ADMIN."""
    if not user or not getattr(user, 'is_authenticated', False) or not getattr(user, 'is_active', False):
        return False
    if getattr(user, 'role', None) == 'ADMIN':
        return True
    if hasattr(user, 'company_profile') and request.company == user.company_profile:
        return True
    if hasattr(user, 'ngo_profile') and request.requirement.ngo == user.ngo_profile:
        return user.ngo_profile.status == NGOProfile.Status.APPROVED and getattr(user.ngo_profile, 'is_active', False)
    return False


def get_or_create_csr_requirement_for_project(project) -> CSRRequirement:
    """
    Get or create an OPEN_FOR_CSR CSRRequirement linked to a verified Project.
    Preserves Schedule VII statutory mapping, NGO ownership, and budgets.
    """
    from projects.models import CATEGORY_SCHEDULE_VII_MAP, AreaType
    from csr.models import (
        ScheduleVIICategory,
        LocationScope,
        BeneficiaryDemographic,
    )

    # 1. Check if an active CSRRequirement already links to this project
    existing = CSRRequirement.objects.filter(
        project=project,
        status=CSRRequirementStatus.OPEN_FOR_CSR,
    ).first()
    if existing:
        return existing

    # 2. Check if any CSRRequirement links to this project
    existing_any = CSRRequirement.objects.filter(project=project).first()
    if existing_any:
        return existing_any

    # 3. Create a statutory CSRRequirement representing this verified project
    schedule_vii_cat = project.schedule_vii_category
    if not schedule_vii_cat or schedule_vii_cat not in dict(ScheduleVIICategory.choices):
        schedule_vii_cat = CATEGORY_SCHEDULE_VII_MAP.get(project.category, ScheduleVIICategory.RURAL_DEVELOPMENT)

    base_slug = slugify(f"{project.title}-{str(project.id)[:8]}")
    slug = base_slug[:255]
    counter = 1
    while CSRRequirement.objects.filter(slug=slug).exists():
        suffix = f"-{counter}"
        slug = f"{base_slug[:255-len(suffix)]}{suffix}"
        counter += 1

    budget = project.estimated_cost
    if budget < Decimal('10000.00'):
        budget = Decimal('10000.00')

    required_funding = (
        project.required_csr_funding
        if (project.required_csr_funding and project.required_csr_funding > 0)
        else project.estimated_cost
    )
    if required_funding < Decimal('10000.00'):
        required_funding = Decimal('10000.00')

    timeline_months = project.timeline_months if project.timeline_months and project.timeline_months > 0 else 6
    start_date = timezone.now().date()
    expected_completion = start_date + timedelta(days=timeline_months * 30)

    demographic = (
        BeneficiaryDemographic.URBAN_POOR
        if getattr(project, 'area_type', None) == AreaType.URBAN
        else BeneficiaryDemographic.RURAL_COMMUNITIES
    )

    requirement = CSRRequirement(
        project=project,
        ngo=project.organization,
        created_by=project.posted_by,
        title=project.title[:255],
        slug=slug,
        schedule_vii_category=schedule_vii_cat,
        state=project.location_state or 'Unknown',
        district=project.location_district or 'Unknown',
        location_scope=LocationScope.SPECIFIC_DISTRICT,
        beneficiary_demographic=demographic,
        target_beneficiary_count=max(project.beneficiaries_count, 1),
        summary=project.short_summary[:500] if project.short_summary else project.title[:500],
        detailed_description=project.description or project.short_summary or project.title,
        expected_outcomes=project.expected_impact or project.objectives or project.description or 'Community impact',
        total_estimated_budget=budget,
        required_csr_funding=required_funding,
        committed_funding=Decimal('0.00'),
        start_date=start_date,
        expected_completion_date=expected_completion,
        status=CSRRequirementStatus.OPEN_FOR_CSR,
    )
    requirement.save()
    return requirement


def create_support_request(
    company_user,
    requirement_id: Any,
    data: Dict[str, Any],
    is_project: bool = False,
) -> CSRSupportRequest:
    """
    Create a new Expression of Interest (EOI) / CSRSupportRequest for a requirement or project.
    Requirement/Project must be verified and eligible to receive corporate CSR interest.
    """
    from projects.models import Project, ProjectStatus

    company = _validate_verified_company_user(company_user)

    project_obj = None
    requirement = None

    # Step 1: Check if identifier resolves to a Project
    if is_project or Project.objects.filter(id=requirement_id).exists():
        project_obj = Project.objects.select_related('organization', 'posted_by').filter(id=requirement_id).first()
        if not project_obj:
            raise CSRNotFoundError("This project is currently unavailable. Please refresh the marketplace and try again.", code="project_not_found")
        if project_obj.status != ProjectStatus.VERIFIED:
            raise CSRValidationError(
                "This project is not currently eligible to receive CSR interest. Only verified projects can receive corporate expressions of interest.",
                code="project_not_eligible",
            )
        requirement = get_or_create_csr_requirement_for_project(project_obj)
    else:
        # Step 2: Try resolving as CSRRequirement
        try:
            requirement = CSRRequirement.objects.select_related('ngo', 'project').get(id=requirement_id)
            project_obj = requirement.project
        except (CSRRequirement.DoesNotExist, ValueError):
            # Check if identifier exists in Project
            proj = Project.objects.select_related('organization', 'posted_by').filter(id=requirement_id).first()
            if proj:
                if proj.status != ProjectStatus.VERIFIED:
                    raise CSRValidationError(
                        "This project is not currently eligible to receive CSR interest. Only verified projects can receive corporate expressions of interest.",
                        code="project_not_eligible",
                    )
                project_obj = proj
                requirement = get_or_create_csr_requirement_for_project(proj)
            else:
                raise CSRNotFoundError("This project is currently unavailable. Please refresh the marketplace and try again.", code="target_not_found")

    if requirement.status != CSRRequirementStatus.OPEN_FOR_CSR:
        raise CSRStateError(
            f"Cannot submit support request for requirement in status '{requirement.status}'. Must be OPEN_FOR_CSR.",
            code="requirement_not_open",
        )

    # Step 3: Prevent duplicate active/pending submissions
    dup_filter = models.Q(company=company, requirement=requirement, status=CSRSupportRequestStatus.PENDING_NGO_REVIEW)
    if project_obj:
        dup_filter |= models.Q(company=company, project=project_obj, status=CSRSupportRequestStatus.PENDING_NGO_REVIEW)
    if CSRSupportRequest.objects.filter(dup_filter).exists():
        raise CSRConflictError(
            "An active expression of interest from your company is already pending review for this project.",
            code="duplicate_pending_request",
        )

    # Step 4: Validate required fields and funding amount
    sanitized_data = {
        k: v for k, v in data.items()
        if k not in {
            'id', 'company', 'requirement', 'project', 'project_id', 'company_name_snapshot', 'status',
            'rejection_reason', 'withdrawal_reason', 'reviewed_by', 'reviewed_at',
            'expires_at', 'created_at', 'updated_at',
        }
    }

    funding_raw = sanitized_data.get('proposed_funding') or sanitized_data.get('proposed_funding_amount')
    if funding_raw is None:
        raise CSRValidationError(
            "Proposed CSR funding amount is required.",
            code="missing_funding",
            details={"proposed_funding": ["Proposed CSR funding amount is required."]},
        )
    try:
        funding_dec = Decimal(str(funding_raw))
    except Exception:
        raise CSRValidationError(
            "Invalid funding amount.",
            code="invalid_funding",
            details={"proposed_funding": ["Enter a valid numeric funding amount."]},
        )
    if funding_dec < Decimal('1000.00'):
        raise CSRValidationError(
            "Proposed CSR funding amount must be at least ₹1,000.00.",
            code="funding_too_low",
            details={"proposed_funding": ["Proposed CSR funding amount must be at least ₹1,000.00."]},
        )
    sanitized_data['proposed_funding'] = funding_dec
    sanitized_data.pop('proposed_funding_amount', None)

    # Validate SPOC fields
    spoc_name = str(sanitized_data.get('spoc_name') or '').strip()
    if not spoc_name:
        raise CSRValidationError(
            "Corporate SPOC name cannot be blank.",
            code="missing_spoc_name",
            details={"spoc_name": ["Corporate SPOC name cannot be blank."]},
        )
    sanitized_data['spoc_name'] = spoc_name

    spoc_email = str(sanitized_data.get('spoc_email') or '').strip()
    if not spoc_email:
        raise CSRValidationError(
            "Corporate email address cannot be blank.",
            code="missing_spoc_email",
            details={"spoc_email": ["Corporate email address cannot be blank."]},
        )
    sanitized_data['spoc_email'] = spoc_email

    spoc_phone = str(sanitized_data.get('spoc_phone') or '').strip()
    if not spoc_phone or not re.match(r'^[\+\d\s\-]{7,20}$', spoc_phone):
        raise CSRValidationError(
            "Enter a valid contact phone number (7–20 digits/characters).",
            code="invalid_spoc_phone",
            details={"spoc_phone": ["Enter a valid contact phone number (7–20 digits/characters)."]},
        )
    sanitized_data['spoc_phone'] = spoc_phone

    message = str(sanitized_data.get('message') or '').strip()
    if not message:
        raise CSRValidationError(
            "Partnership message cannot be blank.",
            code="missing_message",
            details={"message": ["Partnership message cannot be blank."]},
        )
    sanitized_data['message'] = message

    expires_at = timezone.now() + timedelta(days=60)

    with transaction.atomic():
        support_req = CSRSupportRequest(
            company=company,
            requirement=requirement,
            project=project_obj,
            company_name_snapshot=company.company_name,
            status=CSRSupportRequestStatus.PENDING_NGO_REVIEW,
            expires_at=expires_at,
            **sanitized_data,
        )
        support_req.full_clean(exclude=['company', 'requirement', 'project'])
        support_req.save()

        record_verification_event(
            entity_type=CSRAuditEntityType.REQUIREMENT,
            entity_id=requirement.id,
            old_status=requirement.status,
            new_status=requirement.status,
            actor_user=company_user,
            review_notes=f"Support request {support_req.id} submitted by company '{company.company_name}'.",
            metadata={"support_request_id": str(support_req.id), "proposed_funding": str(funding_dec)},
        )

    return support_req


def get_support_request(user, request_id: Any) -> CSRSupportRequest:
    """
    Retrieve a CSRSupportRequest scoped strictly to participants (author company, owning NGO, or Admin).
    """
    try:
        req = CSRSupportRequest.objects.select_related('company', 'requirement', 'requirement__ngo').get(id=request_id)
    except (CSRSupportRequest.DoesNotExist, ValueError):
        raise CSRNotFoundError("CSR support request not found.", code="request_not_found")

    if not _is_support_request_participant(user, req):
        raise CSRNotFoundError("CSR support request not found or access denied.", code="request_not_found")

    return req


def list_inbox_for_ngo(ngo_user, requirement_id: Optional[Any] = None, status: Optional[str] = None):
    """
    List incoming support requests for the NGO's requirements.
    """
    ngo_profile = _validate_ngo_user(ngo_user)
    qs = CSRSupportRequest.objects.filter(requirement__ngo=ngo_profile).select_related('company', 'requirement')
    if requirement_id:
        qs = qs.filter(requirement_id=requirement_id)
    if status:
        qs = qs.filter(status=status)
    return qs.order_by('-created_at')


def list_outbox_for_company(company_user, status: Optional[str] = None):
    """
    List submitted support requests for the corporate user.
    """
    if not company_user or not getattr(company_user, 'is_authenticated', False):
        raise CSROwnershipError("Authentication required.", code="unauthenticated")
    try:
        company = company_user.company_profile
    except Exception:
        raise CSROwnershipError("User has no associated company profile.", code="company_profile_not_found")

    qs = CSRSupportRequest.objects.filter(company=company).select_related('requirement', 'requirement__ngo')
    if status:
        qs = qs.filter(status=status)
    return qs.order_by('-created_at')


def withdraw_support_request(company_user, request_id: Any, reason: str = "") -> CSRSupportRequest:
    """
    Withdraw a submitted support request (PENDING_NGO_REVIEW -> WITHDRAWN).
    Only the authoring company can withdraw.
    """
    if not reason:
        raise CSRValidationError("A withdrawal reason is required.", code="missing_withdrawal_reason")

    if not company_user or not getattr(company_user, 'is_authenticated', False):
        raise CSROwnershipError("Authentication required.", code="unauthenticated")
    try:
        company = company_user.company_profile
    except Exception:
        raise CSROwnershipError("User has no associated company profile.", code="company_profile_not_found")

    with transaction.atomic():
        try:
            req = CSRSupportRequest.objects.select_for_update().get(id=request_id, company=company)
        except (CSRSupportRequest.DoesNotExist, ValueError):
            raise CSRNotFoundError("CSR support request not found.", code="request_not_found")

        if req.status != CSRSupportRequestStatus.PENDING_NGO_REVIEW:
            raise CSRStateError(
                f"Only pending requests can be withdrawn. Current status: '{req.status}'.",
                code="cannot_withdraw_non_pending",
            )

        old_status = req.status
        req.status = CSRSupportRequestStatus.WITHDRAWN
        req.withdrawal_reason = reason
        req.save(update_fields=['status', 'withdrawal_reason', 'updated_at'])

        record_verification_event(
            entity_type=CSRAuditEntityType.REQUIREMENT,
            entity_id=req.requirement_id,
            old_status=old_status,
            new_status=CSRSupportRequestStatus.WITHDRAWN,
            actor_user=company_user,
            review_notes=f"Support request {req.id} withdrawn by company: {reason}",
        )

    return req


def accept_support_request(
    ngo_user,
    request_id: Any,
    decision_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Accept a support request and atomically generate a bilateral CSRPartnership.
    Idempotent under concurrent calls.
    """
    ngo_profile = _validate_ngo_user(ngo_user)
    decision_data = decision_data or {}

    with transaction.atomic():
        try:
            req = CSRSupportRequest.objects.select_for_update().select_related('requirement').get(
                id=request_id,
                requirement__ngo=ngo_profile,
            )
        except (CSRSupportRequest.DoesNotExist, ValueError):
            raise CSRNotFoundError("CSR support request not found.", code="request_not_found")

        # Idempotent response if already accepted
        if req.status == CSRSupportRequestStatus.ACCEPTED:
            partnership = getattr(req, 'partnership', None)
            if not partnership:
                partnership = create_partnership_from_request(req)
            return {"support_request": req, "partnership": partnership}

        if req.status != CSRSupportRequestStatus.PENDING_NGO_REVIEW:
            raise CSRStateError(
                f"Cannot accept support request in status '{req.status}'. Must be PENDING_NGO_REVIEW.",
                code="invalid_acceptance_state",
            )

        old_status = req.status
        req.status = CSRSupportRequestStatus.ACCEPTED
        req.reviewed_by = ngo_user
        req.reviewed_at = timezone.now()
        req.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'updated_at'])

        # Update requirement committed funding
        requirement = CSRRequirement.objects.select_for_update().get(id=req.requirement_id)
        requirement.committed_funding += req.proposed_funding
        if requirement.committed_funding >= requirement.required_csr_funding:
            requirement.status = CSRRequirementStatus.PARTNERED
        requirement.save(update_fields=['committed_funding', 'status', 'updated_at'])

        # Create bilateral partnership
        agreed_amount = decision_data.get('agreed_funding_amount', req.proposed_funding)
        start_d = decision_data.get('execution_start_date', requirement.start_date)
        target_d = decision_data.get('target_completion_date', requirement.expected_completion_date)

        partnership = create_partnership_from_request(
            support_request=req,
            agreed_funding_amount=agreed_amount,
            execution_start_date=start_d,
            target_completion_date=target_d,
        )

        record_verification_event(
            entity_type=CSRAuditEntityType.REQUIREMENT,
            entity_id=requirement.id,
            old_status=old_status,
            new_status=CSRSupportRequestStatus.ACCEPTED,
            actor_user=ngo_user,
            review_notes=f"NGO accepted support request from '{req.company_name_snapshot}'. Partnership code: {partnership.partnership_code}.",
            metadata={"partnership_id": str(partnership.id), "partnership_code": partnership.partnership_code},
        )

    return {"support_request": req, "partnership": partnership}


def reject_support_request(ngo_user, request_id: Any, reason: str = "") -> CSRSupportRequest:
    """
    Reject a support request (PENDING_NGO_REVIEW -> REJECTED).
    Requires a non-empty reason.
    """
    if not reason:
        raise CSRValidationError("A rejection reason is mandatory.", code="missing_rejection_reason")

    ngo_profile = _validate_ngo_user(ngo_user)

    with transaction.atomic():
        try:
            req = CSRSupportRequest.objects.select_for_update().get(
                id=request_id,
                requirement__ngo=ngo_profile,
            )
        except (CSRSupportRequest.DoesNotExist, ValueError):
            raise CSRNotFoundError("CSR support request not found.", code="request_not_found")

        if req.status != CSRSupportRequestStatus.PENDING_NGO_REVIEW:
            raise CSRStateError(
                f"Cannot reject support request in status '{req.status}'. Must be PENDING_NGO_REVIEW.",
                code="cannot_reject_non_pending",
            )

        old_status = req.status
        req.status = CSRSupportRequestStatus.REJECTED
        req.rejection_reason = reason
        req.reviewed_by = ngo_user
        req.reviewed_at = timezone.now()
        req.save(update_fields=['status', 'rejection_reason', 'reviewed_by', 'reviewed_at', 'updated_at'])

        record_verification_event(
            entity_type=CSRAuditEntityType.REQUIREMENT,
            entity_id=req.requirement_id,
            old_status=old_status,
            new_status=CSRSupportRequestStatus.REJECTED,
            actor_user=ngo_user,
            review_notes=f"Support request rejected by NGO: {reason}",
        )

    return req
