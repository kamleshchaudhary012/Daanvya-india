import os
import uuid
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from users.image_validators import validate_image_file
from csr.models import BeneficiaryDemographic


class ProjectCategory(models.TextChoices):
    HEALTH = 'HEALTH', _('Health & Healthcare')
    HUNGER_NUTRITION = 'HUNGER_NUTRITION', _('Hunger & Nutrition')
    EDUCATION = 'EDUCATION', _('Education')
    SKILL_DEVELOPMENT = 'SKILL_DEVELOPMENT', _('Skill Development & Employment')
    WOMEN_EMPOWERMENT = 'WOMEN_EMPOWERMENT', _('Women Empowerment')
    AGRICULTURE = 'AGRICULTURE', _('Agriculture & Water Resources')
    ANIMAL_HUSBANDRY = 'ANIMAL_HUSBANDRY', _('Animal Husbandry & Animal Welfare')
    ENVIRONMENT = 'ENVIRONMENT', _('Environment & Climate Action')
    RURAL_DEVELOPMENT = 'RURAL_DEVELOPMENT', _('Rural Development')
    URBAN_DEVELOPMENT = 'URBAN_DEVELOPMENT', _('Urban & Slum Development')
    CULTURE = 'CULTURE', _('Culture, Heritage & Arts')
    SOCIAL_INCLUSION = 'SOCIAL_INCLUSION', _('Social Inclusion & Welfare')
    SPORTS = 'SPORTS', _('Sports & Physical Development')
    ARMED_FORCES = 'ARMED_FORCES', _('Armed Forces Welfare')
    DISASTER_MANAGEMENT = 'DISASTER_MANAGEMENT', _('Disaster Management')
    TECH_RESEARCH = 'TECH_RESEARCH', _('Technology & Research')


