"""
Daanvya India — Phase 11A Master Data Integrity Test Suite
==========================================================
Verifies strict validation and fake/duplicate record prevention across:
  1. NGO statutory legal information & certificate expiry validation.
  2. Cross-NGO uniqueness of 12A, 80G, FCRA, CSR-1, and Bank Accounts.
  3. NGO approval completeness safeguards.
  4. Corporate profile CIN/PAN validation, duplicate prevention, and document requirements on approval.
  5. CSR disbursement UTR validation, platform-wide uniqueness, and evidence requirements.
  6. Project verification prerequisites (sponsoring NGO approval, positive costs).
  7. Non-orphaned user registration profile initialization.
"""

import uuid
from decimal import Decimal
from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth import get_user_model
from rest_framework.exceptions import ValidationError as DRFValidationError

from users.serializers import UserRegisterSerializer
from ngo.models import (
    NGOProfile,
    NGOAddress,
    NGOLegalInfo,
    NGOBankInfo,
    NGOVerification,
)
from ngo.serializers import (
    NGOLegalInfoSerializer,
    NGOBankInfoSerializer,
)
from ngo.services.verification_service import change_ngo_verification_status
from csr.models import (
    CompanyProfile,
    CompanyVerificationStatus,
    CSRRequirement,
    CSRRequirementStatus,
    CSRSupportRequest,
    CSRSupportRequestStatus,
    CSRPartnership,
    CSRPartnershipStatus,
    CSRDisbursement,
    CSRDisbursementReviewStatus,
)
from csr.services.exceptions import (
    CSRValidationError,
    CSRStateError,
)
from csr.services.verification_service import approve_company
from csr.services.financial_service import (
    record_csr_disbursement,
    review_csr_disbursement,
)
from projects.models import (
    Project,
    ProjectStatus,
    ProjectCategory,
    ProjectSubcategory,
    AreaType,
    ProjectDocument,
)
from projects.services import ProjectService

User = get_user_model()


