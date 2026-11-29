import uuid
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _


class StateType(models.TextChoices):
    STATE = 'STATE', _('State')
    UNION_TERRITORY = 'UT', _('Union Territory')


class State(models.Model):
    """
    Official State or Union Territory of India per Government of India LGD.
    """
    lgd_code = models.PositiveIntegerField(unique=True, db_index=True, help_text=_('Official LGD Code'))
    name = models.CharField(max_length=128, db_index=True, help_text=_('State/UT Name in English'))
    state_type = models.CharField(
        max_length=16,
        choices=StateType.choices,
        default=StateType.STATE,
        db_index=True,
    )
    census_2011_code = models.CharField(max_length=16, blank=True, default='')
    state_code_short = models.CharField(max_length=8, blank=True, default='', help_text=_('e.g. GJ, RJ, MH'))
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = _('State / Union Territory')
        verbose_name_plural = _('States & Union Territories')
        indexes = [
            models.Index(fields=['name', 'is_active']),
        ]

    def __str__(self):
        return f"{self.name} (LGD: {self.lgd_code})"


class District(models.Model):
    """
    Official District per Government of India LGD.
    """
    lgd_code = models.PositiveIntegerField(unique=True, db_index=True, help_text=_('Official LGD District Code'))
    state = models.ForeignKey(State, on_delete=models.CASCADE, related_name='districts')
    name = models.CharField(max_length=128, db_index=True, help_text=_('District Name in English'))
    census_2011_code = models.CharField(max_length=16, blank=True, default='')
    headquarters = models.CharField(max_length=128, blank=True, default='')
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = _('District')
        verbose_name_plural = _('Districts')
        unique_together = [['state', 'name']]
        indexes = [
            models.Index(fields=['state', 'name']),
            models.Index(fields=['state', 'is_active']),
        ]

    def __str__(self):
        return f"{self.name}, {self.state.name} (LGD: {self.lgd_code})"


class SubDistrict(models.Model):
    """
    Official Sub-District / Taluka / Tehsil / Mandal per Government of India LGD.
    """
    lgd_code = models.PositiveIntegerField(unique=True, db_index=True, help_text=_('Official LGD Sub-District Code'))
    district = models.ForeignKey(District, on_delete=models.CASCADE, related_name='subdistricts')
    name = models.CharField(max_length=128, db_index=True, help_text=_('Taluka / Tehsil / Sub-District Name'))
    census_2011_code = models.CharField(max_length=16, blank=True, default='')
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = _('Sub-District / Taluka / Tehsil')
        verbose_name_plural = _('Sub-Districts / Talukas / Tehsils')
        unique_together = [['district', 'name']]
        indexes = [
            models.Index(fields=['district', 'name']),
            models.Index(fields=['district', 'is_active']),
        ]

    def __str__(self):
        return f"{self.name} (Taluka), {self.district.name}"


class Block(models.Model):
    """
    Development Block (C.D. Block) per Government of India LGD.
    """
    lgd_code = models.PositiveIntegerField(unique=True, db_index=True, help_text=_('Official LGD Block Code'))
    district = models.ForeignKey(District, on_delete=models.CASCADE, related_name='blocks')
    name = models.CharField(max_length=128, db_index=True, help_text=_('Development Block Name'))
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = _('Development Block')
        verbose_name_plural = _('Development Blocks')
        unique_together = [['district', 'name']]
        indexes = [
            models.Index(fields=['district', 'name']),
        ]

    def __str__(self):
        return f"{self.name} (Block), {self.district.name}"


class GramPanchayat(models.Model):
    """
    Gram Panchayat per Government of India LGD.
    """
    lgd_code = models.PositiveIntegerField(unique=True, db_index=True, help_text=_('Official LGD GP Code'))
    district = models.ForeignKey(District, on_delete=models.CASCADE, related_name='gram_panchayats')
    block = models.ForeignKey(
        Block,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gram_panchayats',
    )
    subdistrict = models.ForeignKey(
        SubDistrict,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gram_panchayats',
    )
    name = models.CharField(max_length=128, db_index=True, help_text=_('Gram Panchayat Name'))
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = _('Gram Panchayat')
        verbose_name_plural = _('Gram Panchayats')
        indexes = [
            models.Index(fields=['district', 'name']),
            models.Index(fields=['block', 'name']),
            models.Index(fields=['subdistrict', 'name']),
        ]

    def __str__(self):
        return f"{self.name} (GP), {self.district.name}"