class ProjectSubcategory(models.TextChoices):
    # 1. Health & Healthcare [Schedule VII Item (i)]
    HIV_HEALTHCARE = 'HIV_HEALTHCARE', _('HIV Healthcare')
    MENTAL_HEALTHCARE = 'MENTAL_HEALTHCARE', _('Mental Healthcare')
    GOVT_REPRODUCTIVE_HEALTHCARE = 'GOVT_REPRODUCTIVE_HEALTHCARE', _('Government Reproductive Healthcare')
    PREVENTIVE_HEALTHCARE = 'PREVENTIVE_HEALTHCARE', _('Preventive Healthcare & Health Camps')
    MATERNAL_CHILD_HEALTH = 'MATERNAL_CHILD_HEALTH', _('Maternal & Child Health')
    PRIMARY_HEALTHCARE_INFRA = 'PRIMARY_HEALTHCARE_INFRA', _('Primary Healthcare Infrastructure & Equipment')
    CANCER_CHRONIC_CARE = 'CANCER_CHRONIC_CARE', _('Cancer & Chronic Disease Support')

    # 2. Hunger & Nutrition [Schedule VII Item (i)]
    MALNUTRITION_ERADICATION = 'MALNUTRITION_ERADICATION', _('Malnutrition Eradication')
    COMMUNITY_KITCHENS = 'COMMUNITY_KITCHENS', _('Community Kitchens & Food Relief')
    CHILD_NUTRITION = 'CHILD_NUTRITION', _('Child & Infant Nutrition Support')
    FORTIFIED_FOOD_DISTRIBUTION = 'FORTIFIED_FOOD_DISTRIBUTION', _('Fortified Food Distribution & Supplements')

    # 3. Education [Schedule VII Item (ii)]
    PRIMARY_SECONDARY_EDUCATION = 'PRIMARY_SECONDARY_EDUCATION', _('Primary & Secondary Education')
    SPECIAL_EDUCATION_PWD = 'SPECIAL_EDUCATION_PWD', _('Special Education for Differently Abled')
    DIGITAL_STEM_EDUCATION = 'DIGITAL_STEM_EDUCATION', _('Digital Literacy & STEM Learning')
    SCHOOL_INFRASTRUCTURE = 'SCHOOL_INFRASTRUCTURE', _('School Infrastructure, Sanitation & Anganwadis')
    SCHOLARSHIPS_LEARNING = 'SCHOLARSHIPS_LEARNING', _('Scholarships & Remedial Education')

    # 4. Skill Development & Employment [Schedule VII Item (ii)]
    VOCATIONAL_SKILLS = 'VOCATIONAL_SKILLS', _('Vocational Skills Training')
    YOUTH_LIVELIHOOD = 'YOUTH_LIVELIHOOD', _('Youth Employment & Livelihood Generation')
    ARTISAN_SKILLING = 'ARTISAN_SKILLING', _('Traditional Artisan & Craft Skilling')
    GREEN_JOBS_SKILLING = 'GREEN_JOBS_SKILLING', _('Green Energy & Solar Technician Skilling')

    # 5. Women Empowerment [Schedule VII Item (iii)]
    SMALL_ENTERPRISE = 'SMALL_ENTERPRISE', _('Small Enterprise')
    MICROFINANCE = 'MICROFINANCE', _('Microfinance')
    SHG_LIVELIHOODS = 'SHG_LIVELIHOODS', _('Self-Help Groups (SHGs) & Capacity Building')
    WOMEN_SAFETY_LEGAL = 'WOMEN_SAFETY_LEGAL', _('Women Safety, Legal Aid & Counseling')
    WOMEN_SHELTERS = 'WOMEN_SHELTERS', _('Working Women Hostels & Shelter Homes')

    # 6. Agriculture & Water Resources [Schedule VII Item (iv)]
    WATER_HARVESTING = 'WATER_HARVESTING', _('Water Harvesting')
    WATER_STORAGE = 'WATER_STORAGE', _('Water Storage')
    SUSTAINABLE_FARMING = 'SUSTAINABLE_FARMING', _('Sustainable & Regenerative Agriculture')
    MICRO_IRRIGATION = 'MICRO_IRRIGATION', _('Micro-Irrigation & Drip Systems')
    WATERSHED_DEVELOPMENT = 'WATERSHED_DEVELOPMENT', _('Watershed Management & Soil Conservation')

    # 7. Animal Husbandry & Animal Welfare [Schedule VII Item (iv)]
    ANIMAL_HUSBANDRY = 'ANIMAL_HUSBANDRY', _('Animal Husbandry')
    BREED_IMPROVEMENT = 'BREED_IMPROVEMENT', _('Breed Improvement')
    VETERINARY_CARE = 'VETERINARY_CARE', _('Veterinary Care')
    GAUSHALA_CATTLE_CARE = 'GAUSHALA_CATTLE_CARE', _('Gaushalas & Livestock Support')
    ANIMAL_RESCUE_SHELTER = 'ANIMAL_RESCUE_SHELTER', _('Animal Rescue, Shelters & Anti-Cruelty')

    # 8. Environment & Climate Action [Schedule VII Item (iv)]
    AFFORESTATION = 'AFFORESTATION', _('Afforestation, Reforestation & Tree Plantation')
    RENEWABLE_ENERGY = 'RENEWABLE_ENERGY', _('Solar & Renewable Energy for Communities')
    WASTE_MANAGEMENT = 'WASTE_MANAGEMENT', _('Solid & Liquid Waste Management')
    CLEAN_WATER_RIVERS = 'CLEAN_WATER_RIVERS', _('River Cleaning & Water Body Rejuvenation')
    BIODIVERSITY_CONSERVATION = 'BIODIVERSITY_CONSERVATION', _('Flora, Fauna & Ecological Conservation')

    # 9. Rural Development [Schedule VII Item (x)]
    VILLAGE_INFRASTRUCTURE = 'VILLAGE_INFRASTRUCTURE', _('Village Internal Roads & Drainage')
    RURAL_ELECTRIFICATION = 'RURAL_ELECTRIFICATION', _('Community Solar Micro-Grids & Streetlights')
    COMMUNITY_CENTERS = 'COMMUNITY_CENTERS', _('Gram Panchayat Community Resource Centers')
    DRINKING_WATER_ACCESS = 'DRINKING_WATER_ACCESS', _('Rural Safe Drinking Water Infrastructure')

    # 10. Urban & Slum Development [Schedule VII Item (xi)]
    SLUM_SANITATION = 'SLUM_SANITATION', _('Slum Community Sanitation & Public Toilets')
    URBAN_HOUSING_UPGRADE = 'URBAN_HOUSING_UPGRADE', _('Urban Slum Dwelling & Infrastructure Upgradation')
    URBAN_WASTE_WATER = 'URBAN_WASTE_WATER', _('Decentralized Urban Waste & Sewage Management')
    URBAN_CHILD_CARE = 'URBAN_CHILD_CARE', _('Creches & Daycare for Informal Urban Workers')

    # 11. Culture, Heritage & Arts [Schedule VII Item (v)]
    ADIVASI_CULTURE_LANGUAGE = 'ADIVASI_CULTURE_LANGUAGE', _('Adivasi Culture and Language')
    HERITAGE_CONSERVATION = 'HERITAGE_CONSERVATION', _('Heritage Conservation')
    FOLK_CLASSICAL_ARTS = 'FOLK_CLASSICAL_ARTS', _('Folk and Classical Arts')
    TRADITIONAL_HANDICRAFTS = 'TRADITIONAL_HANDICRAFTS', _('Traditional Handicrafts, Weaving & Handlooms')
    PUBLIC_LIBRARIES = 'PUBLIC_LIBRARIES', _('Setting up Public Libraries & Reading Archives')

    # 12. Social Inclusion & Welfare [Schedule VII Item (iii)]
    SENIOR_CITIZEN_HOMES = 'SENIOR_CITIZEN_HOMES', _('Old Age Homes & Senior Citizen Facilities')
    PWD_WELFARE_ASSISTANCE = 'PWD_WELFARE_ASSISTANCE', _('Assistive Devices & Rehabilitation for PwD')
    ORPHANAGE_SUPPORT = 'ORPHANAGE_SUPPORT', _('Orphanages, Children Homes & Foster Care')
    TRANSGENDER_WELFARE = 'TRANSGENDER_WELFARE', _('Transgender Community Welfare & Livelihood')
    TRIBAL_COMMUNITY_WELFARE = 'TRIBAL_COMMUNITY_WELFARE', _('Social Welfare for Nomadic & Vulnerable Tribes')

    # 13. Sports & Physical Development [Schedule VII Item (vii)]
    RURAL_SPORTS_TRAINING = 'RURAL_SPORTS_TRAINING', _('Training & Promotion of Rural & Indigenous Sports')
    PARALYMPIC_SPORTS_SUPPORT = 'PARALYMPIC_SPORTS_SUPPORT', _('Paralympic & Differently-Abled Athlete Training')
    NATIONALLY_RECOGNIZED_SPORTS = 'NATIONALLY_RECOGNIZED_SPORTS', _('Nationally Recognized Sports Development')
    SPORTS_PLAYGROUND_INFRA = 'SPORTS_PLAYGROUND_INFRA', _('Community Playgrounds & Sports Facilities')

    # 14. Armed Forces Welfare [Schedule VII Item (vi)]
    WAR_WIDOWS_REHAB = 'WAR_WIDOWS_REHAB', _('Measures for War Widows & Dependents')
    ARMED_FORCES_VETERANS = 'ARMED_FORCES_VETERANS', _('Armed Forces Veterans Livelihood & Care')
    PARAMILITARY_WELFARE = 'PARAMILITARY_WELFARE', _('CAPF & CPMF Paramilitary Veterans Welfare')
    DEFENSE_PERSONNEL_FAMILY = 'DEFENSE_PERSONNEL_FAMILY', _('Education & Support for Martyr Families')

    # 15. Disaster Management [Schedule VII Item (xii)]
    DISASTER_EMERGENCY_RELIEF = 'DISASTER_EMERGENCY_RELIEF', _('Emergency Relief & Medical Aid during Calamities')
    DISASTER_REHABILITATION = 'DISASTER_REHABILITATION', _('Post-Disaster Rehabilitation & Housing')
    FLOOD_EARTHQUAKE_RESILIENCE = 'FLOOD_EARTHQUAKE_RESILIENCE', _('Flood, Cyclone & Earthquake Mitigation Infrastructure')
    COMMUNITY_PREPAREDNESS = 'COMMUNITY_PREPAREDNESS', _('Community Disaster Resilience & Volunteer Training')

    # 16. Technology & Research [Schedule VII Item (ix)]
    ACADEMIC_TECH_INCUBATOR = 'ACADEMIC_TECH_INCUBATOR', _('Technology Incubators in Academic Institutions')
    ICMR_HEALTHCARE_RESEARCH = 'ICMR_HEALTHCARE_RESEARCH', _('Medical & Healthcare R&D (ICMR/AYUSH)')
    AGRI_ENVIRONMENT_TECH = 'AGRI_ENVIRONMENT_TECH', _('Scientific Research in Agriculture & Clean Tech')
    CSIR_DST_RESEARCH_GRANTS = 'CSIR_DST_RESEARCH_GRANTS', _('R&D Contributions to CSIR / DST / IITs')