class Phase11ADataIntegrityTestCase(TestCase):
    def setUp(self):
        self.today = timezone.now().date()
        self.admin_user = User.objects.create_user(
            email="admin_audit@daanvya.org",
            password="AdminPassword123!",
            role="ADMIN",
            is_staff=True,
            is_active=True,
        )
        self.ngo_user_1 = User.objects.create_user(
            email="ngo_1@daanvya.org",
            password="NgoPassword123!",
            role="NGO",
            full_name="Seva Sanstha Trust",
            is_active=True,
        )
        self.ngo_profile_1 = NGOProfile.objects.create(
            user=self.ngo_user_1,
            legal_name="Seva Sanstha Trust",
            display_name="Seva Sanstha",
            category="EDUCATION",
            description="Dedicated to educating underprivileged children across rural India.",
            year_established=2015,
            official_email="contact@sevasanstha.org",
            official_phone="+919876543210",
            status=NGOProfile.Status.DRAFT,
            is_active=False,
        )
        self.ngo_user_2 = User.objects.create_user(
            email="ngo_2@daanvya.org",
            password="NgoPassword123!",
            role="NGO",
            full_name="Gram Vikas Foundation",
            is_active=True,
        )
        self.ngo_profile_2 = NGOProfile.objects.create(
            user=self.ngo_user_2,
            legal_name="Gram Vikas Foundation",
            display_name="Gram Vikas",
            category="RURAL",
            description="Promoting sustainable rural livelihoods and micro-irrigation systems.",
            year_established=2018,
            status=NGOProfile.Status.DRAFT,
            is_active=False,
        )

    # -------------------------------------------------------------------------
    # 1. NGO Statutory Expiry & Uniqueness Integrity
    # -------------------------------------------------------------------------

    def test_expired_12a_certificate_rejected(self):
        """Reject 12A certificate registration when validity date is in the past."""
        yesterday = self.today - timedelta(days=1)
        legal = NGOLegalInfo(
            ngo=self.ngo_profile_1,
            organisation_type="TRUST",
            registering_authority="Charity Commissioner",
            registration_number="REG-TRUST-1001",
            darpan_id="GJ/2015/001001",
            pan_number="AAATS1001A",
            registration_state="Gujarat",
            chief_trustee_name="Pravin Shah",
            chief_trustee_designation="Managing Trustee",
            has_12a=True,
            twelve_a_number="12A-CERT-1001",
            twelve_a_validity=yesterday,
        )
        with self.assertRaises(ValidationError) as ctx:
            legal.clean()
        self.assertIn("twelve_a_validity", ctx.exception.message_dict)

    def test_expired_80g_certificate_serializer_rejection(self):
        """NGOLegalInfoSerializer rejects past validity dates for 80G."""
        yesterday = (self.today - timedelta(days=1)).isoformat()
        future_date = (self.today + timedelta(days=365)).isoformat()
        payload = {
            "organisation_type": "TRUST",
            "registering_authority": "Charity Commissioner",
            "registration_number": "REG-TRUST-1002",
            "darpan_id": "GJ/2015/001002",
            "pan_number": "AAATS1002B",
            "registration_state": "Gujarat",
            "chief_trustee_name=" : "Pravin Shah",
            "chief_trustee_name": "Pravin Shah",
            "chief_trustee_designation": "Managing Trustee",
            "has_80g": True,
            "eighty_g_number": "80G-CERT-1002",
            "eighty_g_validity": yesterday,
        }
        serializer = NGOLegalInfoSerializer(data=payload)
        self.assertFalse(serializer.is_valid())
        self.assertIn("eighty_g_validity", serializer.errors)

    def test_cross_ngo_duplicate_csr1_and_12a_rejected(self):
        """Ensure CSR-1 and 12A numbers cannot be duplicated across distinct NGOs."""
        # Create baseline legal info for NGO 1
        future_date = self.today + timedelta(days=730)
        NGOLegalInfo.objects.create(
            ngo=self.ngo_profile_1,
            organisation_type="TRUST",
            registering_authority="Charity Commissioner",
            registration_number="REG-TRUST-2001",
            darpan_id="GJ/2015/002001",
            pan_number="AAATS2001C",
            registration_state="Gujarat",
            chief_trustee_name="Pravin Shah",
            chief_trustee_designation="Managing Trustee",
            has_12a=True,
            twelve_a_number="12A-SHARED-999",
            twelve_a_validity=future_date,
            has_csr_1=True,
            csr_registration_number="CSR00099999",
        )

        # Attempt to create duplicate CSR-1 and 12A on NGO 2
        legal_dup = NGOLegalInfo(
            ngo=self.ngo_profile_2,
            organisation_type="SOCIETY",
            registering_authority="Registrar of Societies",
            registration_number="REG-SOC-2002",
            darpan_id="MH/2018/002002",
            pan_number="AAATG2002D",
            registration_state="Maharashtra",
            chief_trustee_name="Sunil Patil",
            chief_trustee_designation="President",
            has_12a=True,
            twelve_a_number="12A-SHARED-999",
            twelve_a_validity=future_date,
            has_csr_1=True,
            csr_registration_number="CSR00099999",
        )
        with self.assertRaises(ValidationError) as ctx:
            legal_dup.clean()
        self.assertIn("csr_registration_number", ctx.exception.message_dict)
        self.assertIn("twelve_a_number", ctx.exception.message_dict)

    # -------------------------------------------------------------------------
    # 2. NGO Bank Account Integrity
    # -------------------------------------------------------------------------

    def test_short_account_holder_name_rejected(self):
        """Bank account holder name must be at least 3 characters."""
        bank = NGOBankInfo(
            ngo=self.ngo_profile_1,
            bank_name="State Bank of India",
            account_holder_name="A",
            account_number="123456789012",
            ifsc_code="SBIN0001234",
        )
        with self.assertRaises(ValidationError) as ctx:
            bank.clean()
        self.assertIn("account_holder_name", ctx.exception.message_dict)

    def test_cross_ngo_duplicate_bank_account_rejected(self):
        """Cross-NGO duplicate bank account (account_number + ifsc_code) is strictly prevented."""
        NGOBankInfo.objects.create(
            ngo=self.ngo_profile_1,
            bank_name="HDFC Bank",
            account_holder_name="Seva Sanstha Trust",
            account_number="987654321098",
            ifsc_code="HDFC0001234",
        )

        # Attempt duplicate on NGO 2 via model clean
        bank_dup = NGOBankInfo(
            ngo=self.ngo_profile_2,
            bank_name="HDFC Bank",
            account_holder_name="Gram Vikas Foundation",
            account_number="987654321098",
            ifsc_code="HDFC0001234",
        )
        with self.assertRaises(ValidationError) as ctx:
            bank_dup.clean()
        self.assertIn("account_number", ctx.exception.message_dict)

        # Attempt duplicate on NGO 2 via serializer
        payload = {
            "bank_name": "HDFC Bank",
            "account_holder_name": "Gram Vikas Foundation",
            "account_number": "987654321098",
            "ifsc_code": "HDFC0001234",
            "account_type": "CURRENT",
        }
        serializer = NGOBankInfoSerializer(data=payload)
        self.assertFalse(serializer.is_valid())
        self.assertIn("account_number", serializer.errors)

    # -------------------------------------------------------------------------
    # 3. NGO Approval Safeguards (Incomplete Profiles cannot be approved)
    # -------------------------------------------------------------------------

    def test_ngo_approval_prevented_without_legal_and_bank_info(self):
        """Admin endpoint rejects approving an NGO that lacks legal, bank, or address records."""
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(user=self.admin_user)
        response = client.post(f"/api/v1/admin/ngos/{self.ngo_profile_1.id}/approve/", {})
        self.assertEqual(response.status_code, 400)
        self.assertIn("legal information", response.data["detail"])

    # -------------------------------------------------------------------------
    # 4. Corporate Profile Integrity & Approval Safeguards
    # -------------------------------------------------------------------------

    def test_duplicate_company_pan_rejected(self):
        """CompanyProfile clean() and serializer prevent duplicate corporate PANs."""
        comp_user_1 = User.objects.create_user(email="csr1@apex.com", role="COMPANY")
        CompanyProfile.objects.create(
            user=comp_user_1,
            company_name="Apex Global Technologies Ltd",
            legal_name="Apex Global Technologies Limited",
            cin_number="L12345MH2020PLC123456",
            pan_number="AABCA1234F",
            registered_address="100 BKC, Mumbai",
            annual_csr_budget=Decimal("5000000.00"),
            verification_status=CompanyVerificationStatus.PENDING_VERIFICATION,
        )

        comp_user_2 = User.objects.create_user(email="csr2@other.com", role="COMPANY")
        dup_comp = CompanyProfile(
            user=comp_user_2,
            company_name="Other Technologies Ltd",
            legal_name="Other Technologies Limited",
            cin_number="L99999MH2021PLC999999",
            pan_number="AABCA1234F",  # Duplicate PAN
            registered_address="200 BKC, Mumbai",
        )
        with self.assertRaises(ValidationError) as ctx:
            dup_comp.clean()
        self.assertIn("pan_number", ctx.exception.message_dict)

    def test_approve_company_rejected_from_draft_status(self):
        """Corporate profile cannot be approved directly from DRAFT status."""
        comp_user = User.objects.create_user(email="comp_draft@test.com", role="COMPANY")
        company = CompanyProfile.objects.create(
            user=comp_user,
            company_name="Draft Corp Ltd",
            legal_name="Draft Corp Limited",
            cin_number="L11111MH2020PLC111111",
            pan_number="AABCD1111E",
            verification_status=CompanyVerificationStatus.DRAFT,
        )
        with self.assertRaises(CSRStateError) as ctx:
            approve_company(self.admin_user, company.id)
        self.assertEqual(ctx.exception.code, "company_draft_status")

    def test_approve_company_rejected_without_verification_document(self):
        """Corporate profile in PENDING_VERIFICATION cannot be approved without uploaded document."""
        comp_user = User.objects.create_user(email="comp_nodoc@test.com", role="COMPANY")
        company = CompanyProfile.objects.create(
            user=comp_user,
            company_name="No Doc Corp Ltd",
            legal_name="No Doc Corp Limited",
            cin_number="L22222MH2020PLC222222",
            pan_number="AABCD2222F",
            registered_address="Tower B, Bandra",
            verification_status=CompanyVerificationStatus.PENDING_VERIFICATION,
            verification_document=None,
        )
        with self.assertRaises(CSRValidationError) as ctx:
            approve_company(self.admin_user, company.id)
        self.assertEqual(ctx.exception.code, "missing_verification_document")

    # -------------------------------------------------------------------------
    # 5. CSR Disbursement & Bank UTR Integrity
    # -------------------------------------------------------------------------

    def test_disbursement_requires_valid_utr_format(self):
        """CSR disbursement rejects missing or invalid UTR reference formats."""
        comp_user = User.objects.create_user(email="csr_disb@test.com", role="COMPANY")
        company = CompanyProfile.objects.create(
            user=comp_user,
            company_name="Fund Corp Ltd",
            legal_name="Fund Corp Limited",
            cin_number="L33333MH2020PLC333333",
            pan_number="AABCD3333G",
            registered_address="Tech Park, Pune",
            verification_status=CompanyVerificationStatus.APPROVED,
        )
        self.ngo_profile_1.status = NGOProfile.Status.APPROVED
        self.ngo_profile_1.is_active = True
        self.ngo_profile_1.save()

        req = CSRRequirement.objects.create(
            ngo=self.ngo_profile_1,
            created_by=self.ngo_user_1,
            title="Clean Water Initiative",
            total_estimated_budget=Decimal("500000.00"),
            required_csr_funding=Decimal("500000.00"),
            start_date=self.today,
            expected_completion_date=self.today + timedelta(days=180),
            status=CSRRequirementStatus.OPEN_FOR_CSR,
        )
        sr = CSRSupportRequest.objects.create(
            company=company,
            requirement=req,
            proposed_funding=Decimal("500000.00"),
            status=CSRSupportRequestStatus.ACCEPTED,
        )
        partnership = CSRPartnership.objects.create(
            company=company,
            ngo=self.ngo_profile_1,
            requirement=req,
            support_request=sr,
            partnership_code="PT-DISB-TEST-01",
            agreed_funding_amount=Decimal("500000.00"),
            execution_start_date=self.today,
            target_completion_date=self.today + timedelta(days=180),
            status=CSRPartnershipStatus.ACTIVE,
        )

        mock_file = SimpleUploadedFile("advice.pdf", b"%PDF-1.4 Mock", content_type="application/pdf")

        # 1. Empty UTR rejected
        with self.assertRaises(CSRValidationError) as ctx:
            record_csr_disbursement(
                user=comp_user,
                partnership_id=partnership.id,
                data={"amount": "100000.00", "transfer_reference": ""},
                evidence_file=mock_file,
            )
        self.assertEqual(ctx.exception.code, "missing_transfer_reference")

        # 2. Invalid characters in UTR rejected
        with self.assertRaises(CSRValidationError) as ctx:
            record_csr_disbursement(
                user=comp_user,
                partnership_id=partnership.id,
                data={"amount": "100000.00", "transfer_reference": "UTR@#$!*&?"},
                evidence_file=mock_file,
            )
        self.assertEqual(ctx.exception.code, "invalid_transfer_reference_format")

        # 3. Legitimate UTR succeeds
        disb = record_csr_disbursement(
            user=comp_user,
            partnership_id=partnership.id,
            data={"amount": "100000.00", "transfer_reference": "HDFCR520261119001"},
            evidence_file=mock_file,
        )
        self.assertEqual(disb.transfer_reference, "HDFCR520261119001")

        # 4. Duplicate UTR rejected platform-wide
        with self.assertRaises(CSRValidationError) as ctx:
            record_csr_disbursement(
                user=comp_user,
                partnership_id=partnership.id,
                data={"amount": "50000.00", "transfer_reference": "HDFCR520261119001"},
                evidence_file=mock_file,
            )
        self.assertEqual(ctx.exception.code, "duplicate_transfer_reference")

    def test_disbursement_cannot_be_verified_without_supporting_evidence(self):
        """Admin cannot mark a disbursement VERIFIED if no bank proof was uploaded."""
        comp_user = User.objects.create_user(email="csr_nodoc@test.com", role="COMPANY")
        company = CompanyProfile.objects.create(
            user=comp_user,
            company_name="Wire Corp Ltd",
            legal_name="Wire Corp Limited",
            cin_number="L44444MH2020PLC444444",
            pan_number="AABCD4444H",
            registered_address="SEZ, Bengaluru",
            verification_status=CompanyVerificationStatus.APPROVED,
        )
        self.ngo_profile_1.status = NGOProfile.Status.APPROVED
        self.ngo_profile_1.is_active = True
        self.ngo_profile_1.save()

        req2 = CSRRequirement.objects.create(
            ngo=self.ngo_profile_1,
            created_by=self.ngo_user_1,
            title="Clean Water Initiative 2",
            total_estimated_budget=Decimal("300000.00"),
            required_csr_funding=Decimal("300000.00"),
            start_date=self.today,
            expected_completion_date=self.today + timedelta(days=180),
            status=CSRRequirementStatus.OPEN_FOR_CSR,
        )
        sr2 = CSRSupportRequest.objects.create(
            company=company,
            requirement=req2,
            proposed_funding=Decimal("300000.00"),
            status=CSRSupportRequestStatus.ACCEPTED,
        )

        partnership = CSRPartnership.objects.create(
            company=company,
            ngo=self.ngo_profile_1,
            requirement=req2,
            support_request=sr2,
            partnership_code="PT-NODOC-TEST-02",
            agreed_funding_amount=Decimal("300000.00"),
            execution_start_date=self.today,
            target_completion_date=self.today + timedelta(days=180),
            status=CSRPartnershipStatus.ACTIVE,
        )

        disb = CSRDisbursement.objects.create(
            partnership=partnership,
            reported_by=comp_user,
            amount=Decimal("100000.00"),
            transfer_reference="AXISR520261119002",
            evidence_document=None,  # No file
            review_status=CSRDisbursementReviewStatus.PENDING_REVIEW,
        )

        with self.assertRaises(CSRValidationError) as ctx:
            review_csr_disbursement(self.admin_user, disb.id, decision="VERIFY")
        self.assertEqual(ctx.exception.code, "missing_evidence_document")

    # -------------------------------------------------------------------------
    # 6. Project Verification Integrity
    # -------------------------------------------------------------------------

    def test_project_verification_fails_if_ngo_is_not_approved(self):
        """ProjectService.verify_project rejects approval if sponsoring NGO is in DRAFT."""
        project = Project.objects.create(
            title="Rural Solar Installation",
            short_summary="Installing solar panels.",
            description="Detailed solar installation for village community centre.",
            posted_by=self.ngo_user_1,
            organization=self.ngo_profile_1,  # In DRAFT status
            category=ProjectCategory.AGRICULTURE,
            subcategory=ProjectSubcategory.WATER_HARVESTING,
            area_type=AreaType.RURAL,
            location_state="Gujarat",
            location_district="Anand",
            location_village="Borsad",
            location_pincode="388540",
            estimated_cost=Decimal("250000.00"),
            status=ProjectStatus.SUBMITTED,
        )
        ProjectDocument.objects.create(
            project=project,
            file=SimpleUploadedFile("noc.pdf", b"%PDF-1.4 NOC", content_type="application/pdf"),
            uploaded_by=self.ngo_user_1,
        )

        with self.assertRaises(ValidationError) as ctx:
            ProjectService.verify_project(self.admin_user, project.id, action="VERIFY")
        self.assertIn("sponsoring NGO organization is not approved", str(ctx.exception))

    def test_project_verification_fails_with_non_positive_estimated_cost(self):
        """ProjectService.verify_project and Project.clean() reject zero or negative costs."""
        self.ngo_profile_1.status = NGOProfile.Status.APPROVED
        self.ngo_profile_1.is_active = True
        self.ngo_profile_1.save()

        project = Project(
            title="Zero Cost Project",
            short_summary="Zero cost project test.",
            description="Testing zero cost rejection.",
            posted_by=self.ngo_user_1,
            organization=self.ngo_profile_1,
            category=ProjectCategory.AGRICULTURE,
            subcategory=ProjectSubcategory.WATER_HARVESTING,
            area_type=AreaType.RURAL,
            location_state="Gujarat",
            location_district="Anand",
            location_village="Borsad",
            location_pincode="388540",
            estimated_cost=Decimal("0.00"),
            status=ProjectStatus.SUBMITTED,
        )
        with self.assertRaises(ValidationError) as ctx:
            project.clean()
        self.assertIn("estimated_cost", ctx.exception.message_dict)

    # -------------------------------------------------------------------------
    # 7. Non-Orphaned User Registration
    # -------------------------------------------------------------------------

    def test_user_registration_initializes_ngo_profile(self):
        """Registering an NGO user automatically initializes a draft NGOProfile and verification record."""
        payload = {
            "email": "fresh_ngo@daanvya.org",
            "password": "StrongPassword123!",
            "password_confirm": "StrongPassword123!",
            "role": "NGO",
            "full_name": "New Hope Sansthan",
            "organization_name": "New Hope Sansthan Trust",
        }
        serializer = UserRegisterSerializer(data=payload)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()

        self.assertTrue(hasattr(user, "ngo_profile"))
        self.assertIsNotNone(user.ngo_profile)
        self.assertEqual(user.ngo_profile.legal_name, "New Hope Sansthan Trust")
        self.assertEqual(user.ngo_profile.status, NGOProfile.Status.DRAFT)
        self.assertTrue(hasattr(user.ngo_profile, "verification"))

    # -------------------------------------------------------------------------
    # 8. Direct Save Enforcement, Shared Bank Manual Review & Review Guards
    # -------------------------------------------------------------------------

    def test_direct_save_invokes_clean_on_models(self):
        """Direct .save() on models invokes clean() without requiring external caller to invoke clean()."""
        # 1. NGOLegalInfo direct save
        NGOLegalInfo.objects.create(
            ngo=self.ngo_profile_1,
            pan_number="AABCS1234D",
            darpan_id="GJ/2021/0001",
            has_12a=True,
            twelve_a_number="12A-UNIQUE-999",
            twelve_a_validity=timezone.now().date() + timedelta(days=365),
        )
        dup_legal = NGOLegalInfo(
            ngo=self.ngo_profile_2,
            pan_number="AABCS5678D",
            darpan_id="GJ/2021/0002",
            has_12a=True,
            twelve_a_number="12A-UNIQUE-999",
            twelve_a_validity=timezone.now().date() + timedelta(days=365),
        )
        with self.assertRaises(ValidationError):
            dup_legal.save()

        # 2. Project direct save
        project = Project(
            title="Zero Cost Project",
            short_summary="Direct save test.",
            description="Testing direct save estimated_cost clean invocation.",
            posted_by=self.ngo_user_1,
            organization=self.ngo_profile_1,
            category=ProjectCategory.AGRICULTURE,
            subcategory=ProjectSubcategory.WATER_HARVESTING,
            area_type=AreaType.RURAL,
            location_state="Gujarat",
            location_district="Anand",
            location_village="Borsad",
            location_pincode="388540",
            estimated_cost=Decimal("0.00"),
            status=ProjectStatus.DRAFT,
        )
        with self.assertRaises(ValidationError):
            project.save()

    def test_shared_bank_account_compliance_verification_flow(self):
        """Shared bank account is blocked when unverified, but allowed when is_verified=True by compliance."""
        NGOBankInfo.objects.create(
            ngo=self.ngo_profile_1,
            bank_name="HDFC Bank",
            account_holder_name="Primary Foundation",
            account_number="987654321001",
            ifsc_code="HDFC0001234",
            is_verified=True,
        )
        # Attempt duplicate on NGO 2 while unverified
        shared_bank = NGOBankInfo(
            ngo=self.ngo_profile_2,
            bank_name="HDFC Bank",
            account_holder_name="Secondary Foundation",
            account_number="987654321001",
            ifsc_code="HDFC0001234",
            is_verified=False,
        )
        with self.assertRaises(ValidationError) as ctx:
            shared_bank.save()
        self.assertIn("account_number", ctx.exception.message_dict)

        # Compliance officer inspects parent-trust documentation and explicitly sets is_verified=True
        shared_bank.is_verified = True
        shared_bank.save()
        self.assertIsNotNone(shared_bank.id)

    def test_admin_approval_blocked_on_unverified_shared_bank_account(self):
        """Admin cannot approve an NGO with a shared bank account unless Compliance has explicitly verified it."""
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(user=self.admin_user)

        # NGO 1 bank info
        NGOBankInfo.objects.create(
            ngo=self.ngo_profile_1,
            bank_name="HDFC Bank",
            account_holder_name="Primary Foundation",
            account_number="998877665544",
            ifsc_code="HDFC0001234",
            is_verified=True,
        )
        # NGO 2 setup with unverified shared bank info
        self.ngo_profile_2.status = NGOProfile.Status.UNDER_REVIEW
        self.ngo_profile_2.save()
        NGOLegalInfo.objects.create(
            ngo=self.ngo_profile_2,
            pan_number="AAACS9988D",
            darpan_id="GJ/2021/9999",
        )
        NGOAddress.objects.create(
            ngo=self.ngo_profile_2,
            address_line1="123 Road",
            pincode="380001",
            state="Gujarat",
            district="Ahmedabad",
        )
        bank_2 = NGOBankInfo(
            ngo=self.ngo_profile_2,
            bank_name="HDFC Bank",
            account_holder_name="Affiliated Chapter Foundation",
            account_number="998877665544",
            ifsc_code="HDFC0001234",
            is_verified=False,
        )
        # Bypass clean for test fixture setup to simulate pre-existing unverified shared account
        super(NGOBankInfo, bank_2).save()

        # Admin approve attempt must fail
        response = client.post(f"/api/v1/admin/ngos/{self.ngo_profile_2.id}/approve/", {})
        self.assertEqual(response.status_code, 400)
        self.assertIn("Shared accounts must be explicitly verified", response.data["detail"])

    def test_disbursement_review_blocks_verification_if_utr_malformed(self):
        """review_csr_disbursement strictly rejects verifying disbursements with invalid UTR format."""
        from csr.tests.helpers import make_csr_partnership
        comp_user = User.objects.create_user(email="csr_utr_malformed@test.com", role="COMPANY")
        company = CompanyProfile.objects.create(
            user=comp_user,
            company_name="Wire Corp Ltd",
            legal_name="Wire Corp Limited",
            cin_number="L44444MH2020PLC444444",
            pan_number="AABCD4444H",
            registered_address="SEZ, Bengaluru",
            verification_status=CompanyVerificationStatus.APPROVED,
        )
        partnership = make_csr_partnership(
            company=company,
            ngo=self.ngo_profile_1,
            status=CSRPartnershipStatus.ACTIVE,
        )
        # Create disbursement with invalid UTR using super().save() to simulate legacy corrupt record
        disb = CSRDisbursement(
            partnership=partnership,
            reported_by=comp_user,
            amount=Decimal("50000.00"),
            currency="INR",
            transfer_reference="INVALID UTR WITH SPACES!",
            review_status=CSRDisbursementReviewStatus.PENDING_REVIEW,
            evidence_document=SimpleUploadedFile("advice.pdf", b"%PDF-1.4 Mock Advice", content_type="application/pdf"),
        )
        super(CSRDisbursement, disb).save()

        with self.assertRaises(CSRValidationError) as ctx:
            review_csr_disbursement(self.admin_user, disb.id, decision="VERIFY")
        self.assertIn("missing_transfer_reference", ctx.exception.code)