class Village(models.Model):
    """
    Official Revenue Village per Government of India LGD.
    """
    lgd_code = models.PositiveIntegerField(unique=True, db_index=True, help_text=_('Official LGD Village Code'))
    district = models.ForeignKey(District, on_delete=models.CASCADE, related_name='villages')
    subdistrict = models.ForeignKey(SubDistrict, on_delete=models.CASCADE, related_name='villages')
    gram_panchayat = models.ForeignKey(
        GramPanchayat,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='villages',
    )
    name = models.CharField(max_length=128, db_index=True, help_text=_('Village Name'))
    census_2011_code = models.CharField(max_length=16, blank=True, default='')
    pincode = models.CharField(max_length=10, blank=True, default='', db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = _('Village')
        verbose_name_plural = _('Villages')
        indexes = [
            models.Index(fields=['subdistrict', 'name']),
            models.Index(fields=['gram_panchayat', 'name']),
            models.Index(fields=['district', 'name']),
            models.Index(fields=['pincode']),
        ]

    def __str__(self):
        return f"{self.name} (Village), {self.subdistrict.name}"


class UrbanLocalBodyType(models.TextChoices):
    MUNICIPAL_CORPORATION = 'MUNICIPAL_CORPORATION', _('Municipal Corporation (Nagar Nigam)')
    MUNICIPALITY = 'MUNICIPALITY', _('Municipality / Municipal Council (Nagar Palika)')
    TOWN_PANCHAYAT = 'TOWN_PANCHAYAT', _('Town Panchayat / Notified Area Council (Nagar Panchayat)')
    CANTONMENT_BOARD = 'CANTONMENT_BOARD', _('Cantonment Board')
    OTHER = 'OTHER', _('Other Urban Authority')


class UrbanLocalBody(models.Model):
    """
    Urban Local Body (City, Town, Municipal Corporation) per Government of India LGD.
    """
    lgd_code = models.PositiveIntegerField(unique=True, db_index=True, help_text=_('Official LGD ULB Code'))
    district = models.ForeignKey(District, on_delete=models.CASCADE, related_name='urban_local_bodies')
    name = models.CharField(max_length=128, db_index=True, help_text=_('City / Town / ULB Name'))
    ulb_type = models.CharField(
        max_length=64,
        choices=UrbanLocalBodyType.choices,
        default=UrbanLocalBodyType.MUNICIPALITY,
        db_index=True,
    )
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = _('Urban Local Body / City / Town')
        verbose_name_plural = _('Urban Local Bodies / Cities / Towns')
        unique_together = [['district', 'name']]
        indexes = [
            models.Index(fields=['district', 'name']),
            models.Index(fields=['ulb_type', 'name']),
        ]

    def __str__(self):
        return f"{self.name} ({self.get_ulb_type_display()}), {self.district.name}"


class Ward(models.Model):
    """
    Electoral / Administrative Ward or Zone within an Urban Local Body.
    """
    lgd_code = models.PositiveIntegerField(unique=True, db_index=True, help_text=_('Official LGD Ward Code'))
    urban_local_body = models.ForeignKey(UrbanLocalBody, on_delete=models.CASCADE, related_name='wards')
    name = models.CharField(max_length=128, db_index=True, help_text=_('Ward Name / Description'))
    ward_number = models.CharField(max_length=32, blank=True, default='', db_index=True)
    pincode = models.CharField(max_length=10, blank=True, default='', db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['ward_number', 'name']
        verbose_name = _('Ward / Zone')
        verbose_name_plural = _('Wards / Zones')
        unique_together = [['urban_local_body', 'ward_number', 'name']]
        indexes = [
            models.Index(fields=['urban_local_body', 'ward_number']),
            models.Index(fields=['urban_local_body', 'name']),
            models.Index(fields=['pincode']),
        ]

    def __str__(self):
        return f"Ward {self.ward_number}: {self.name} ({self.urban_local_body.name})"


class PincodeMapping(models.Model):
    """
    Postal PIN Code mapping to District and State per Department of Posts.
    """
    pincode = models.CharField(max_length=6, db_index=True)
    state = models.ForeignKey(State, on_delete=models.CASCADE, related_name='pincodes')
    district = models.ForeignKey(District, on_delete=models.CASCADE, related_name='pincodes')
    office_name = models.CharField(max_length=128, blank=True, default='')
    taluka = models.CharField(max_length=128, blank=True, default='')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('PIN Code Mapping')
        verbose_name_plural = _('PIN Code Mappings')
        indexes = [
            models.Index(fields=['pincode', 'district']),
        ]

    def __str__(self):
        return f"{self.pincode} - {self.office_name} ({self.district.name})"


class CustomLocationStatus(models.TextChoices):
    PENDING = 'PENDING', _('Pending Review')
    APPROVED = 'APPROVED', _('Approved & Added to Directory')
    REJECTED = 'REJECTED', _('Rejected')


class CustomLocationRequest(models.Model):
    """
    Controlled 'Location Not Listed' request mechanism for newly formed localities.
    Enables user input without polluting official LGD tables with fake or unverified data.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='custom_location_requests',
    )
    location_type = models.CharField(
        max_length=32,
        choices=[
            ('VILLAGE', _('Village')),
            ('WARD', _('Ward / Zone')),
            ('GRAM_PANCHAYAT', _('Gram Panchayat')),
            ('TALUKA', _('Taluka / Tehsil')),
            ('ULB', _('Urban Local Body / Town')),
        ],
        db_index=True,
    )
    state = models.ForeignKey(State, on_delete=models.CASCADE)
    district = models.ForeignKey(District, on_delete=models.CASCADE)
    subdistrict_name = models.CharField(max_length=128, blank=True, default='')
    block_name = models.CharField(max_length=128, blank=True, default='')
    gram_panchayat_name = models.CharField(max_length=128, blank=True, default='')
    proposed_name = models.CharField(max_length=128, help_text=_('Proposed name of the village/ward'))
    pincode = models.CharField(max_length=10, blank=True, default='')
    status = models.CharField(
        max_length=16,
        choices=CustomLocationStatus.choices,
        default=CustomLocationStatus.PENDING,
        db_index=True,
    )
    admin_notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Custom Location Request')
        verbose_name_plural = _('Custom Location Requests')

    def __str__(self):
        return f"[{self.status}] {self.location_type} '{self.proposed_name}' in {self.district.name}"


class LGDImportLog(models.Model):
    """
    Audit log tracking LGD dataset synchronization and import statistics.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source_name = models.CharField(max_length=256, default='Government of India LGD (Ministry of Panchayati Raj)')
    dataset_version = models.CharField(max_length=64, blank=True, default='')
    import_started_at = models.DateTimeField(auto_now_add=True)
    import_completed_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=32, default='IN_PROGRESS') # SUCCESS, PARTIAL, FAILED

    states_count = models.PositiveIntegerField(default=0)
    districts_count = models.PositiveIntegerField(default=0)
    subdistricts_count = models.PositiveIntegerField(default=0)
    blocks_count = models.PositiveIntegerField(default=0)
    gram_panchayats_count = models.PositiveIntegerField(default=0)
    villages_count = models.PositiveIntegerField(default=0)
    ulbs_count = models.PositiveIntegerField(default=0)
    wards_count = models.PositiveIntegerField(default=0)
    pincodes_count = models.PositiveIntegerField(default=0)

    skipped_count = models.PositiveIntegerField(default=0)
    errors_count = models.PositiveIntegerField(default=0)
    details = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-import_started_at']
        verbose_name = _('LGD Import Log')
        verbose_name_plural = _('LGD Import Logs')

    def __str__(self):
        return f"LGD Import {self.import_started_at.strftime('%Y-%m-%d %H:%M')} — {self.status}"