CATEGORY_SUBCATEGORY_MAP = {
    ProjectCategory.HEALTH: [
        ProjectSubcategory.HIV_HEALTHCARE,
        ProjectSubcategory.MENTAL_HEALTHCARE,
        ProjectSubcategory.GOVT_REPRODUCTIVE_HEALTHCARE,
        ProjectSubcategory.PREVENTIVE_HEALTHCARE,
        ProjectSubcategory.MATERNAL_CHILD_HEALTH,
        ProjectSubcategory.PRIMARY_HEALTHCARE_INFRA,
        ProjectSubcategory.CANCER_CHRONIC_CARE,
    ],
    ProjectCategory.HUNGER_NUTRITION: [
        ProjectSubcategory.MALNUTRITION_ERADICATION,
        ProjectSubcategory.COMMUNITY_KITCHENS,
        ProjectSubcategory.CHILD_NUTRITION,
        ProjectSubcategory.FORTIFIED_FOOD_DISTRIBUTION,
    ],
    ProjectCategory.EDUCATION: [
        ProjectSubcategory.PRIMARY_SECONDARY_EDUCATION,
        ProjectSubcategory.SPECIAL_EDUCATION_PWD,
        ProjectSubcategory.DIGITAL_STEM_EDUCATION,
        ProjectSubcategory.SCHOOL_INFRASTRUCTURE,
        ProjectSubcategory.SCHOLARSHIPS_LEARNING,
    ],
    ProjectCategory.SKILL_DEVELOPMENT: [
        ProjectSubcategory.VOCATIONAL_SKILLS,
        ProjectSubcategory.YOUTH_LIVELIHOOD,
        ProjectSubcategory.ARTISAN_SKILLING,
        ProjectSubcategory.GREEN_JOBS_SKILLING,
    ],
    ProjectCategory.WOMEN_EMPOWERMENT: [
        ProjectSubcategory.SMALL_ENTERPRISE,
        ProjectSubcategory.MICROFINANCE,
        ProjectSubcategory.SHG_LIVELIHOODS,
        ProjectSubcategory.WOMEN_SAFETY_LEGAL,
        ProjectSubcategory.WOMEN_SHELTERS,
    ],
    ProjectCategory.AGRICULTURE: [
        ProjectSubcategory.WATER_HARVESTING,
        ProjectSubcategory.WATER_STORAGE,
        ProjectSubcategory.SUSTAINABLE_FARMING,
        ProjectSubcategory.MICRO_IRRIGATION,
        ProjectSubcategory.WATERSHED_DEVELOPMENT,
    ],
    ProjectCategory.ANIMAL_HUSBANDRY: [
        ProjectSubcategory.ANIMAL_HUSBANDRY,
        ProjectSubcategory.BREED_IMPROVEMENT,
        ProjectSubcategory.VETERINARY_CARE,
        ProjectSubcategory.GAUSHALA_CATTLE_CARE,
        ProjectSubcategory.ANIMAL_RESCUE_SHELTER,
    ],
    ProjectCategory.ENVIRONMENT: [
        ProjectSubcategory.AFFORESTATION,
        ProjectSubcategory.RENEWABLE_ENERGY,
        ProjectSubcategory.WASTE_MANAGEMENT,
        ProjectSubcategory.CLEAN_WATER_RIVERS,
        ProjectSubcategory.BIODIVERSITY_CONSERVATION,
    ],
    ProjectCategory.RURAL_DEVELOPMENT: [
        ProjectSubcategory.VILLAGE_INFRASTRUCTURE,
        ProjectSubcategory.RURAL_ELECTRIFICATION,
        ProjectSubcategory.COMMUNITY_CENTERS,
        ProjectSubcategory.DRINKING_WATER_ACCESS,
    ],
    ProjectCategory.URBAN_DEVELOPMENT: [
        ProjectSubcategory.SLUM_SANITATION,
        ProjectSubcategory.URBAN_HOUSING_UPGRADE,
        ProjectSubcategory.URBAN_WASTE_WATER,
        ProjectSubcategory.URBAN_CHILD_CARE,
    ],
    ProjectCategory.CULTURE: [
        ProjectSubcategory.ADIVASI_CULTURE_LANGUAGE,
        ProjectSubcategory.HERITAGE_CONSERVATION,
        ProjectSubcategory.FOLK_CLASSICAL_ARTS,
        ProjectSubcategory.TRADITIONAL_HANDICRAFTS,
        ProjectSubcategory.PUBLIC_LIBRARIES,
    ],
    ProjectCategory.SOCIAL_INCLUSION: [
        ProjectSubcategory.SENIOR_CITIZEN_HOMES,
        ProjectSubcategory.PWD_WELFARE_ASSISTANCE,
        ProjectSubcategory.ORPHANAGE_SUPPORT,
        ProjectSubcategory.TRANSGENDER_WELFARE,
        ProjectSubcategory.TRIBAL_COMMUNITY_WELFARE,
    ],
    ProjectCategory.SPORTS: [
        ProjectSubcategory.RURAL_SPORTS_TRAINING,
        ProjectSubcategory.PARALYMPIC_SPORTS_SUPPORT,
        ProjectSubcategory.NATIONALLY_RECOGNIZED_SPORTS,
        ProjectSubcategory.SPORTS_PLAYGROUND_INFRA,
    ],
    ProjectCategory.ARMED_FORCES: [
        ProjectSubcategory.WAR_WIDOWS_REHAB,
        ProjectSubcategory.ARMED_FORCES_VETERANS,
        ProjectSubcategory.PARAMILITARY_WELFARE,
        ProjectSubcategory.DEFENSE_PERSONNEL_FAMILY,
    ],
    ProjectCategory.DISASTER_MANAGEMENT: [
        ProjectSubcategory.DISASTER_EMERGENCY_RELIEF,
        ProjectSubcategory.DISASTER_REHABILITATION,
        ProjectSubcategory.FLOOD_EARTHQUAKE_RESILIENCE,
        ProjectSubcategory.COMMUNITY_PREPAREDNESS,
    ],
    ProjectCategory.TECH_RESEARCH: [
        ProjectSubcategory.ACADEMIC_TECH_INCUBATOR,
        ProjectSubcategory.ICMR_HEALTHCARE_RESEARCH,
        ProjectSubcategory.AGRI_ENVIRONMENT_TECH,
        ProjectSubcategory.CSIR_DST_RESEARCH_GRANTS,
    ],
}


