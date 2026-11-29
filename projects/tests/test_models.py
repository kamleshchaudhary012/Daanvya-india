from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile

from ngo.models import NGOProfile
from projects.models import (
    Project,
    ProjectDocument,
    ProjectMilestone,
    ProjectPhoto,
    ProjectCategory,
    ProjectSubcategory,
    AreaType,
    ProjectStatus,
    ProjectDocumentType,
    MilestoneStatus,
)

User = get_user_model()


class ProjectModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='gramin_vikas@test.org',
            password='Password123!',
            full_name='Ram Charan',
            role='NGO'
        )
        self.ngo = NGOProfile.objects.create(
            user=self.user,
            legal_name='Gramin Vikas Sanstha Trust',
            display_name='Gramin Vikas Sanstha',
            category='RURAL',
            year_established=2015,
            status=NGOProfile.Status.APPROVED,
            is_active=True
        )

    def test_create_project_defaults(self):
        project = Project.objects.create(
            title='Clean Drinking Water Borewell and RO Plant',
            short_summary='Installation of 2 solar-powered RO water units for 450 families.',
            description='Detailed rural water purification project description.',
            posted_by=self.user,
            organization=self.ngo,
            category=ProjectCategory.AGRICULTURE,
            subcategory=ProjectSubcategory.WATER_HARVESTING,
            area_type=AreaType.RURAL,
            location_state='Maharashtra',
            location_district='Pune',
            location_village='Koregaon Bhima',
            location_pincode='412207',
            beneficiaries_count=1800,
            beneficiaries_description='450 rural households and village primary school students',
            estimated_cost=Decimal('450000.00'),
            required_csr_funding=Decimal('400000.00'),
            timeline_months=6,
        )

        self.assertEqual(project.status, ProjectStatus.DRAFT)
        self.assertEqual(str(project), f"Clean Drinking Water Borewell and RO Plant ({ProjectStatus.DRAFT})")
        self.assertEqual(project.organization.display_name, 'Gramin Vikas Sanstha')
        self.assertEqual(project.estimated_cost, Decimal('450000.00'))
        self.assertEqual(project.required_csr_funding, Decimal('400000.00'))

    def test_project_category_choices_alignment(self):
        # Verify 16 comprehensive CSR project categories exist
        self.assertEqual(len(ProjectCategory.choices), 16)
        # Verify 5 original project guide domains preserved
        self.assertIn('HEALTH', ProjectCategory.values)
        self.assertIn('AGRICULTURE', ProjectCategory.values)
        self.assertIn('WOMEN_EMPOWERMENT', ProjectCategory.values)
        self.assertIn('ANIMAL_HUSBANDRY', ProjectCategory.values)
        self.assertIn('CULTURE', ProjectCategory.values)
        # Verify additional Schedule VII categories
        self.assertIn('HUNGER_NUTRITION', ProjectCategory.values)
        self.assertIn('EDUCATION', ProjectCategory.values)
        self.assertIn('SKILL_DEVELOPMENT', ProjectCategory.values)
        self.assertIn('ENVIRONMENT', ProjectCategory.values)
        self.assertIn('RURAL_DEVELOPMENT', ProjectCategory.values)
        self.assertIn('URBAN_DEVELOPMENT', ProjectCategory.values)
        self.assertIn('SOCIAL_INCLUSION', ProjectCategory.values)
        self.assertIn('SPORTS', ProjectCategory.values)
        self.assertIn('ARMED_FORCES', ProjectCategory.values)
        self.assertIn('DISASTER_MANAGEMENT', ProjectCategory.values)
        self.assertIn('TECH_RESEARCH', ProjectCategory.values)
        
        # Verify subcategory choices exist and preserve all 13 guide subcategories
        self.assertEqual(len(ProjectSubcategory.choices), 74)
        guide_subcats = [
            'HIV_HEALTHCARE', 'MENTAL_HEALTHCARE', 'GOVT_REPRODUCTIVE_HEALTHCARE',
            'WATER_HARVESTING', 'WATER_STORAGE',
            'SMALL_ENTERPRISE', 'MICROFINANCE',
            'ANIMAL_HUSBANDRY', 'BREED_IMPROVEMENT', 'VETERINARY_CARE',
            'ADIVASI_CULTURE_LANGUAGE', 'HERITAGE_CONSERVATION', 'FOLK_CLASSICAL_ARTS',
        ]
        for subcat in guide_subcats:
            self.assertIn(subcat, ProjectSubcategory.values)

    def test_project_status_choices(self):
        self.assertEqual(len(ProjectStatus.choices), 10)
        self.assertIn('DRAFT', ProjectStatus.values)
        self.assertIn('SUBMITTED', ProjectStatus.values)
        self.assertIn('UNDER_REVIEW', ProjectStatus.values)
        self.assertIn('DOCS_PENDING', ProjectStatus.values)
        self.assertIn('VERIFIED', ProjectStatus.values)
        self.assertIn('REJECTED', ProjectStatus.values)
        self.assertIn('FUNDED', ProjectStatus.values)
        self.assertIn('IN_PROGRESS', ProjectStatus.values)
        self.assertIn('COMPLETED', ProjectStatus.values)
        self.assertIn('CLOSED', ProjectStatus.values)

    def test_project_document_creation(self):
        project = Project.objects.create(
            title='Primary Health Center Equipment Support',
            short_summary='Upgrading rural diagnostic center.',
            description='Health care machinery procurement.',
            posted_by=self.user,
            organization=self.ngo,
            category=ProjectCategory.HEALTH,
            subcategory=ProjectSubcategory.HIV_HEALTHCARE,
            area_type=AreaType.RURAL,
            location_state='Maharashtra',
            location_district='Satara',
            location_village='Wai',
            location_pincode='412803',
            estimated_cost=Decimal('800000.00'),
        )

        dummy_file = SimpleUploadedFile("panchayat_resolution.pdf", b"dummy resolution content", content_type="application/pdf")
        doc = ProjectDocument.objects.create(
            project=project,
            document_type=ProjectDocumentType.PANCHAYAT_RESOLUTION,
            file=dummy_file,
            notes='Signed by Gram Pradhan on Oct 10, 2026',
            uploaded_by=self.user,
        )

        self.assertEqual(doc.project, project)
        self.assertEqual(doc.document_type, ProjectDocumentType.PANCHAYAT_RESOLUTION)
        self.assertIn('Gram Panchayat Resolution', str(doc))

    def test_project_milestone_creation(self):
        project = Project.objects.create(
            title='Smart Mental Healthcare Telemedicine Center',
            short_summary='Setting up 3 mental health guidance centers.',
            description='Healthcare enhancement.',
            posted_by=self.user,
            organization=self.ngo,
            category=ProjectCategory.HEALTH,
            subcategory=ProjectSubcategory.MENTAL_HEALTHCARE,
            area_type=AreaType.RURAL,
            location_state='Maharashtra',
            location_district='Nagpur',
            location_village='Umred',
            location_pincode='441203',
            estimated_cost=Decimal('300000.00'),
        )

        milestone1 = ProjectMilestone.objects.create(
            project=project,
            order=1,
            title='Hardware Procurement',
            description='Buying 3 smart boards and projectors',
            amount=Decimal('180000.00'),
            status=MilestoneStatus.PENDING,
        )

        milestone2 = ProjectMilestone.objects.create(
            project=project,
            order=2,
            title='Installation & Teacher Training',
            description='Installation and 2-week training',
            amount=Decimal('120000.00'),
            status=MilestoneStatus.PENDING,
        )

        self.assertEqual(project.milestones.count(), 2)
        self.assertEqual(milestone1.amount, Decimal('180000.00'))
        self.assertEqual(str(milestone1), "Milestone #1: Hardware Procurement (PENDING)")

    def test_project_photo_creation(self):
        project = Project.objects.create(
            title='Water Harvesting Pond Project',
            short_summary='Creating 5 check dams for water storage.',
            description='Community agriculture project.',
            posted_by=self.user,
            organization=self.ngo,
            category=ProjectCategory.AGRICULTURE,
            subcategory=ProjectSubcategory.WATER_STORAGE,
            area_type=AreaType.RURAL,
            location_state='Maharashtra',
            location_district='Nashik',
            location_village='Trimbakeshwar',
            location_pincode='422212',
            estimated_cost=Decimal('250000.00'),
        )

        dummy_img = SimpleUploadedFile("village_land.jpg", b"image content", content_type="image/jpeg")
        photo = ProjectPhoto.objects.create(
            project=project,
            file=dummy_img,
            caption='Proposed plantation site at village border'
        )

        self.assertEqual(project.photos.count(), 1)
        self.assertEqual(photo.caption, 'Proposed plantation site at village border')
