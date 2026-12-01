from decimal import Decimal
import io
from PIL import Image

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status

from ngo.models import NGOProfile
from projects.models import (
    Project,
    ProjectMilestone,
    DistributionProof,
    ProjectCategory,
    ProjectSubcategory,
    AreaType,
    ProjectStatus,
    BeneficiaryDemographic,
)

User = get_user_model()


def create_test_image(filename="test_proof.jpg", size=(200, 200), color="blue", format="JPEG"):
    """Helper to generate valid in-memory image for test uploads."""
    file_obj = io.BytesIO()
    image = Image.new("RGB", size, color)
    image.save(file_obj, format=format)
    file_obj.seek(0)
    return SimpleUploadedFile(filename, file_obj.read(), content_type=f"image/{format.lower()}")


class DistributionProofAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

        # Users
        self.ngo_user_a = User.objects.create_user(
            email='ngo_a@daan.org',
            password='Password123!',
            full_name='NGO User A',
            role='NGO'
        )
        self.ngo_user_b = User.objects.create_user(
            email='ngo_b@daan.org',
            password='Password123!',
            full_name='NGO User B',
            role='NGO'
        )
        self.donor_user = User.objects.create_user(
            email='donor@daan.org',
            password='Password123!',
            full_name='Donor User',
            role='DONOR'
        )
        self.admin_user = User.objects.create_user(
            email='admin@daan.org',
            password='Password123!',
            full_name='Platform Admin',
            role='ADMIN',
            is_staff=True
        )

        # NGO Profiles
        self.ngo_profile_a = NGOProfile.objects.create(
            user=self.ngo_user_a,
            legal_name='Sanstha Alpha',
            display_name='Sanstha Alpha',
            description='Community support',
            year_established=2015,
            status='APPROVED',
            is_active=True,
        )
        self.ngo_profile_b = NGOProfile.objects.create(
            user=self.ngo_user_b,
            legal_name='Sanstha Beta',
            display_name='Sanstha Beta',
            description='Education initiative',
            year_established=2018,
            status='APPROVED',
            is_active=True,
        )


        # Projects
        self.project_a = Project.objects.create(
            organization=self.ngo_profile_a,
            posted_by=self.ngo_user_a,
            title='Clean Drinking Water Alpha',
            category=ProjectCategory.AGRICULTURE,
            subcategory=ProjectSubcategory.WATER_HARVESTING,
            area_type=AreaType.RURAL,
            location_state='Maharashtra',
            location_district='Pune',
            location_taluka='Haveli',
            location_village='Wagholi',
            estimated_cost=Decimal('500000.00'),
            required_csr_funding=Decimal('400000.00'),
            timeline_months=12,
            target_beneficiaries='500 villagers',
            status=ProjectStatus.VERIFIED,
        )
        self.milestone_a1 = ProjectMilestone.objects.create(
            project=self.project_a,
            title='Phase 1 Pipeline Installation',
            description='Lay pipes across sector 1 and 2',
            order=1,
            amount=Decimal('150000.00'),
            target_date=timezone.now().date(),
        )

        self.project_b = Project.objects.create(
            organization=self.ngo_profile_b,
            posted_by=self.ngo_user_b,
            title='Rural Library Setup Beta',
            category=ProjectCategory.EDUCATION,
            subcategory=ProjectSubcategory.PRIMARY_SECONDARY_EDUCATION,
            area_type=AreaType.RURAL,
            location_state='Karnataka',
            location_district='Dharwad',
            location_taluka='Hubli',
            location_village='Rayapur',
            estimated_cost=Decimal('300000.00'),
            required_csr_funding=Decimal('250000.00'),
            timeline_months=6,

            target_beneficiaries='200 students',
            status=ProjectStatus.VERIFIED,
        )

        self.milestone_b1 = ProjectMilestone.objects.create(
            project=self.project_b,
            title='Purchase Books & Furniture',
            description='Procure 500 books and 20 study tables',
            order=1,
            amount=Decimal('100000.00'),
            target_date=timezone.now().date(),
        )

        # Existing proof for Project A
        self.proof_a1 = DistributionProof.objects.create(
            milestone=self.milestone_a1,
            project=self.project_a,
            submitted_by=self.ngo_user_a,
            photo=create_test_image('existing_a1.jpg'),
            caption='Pipes delivered to sector 1 depot',
            location_name='Wagholi Panchayat Depot',
            latitude=Decimal('18.579300'),
            longitude=Decimal('73.983500'),
            beneficiary_count=120,
            beneficiary_type=BeneficiaryDemographic.RURAL_COMMUNITIES,
            spent_amount=Decimal('45000.00'),
            expense_breakdown={'pipe_materials': 40000, 'freight': 5000},
            distribution_date=timezone.now().date(),
            status=DistributionProof.Status.VERIFIED,
        )

        # Proof for Project B
        self.proof_b1 = DistributionProof.objects.create(
            milestone=self.milestone_b1,
            project=self.project_b,
            submitted_by=self.ngo_user_b,
            photo=create_test_image('existing_b1.jpg'),
            caption='First batch of books received',
            location_name='Rayapur Community Center',
            latitude=Decimal('15.420000'),
            longitude=Decimal('75.050000'),
            beneficiary_count=80,
            beneficiary_type=BeneficiaryDemographic.CHILDREN_EDUCATION,
            spent_amount=Decimal('20000.00'),
            expense_breakdown={'books': 20000},
            distribution_date=timezone.now().date(),
            status=DistributionProof.Status.SUBMITTED,
        )

    # ─── Multi-Tenant Isolation Tests ──────────────────────────────────────────

    def test_ngo_a_cannot_see_ngo_b_proofs(self):
        """NGO A must only receive its own distribution proofs."""
        self.client.force_authenticate(user=self.ngo_user_a)
        response = self.client.get('/api/v1/ngo/distribution-proofs/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.json()
        results = data.get('results', data) if isinstance(data, dict) else data
        proof_ids = [p['id'] for p in results]

        self.assertIn(str(self.proof_a1.id), proof_ids)
        self.assertNotIn(str(self.proof_b1.id), proof_ids)

    def test_backward_compatibility_ngo_campaigns_proofs_endpoint(self):
        """GET /api/v1/ngo/campaigns/distribution-proofs/ must return 200 OK with correct proofs."""
        self.client.force_authenticate(user=self.ngo_user_a)
        response = self.client.get('/api/v1/ngo/campaigns/distribution-proofs/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.json()
        results = data.get('results', data) if isinstance(data, dict) else data
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['id'], str(self.proof_a1.id))
        self.assertEqual(results[0]['project_title'], self.project_a.title)
        self.assertEqual(results[0]['campaign_title'], self.project_a.title)

    def test_unauthenticated_request_blocked(self):
        """Unauthenticated requests must return 401 Unauthorized."""
        response = self.client.get('/api/v1/ngo/distribution-proofs/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_non_ngo_role_blocked(self):
        """Donor role attempting to access NGO proofs must return 403 Forbidden."""
        self.client.force_authenticate(user=self.donor_user)
        response = self.client.get('/api/v1/ngo/distribution-proofs/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # ─── Status and Search Filter Tests ────────────────────────────────────────

    def test_status_filter(self):
        """Filtering by status=VERIFIED should only return verified proofs."""
        # Create a submitted proof for NGO A
        DistributionProof.objects.create(
            milestone=self.milestone_a1,
            project=self.project_a,
            submitted_by=self.ngo_user_a,
            photo=create_test_image('unverified.jpg'),
            caption='Unverified trench work',
            distribution_date=timezone.now().date(),
            status=DistributionProof.Status.SUBMITTED,
        )

        self.client.force_authenticate(user=self.ngo_user_a)
        res_verified = self.client.get('/api/v1/ngo/distribution-proofs/?status=VERIFIED')
        self.assertEqual(res_verified.status_code, status.HTTP_200_OK)
        data = res_verified.json()
        results = data.get('results', data) if isinstance(data, dict) else data
        self.assertTrue(all(p['status'] == 'VERIFIED' for p in results))

    def test_search_filter(self):
        """Search query filters caption and location."""
        self.client.force_authenticate(user=self.ngo_user_a)
        response = self.client.get('/api/v1/ngo/distribution-proofs/?search=Panchayat')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        results = data.get('results', data) if isinstance(data, dict) else data
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['id'], str(self.proof_a1.id))


    # ─── Milestone Proof Upload Tests ─────────────────────────────────────────

    def test_upload_milestone_proof_success(self):
        """NGO successfully submits a distribution proof with image, GPS, beneficiaries, and spend."""
        self.client.force_authenticate(user=self.ngo_user_a)
        photo = create_test_image('new_pipe_delivery.jpg')

        payload = {
            'photo': photo,
            'caption': 'Excavation completed and 500 meters of piping laid',
            'location_name': 'Wagholi East Wing',
            'latitude': '18.580000',
            'longitude': '73.985000',
            'beneficiary_count': '180',
            'beneficiary_type': 'RURAL_COMMUNITIES',
            'beneficiary_notes': 'Clear water pressure verified at household tap points',
            'spent_amount': '62500.00',
            'expense_breakdown': '{"excavation": 35000, "plumbing_labor": 27500}',
            'distribution_date': str(timezone.now().date()),
        }

        response = self.client.post(
            f'/api/v1/ngo/milestones/{self.milestone_a1.id}/proofs/',
            payload,
            format='multipart'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.json()
        self.assertEqual(data['status'], 'SUBMITTED')
        self.assertEqual(data['caption'], payload['caption'])
        self.assertEqual(Decimal(str(data['spent_amount'])), Decimal('62500.00'))
        self.assertEqual(data['beneficiary_count'], 180)

        # Verify DB object
        created_proof = DistributionProof.objects.get(id=data['id'])
        self.assertEqual(created_proof.project, self.project_a)
        self.assertEqual(created_proof.submitted_by, self.ngo_user_a)

    def test_upload_proof_cross_tenant_forbidden(self):
        """NGO A cannot upload proof for NGO B's milestone."""
        self.client.force_authenticate(user=self.ngo_user_a)
        photo = create_test_image('cross_tenant.jpg')

        payload = {
            'photo': photo,
            'caption': 'Malicious attempt to attach proof to another NGO milestone',
            'distribution_date': str(timezone.now().date()),
        }

        response = self.client.post(
            f'/api/v1/ngo/milestones/{self.milestone_b1.id}/proofs/',
            payload,
            format='multipart'
        )
        # Should be 404 (milestone not found in NGO A scope)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_upload_proof_validation_missing_photo(self):
        """Submitting without a photo evidence must fail with 400 Bad Request."""
        self.client.force_authenticate(user=self.ngo_user_a)
        payload = {
            'caption': 'Caption without photo',
            'distribution_date': str(timezone.now().date()),
        }

        response = self.client.post(
            f'/api/v1/ngo/milestones/{self.milestone_a1.id}/proofs/',
            payload,
            format='multipart'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_upload_proof_validation_invalid_coordinates(self):
        """Latitude > 90 must fail validation."""
        self.client.force_authenticate(user=self.ngo_user_a)
        photo = create_test_image('bad_coord.jpg')
        payload = {
            'photo': photo,
            'caption': 'Invalid GPS coordinates',
            'latitude': '95.000000',
            'longitude': '73.000000',
            'distribution_date': str(timezone.now().date()),
        }

        response = self.client.post(
            f'/api/v1/ngo/milestones/{self.milestone_a1.id}/proofs/',
            payload,
            format='multipart'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    # ─── Admin Moderation Workflow Tests ───────────────────────────────────────

    def test_admin_start_review_transition(self):
        """Admin transitions proof from SUBMITTED to UNDER_REVIEW."""
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post(
            f'/api/v1/admin/distribution-proofs/{self.proof_b1.id}/start-review/',
            {'admin_notes': 'Verification agent inspecting field photographs.'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.proof_b1.refresh_from_db()
        self.assertEqual(self.proof_b1.status, DistributionProof.Status.UNDER_REVIEW)
        self.assertEqual(self.proof_b1.reviewed_by, self.admin_user)

    def test_admin_verify_proof_transition(self):
        """Admin verifies a proof."""
        # Move proof B1 to UNDER_REVIEW first
        self.proof_b1.status = DistributionProof.Status.UNDER_REVIEW
        self.proof_b1.save()

        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post(
            f'/api/v1/admin/distribution-proofs/{self.proof_b1.id}/verify/',
            {'admin_notes': 'Field audit confirmed.'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.proof_b1.refresh_from_db()
        self.assertEqual(self.proof_b1.status, DistributionProof.Status.VERIFIED)
        self.assertIsNotNone(self.proof_b1.reviewed_at)

    def test_admin_request_changes_requires_reason(self):
        """Request changes must require a rejection_reason."""
        self.proof_b1.status = DistributionProof.Status.UNDER_REVIEW
        self.proof_b1.save()

        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post(
            f'/api/v1/admin/distribution-proofs/{self.proof_b1.id}/request-changes/',
            {'rejection_reason': ''},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # With valid reason
        response_valid = self.client.post(
            f'/api/v1/admin/distribution-proofs/{self.proof_b1.id}/request-changes/',
            {'rejection_reason': 'Photo is blurry; please provide clear picture showing vendor bill receipt.'},
            format='json'
        )
        self.assertEqual(response_valid.status_code, status.HTTP_200_OK)
        self.proof_b1.refresh_from_db()
        self.assertEqual(self.proof_b1.status, DistributionProof.Status.REVISION_REQUESTED)
        self.assertIn('blurry', self.proof_b1.rejection_reason)

    def test_admin_reject_proof_terminal_state(self):
        """Rejection is a terminal state."""
        self.proof_b1.status = DistributionProof.Status.UNDER_REVIEW
        self.proof_b1.save()

        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post(
            f'/api/v1/admin/distribution-proofs/{self.proof_b1.id}/reject/',
            {'rejection_reason': 'Duplicate invoice detected across project.'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.proof_b1.refresh_from_db()
        self.assertEqual(self.proof_b1.status, DistributionProof.Status.REJECTED)

        # Further state change must fail
        response_again = self.client.post(
            f'/api/v1/admin/distribution-proofs/{self.proof_b1.id}/verify/',
            {},
            format='json'
        )
        self.assertEqual(response_again.status_code, status.HTTP_400_BAD_REQUEST)