CATEGORY_SCHEDULE_VII_MAP = {
    ProjectCategory.HEALTH: 'ERADICATING_HUNGER',           # Item (i)
    ProjectCategory.HUNGER_NUTRITION: 'ERADICATING_HUNGER',  # Item (i)
    ProjectCategory.EDUCATION: 'PROMOTING_EDUCATION',       # Item (ii)
    ProjectCategory.SKILL_DEVELOPMENT: 'PROMOTING_EDUCATION', # Item (ii)
    ProjectCategory.WOMEN_EMPOWERMENT: 'GENDER_EQUALITY',   # Item (iii)
    ProjectCategory.AGRICULTURE: 'ENVIRONMENTAL_SUSTAINABILITY', # Item (iv)
    ProjectCategory.ANIMAL_HUSBANDRY: 'ENVIRONMENTAL_SUSTAINABILITY', # Item (iv)
    ProjectCategory.ENVIRONMENT: 'ENVIRONMENTAL_SUSTAINABILITY', # Item (iv)
    ProjectCategory.RURAL_DEVELOPMENT: 'RURAL_DEVELOPMENT', # Item (x)
    ProjectCategory.URBAN_DEVELOPMENT: 'SLUM_DEVELOPMENT',   # Item (xi)
    ProjectCategory.CULTURE: 'NATIONAL_HERITAGE',           # Item (v)
    ProjectCategory.SOCIAL_INCLUSION: 'GENDER_EQUALITY',    # Item (iii)
    ProjectCategory.SPORTS: 'RURAL_SPORTS',                 # Item (vii)
    ProjectCategory.ARMED_FORCES: 'ARMED_FORCES_VETERANS',   # Item (vi)
    ProjectCategory.DISASTER_MANAGEMENT: 'DISASTER_MANAGEMENT', # Item (xii)
    ProjectCategory.TECH_RESEARCH: 'TECHNOLOGY_INCUBATORS', # Item (ix)
}


class AreaType(models.TextChoices):
    RURAL = 'RURAL', _('Rural')
    URBAN = 'URBAN', _('Urban')


class ProjectStatus(models.TextChoices):
    DRAFT = 'DRAFT', _('Draft')
    SUBMITTED = 'SUBMITTED', _('Submitted for Verification')
    UNDER_REVIEW = 'UNDER_REVIEW', _('Under Review')
    DOCS_PENDING = 'DOCS_PENDING', _('Documents Pending')
    VERIFIED = 'VERIFIED', _('Verified Project')
    REJECTED = 'REJECTED', _('Rejected')
    FUNDED = 'FUNDED', _('Funded by CSR Partner')
    IN_PROGRESS = 'IN_PROGRESS', _('In Progress')
    COMPLETED = 'COMPLETED', _('Completed')
    CLOSED = 'CLOSED', _('Closed')


ProjectStatus.APPROVED = ProjectStatus.VERIFIED  # Backwards compatibility alias


class ProjectDocumentType(models.TextChoices):
    PANCHAYAT_RESOLUTION = 'PANCHAYAT_RESOLUTION', _('Gram Panchayat Resolution / NOC')
    LAND_PERMISSION = 'LAND_PERMISSION', _('Land Availability / Permission Letter')
    TECHNICAL_ESTIMATE = 'TECHNICAL_ESTIMATE', _('Detailed Technical Estimate / DPR')
    MAINTENANCE_PLAN = 'MAINTENANCE_PLAN', _('Post-Completion Maintenance Plan')
    BUDGET_BREAKDOWN = 'BUDGET_BREAKDOWN', _('Itemized Budget Breakdown')
    NGO_REGISTRATION = 'NGO_REGISTRATION', _('NGO / Sanstha Registration Certificate')
    OTHER = 'OTHER', _('Other Supporting Document')


class MilestoneStatus(models.TextChoices):
    PENDING = 'PENDING', _('Pending')
    IN_PROGRESS = 'IN_PROGRESS', _('In Progress')
    COMPLETED = 'COMPLETED', _('Completed')
    VERIFIED = 'VERIFIED', _('Verified')


class Project(models.Model):
    Status = ProjectStatus
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    short_summary = models.CharField(max_length=300)
    description = models.TextField()

    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='posted_projects'
    )
    organization = models.ForeignKey(
        'ngo.NGOProfile',
        on_delete=models.PROTECT,
        related_name='projects'
    )

    category = models.CharField(
        max_length=32,
        choices=ProjectCategory.choices,
        default=ProjectCategory.AGRICULTURE,
        db_index=True
    )
    subcategory = models.CharField(
        max_length=64,
        choices=ProjectSubcategory.choices,
        default=ProjectSubcategory.WATER_HARVESTING,
        db_index=True
    )
    area_type = models.CharField(
        max_length=16,
        choices=AreaType.choices,
        default=AreaType.RURAL,
        db_index=True
    )

    location_state = models.CharField(max_length=64, db_index=True)
    location_district = models.CharField(max_length=64, db_index=True)
    location_taluka = models.CharField(max_length=128, blank=True, default='')  # Rural: Taluka / Tehsil / Block
    location_village = models.CharField(max_length=128, blank=True, default='') # Rural: Gram Panchayat / Village
    location_city = models.CharField(max_length=128, blank=True, default='')    # Urban: City / Town
    location_ward = models.CharField(max_length=128, blank=True, default='')    # Urban: Ward / Zone
    location_pincode = models.CharField(max_length=10, blank=True, default='')

    objectives = models.TextField(blank=True, default='', help_text=_('Core project objectives'))
    expected_impact = models.TextField(blank=True, default='', help_text=_('Expected social impact and key measurable outcomes'))

    beneficiaries_count = models.PositiveIntegerField(default=0)
    target_beneficiaries = models.TextField(blank=True, default='', help_text=_('Description of target beneficiaries'))
    beneficiaries_description = models.TextField(blank=True, default='')

    estimated_cost = models.DecimalField(max_digits=12, decimal_places=2)
    required_csr_funding = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), help_text=_('Required CSR support'))
    timeline_months = models.PositiveIntegerField(default=6)

    schedule_vii_category = models.CharField(
        max_length=50,
        blank=True,
        default='',
        help_text=_('Statutory Schedule VII classification under Companies Act 2013')
    )

    status = models.CharField(
        max_length=24,
        choices=ProjectStatus.choices,
        default=ProjectStatus.DRAFT,
        db_index=True
    )

    verification_notes = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)

    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='verified_projects'
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    funded_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'category', 'created_at']),
            models.Index(fields=['organization', 'status']),
            models.Index(fields=['area_type', 'location_state', 'location_district']),
        ]

    def __str__(self):
        return f"{self.title} ({self.status})"

    @property
    def ngo(self):
        return self.organization

    @ngo.setter
    def ngo(self, value):
        self.organization = value

    @property
    def is_active(self):
        return self.status not in [ProjectStatus.REJECTED, ProjectStatus.CLOSED]

    @property
    def location_display(self):
        """Returns clear formatted location string based on rural/urban classification."""
        if self.area_type == AreaType.RURAL:
            parts = [p for p in [self.location_village, self.location_taluka, self.location_district, self.location_state] if p]
            return ", ".join(parts) if parts else f"{self.location_district}, {self.location_state}"
        else:
            parts = [p for p in [self.location_ward, self.location_city, self.location_district, self.location_state] if p]
            return ", ".join(parts) if parts else f"{self.location_district}, {self.location_state}"

    def clean(self):
        super().clean()
        if self.estimated_cost is not None and self.estimated_cost <= Decimal('0.00'):
            raise ValidationError({'estimated_cost': _('Estimated project cost must be greater than zero.')})

        if self.required_csr_funding is not None and self.estimated_cost is not None:
            if self.required_csr_funding > self.estimated_cost:
                raise ValidationError({'required_csr_funding': _('Required CSR funding cannot exceed the total estimated budget.')})
            if self.required_csr_funding < Decimal('0.00'):
                raise ValidationError({'required_csr_funding': _('Required CSR funding cannot be negative.')})

        if self.category and self.subcategory:
            allowed = CATEGORY_SUBCATEGORY_MAP.get(self.category, [])
            if self.subcategory not in allowed:
                allowed_labels = [str(s.label) for s in allowed]
                raise ValidationError({
                    'subcategory': _(f"Invalid subcategory '{self.subcategory}' for category '{self.get_category_display()}'. Allowed: {', '.join(allowed_labels)}")
                })

        if self.category and not self.schedule_vii_category:
            self.schedule_vii_category = CATEGORY_SCHEDULE_VII_MAP.get(self.category, '')

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    @property
    def is_csr_ready(self):
        """
        Determines whether the project is ready for Corporate CSR funding.
        Requires:
        1. Project itself is verified / funded / in progress / completed.
        2. Organization is an APPROVED, active NGOProfile.
        3. Organization possesses verified CSR eligibility (Rule 4 criteria + is_csr_verified).
        """
        if self.status not in [
            ProjectStatus.VERIFIED,
            ProjectStatus.FUNDED,
            ProjectStatus.IN_PROGRESS,
            ProjectStatus.COMPLETED,
        ]:
            return False
        org = getattr(self, 'organization', None)
        if not org or org.status != 'APPROVED' or not getattr(org, 'is_active', False):
            return False
        legal = getattr(org, 'legal_info', None)
        verification = getattr(org, 'verification', None)
        if not (legal and legal.is_csr_eligible):
            return False
        if not (verification and getattr(verification, 'is_csr_verified', False)):
            return False
        return True


class ProjectDocument(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='documents'
    )
    document_type = models.CharField(
        max_length=32,
        choices=ProjectDocumentType.choices,
        default=ProjectDocumentType.OTHER
    )
    file = models.FileField(upload_to='project_docs/')
    notes = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.get_document_type_display()} - {self.project.title}"


class ProjectMilestone(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='milestones'
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    target_date = models.DateField(null=True, blank=True)
    order = models.PositiveIntegerField(default=1)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    status = models.CharField(
        max_length=24,
        choices=MilestoneStatus.choices,
        default=MilestoneStatus.PENDING
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'created_at']

    def __str__(self):
        return f"Milestone #{self.order}: {self.title} ({self.status})"


class ProjectPhoto(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='photos'
    )
    file = models.ImageField(upload_to='project_photos/')
    caption = models.CharField(max_length=200, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"Photo for {self.project.title}"


class ProjectVerificationHistory(models.Model):
    """
    Immutable audit history record for project submission, review, and verification status changes.
    """
    class ActorType(models.TextChoices):
        NGO = 'NGO', _('NGO User')
        ADMIN = 'ADMIN', _('Admin User')
        SYSTEM = 'SYSTEM', _('System')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='verification_history'
    )
    action = models.CharField(max_length=64)
    from_status = models.CharField(max_length=24, blank=True)
    to_status = models.CharField(max_length=24)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    actor_type = models.CharField(
        max_length=20,
        choices=ActorType.choices,
        default=ActorType.NGO
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['project', '-created_at']),
        ]

    def __str__(self):
        return f"{self.project.title}: {self.from_status} -> {self.to_status} ({self.action})"


def distribution_proof_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f"distribution_proofs/{instance.id}/{uuid.uuid4().hex}{ext}"


class DistributionProof(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = 'SUBMITTED', _('Submitted for Review')
        UNDER_REVIEW = 'UNDER_REVIEW', _('Under Review')
        VERIFIED = 'VERIFIED', _('Verified')
        REVISION_REQUESTED = 'REVISION_REQUESTED', _('Revision Requested')
        REJECTED = 'REJECTED', _('Rejected')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    milestone = models.ForeignKey(
        ProjectMilestone,
        on_delete=models.CASCADE,
        related_name='proofs',
        help_text=_('Project milestone for which this field proof was submitted.')
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='distribution_proofs',
        null=True,
        blank=True,
        help_text=_('Associated project for convenient querying.')
    )
    photo = models.ImageField(
        upload_to=distribution_proof_path,
        validators=[validate_image_file],
        help_text=_('Field distribution photo evidence (max 5 MB, JPG/JPEG/PNG/WebP).')
    )
    caption = models.TextField(help_text=_('Detailed caption / narrative of distribution activity.'))
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        help_text=_('Field distribution GPS latitude (-90 to 90).')
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        help_text=_('Field distribution GPS longitude (-180 to 180).')
    )
    location_name = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text=_('Village, ward, district, or landmark name.')
    )
    beneficiary_count = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text=_('Number of verified beneficiaries served in this activity.')
    )
    beneficiary_type = models.CharField(
        max_length=50,
        choices=BeneficiaryDemographic.choices,
        blank=True,
        default='',
        help_text=_('Primary beneficiary demographic served.')
    )
    beneficiary_notes = models.TextField(
        blank=True,
        default='',
        help_text=_('Qualitative feedback or demographic notes.')
    )
    spent_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text=_('Actual expenditure incurred in INR for this distribution activity.')
    )
    expense_breakdown = models.JSONField(
        blank=True,
        default=dict,
        help_text=_('Structured itemized breakdown of expenses (items, quantities, unit costs).')
    )
    distribution_date = models.DateField(
        help_text=_('Date when field distribution took place.')
    )
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.SUBMITTED,
        db_index=True,
        help_text=_('Administrative review status of this proof.')
    )
    submitted_at = models.DateTimeField(auto_now_add=True, help_text=_('Timestamp when proof was submitted.'))
    reviewed_at = models.DateTimeField(null=True, blank=True, help_text=_('Timestamp when proof was reviewed.'))
    admin_notes = models.TextField(blank=True, default='', help_text=_('Internal admin notes (never displayed to public/donor).'))
    rejection_reason = models.TextField(blank=True, default='', help_text=_('Feedback returned to NGO if proof rejected or revision requested.'))
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='submitted_distribution_proofs',
        help_text=_('User account that submitted this proof.')
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_distribution_proofs',
        help_text=_('Platform administrator who reviewed this proof.')
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-submitted_at']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(latitude__isnull=True) | models.Q(latitude__gte=-90, latitude__lte=90),
                name='check_proof_latitude_range'
            ),
            models.CheckConstraint(
                condition=models.Q(longitude__isnull=True) | models.Q(longitude__gte=-180, longitude__lte=180),
                name='check_proof_longitude_range'
            ),
            models.CheckConstraint(
                condition=models.Q(spent_amount__gte=0),
                name='check_proof_spent_amount_positive'
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.project_id and self.milestone_id and hasattr(self.milestone, 'project_id'):
            self.project_id = self.milestone.project_id
        super().save(*args, **kwargs)

    @property
    def campaign_title(self):
        if self.project:
            return self.project.title
        if self.milestone and hasattr(self.milestone, 'project'):
            return self.milestone.project.title
        return ''

    @property
    def project_title(self):
        return self.campaign_title

    @property
    def milestone_title(self):
        return self.milestone.title if self.milestone else ''

    @property
    def photo_url(self):
        if self.photo and hasattr(self.photo, 'url'):
            return self.photo.url
        return ''

    def __str__(self):
        return f"Proof for {self.milestone_title} ({self.status})"

