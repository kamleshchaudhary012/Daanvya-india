from django.contrib import admin
from .models import (
    State,
    District,
    SubDistrict,
    Block,
    GramPanchayat,
    Village,
    UrbanLocalBody,
    Ward,
    PincodeMapping,
    CustomLocationRequest,
    LGDImportLog,
)


@admin.register(State)
class StateAdmin(admin.ModelAdmin):
    list_display = ('lgd_code', 'name', 'state_type', 'state_code_short', 'is_active')
    search_fields = ('name', 'lgd_code', 'state_code_short')
    list_filter = ('state_type', 'is_active')


@admin.register(District)
class DistrictAdmin(admin.ModelAdmin):
    list_display = ('lgd_code', 'name', 'state', 'headquarters', 'is_active')
    search_fields = ('name', 'lgd_code', 'state__name')
    list_filter = ('state', 'is_active')


@admin.register(SubDistrict)
class SubDistrictAdmin(admin.ModelAdmin):
    list_display = ('lgd_code', 'name', 'district', 'is_active')
    search_fields = ('name', 'lgd_code', 'district__name')
    list_filter = ('district__state', 'is_active')


@admin.register(Block)
class BlockAdmin(admin.ModelAdmin):
    list_display = ('lgd_code', 'name', 'district', 'is_active')
    search_fields = ('name', 'lgd_code', 'district__name')
    list_filter = ('district__state', 'is_active')


@admin.register(GramPanchayat)
class GramPanchayatAdmin(admin.ModelAdmin):
    list_display = ('lgd_code', 'name', 'district', 'block', 'subdistrict', 'is_active')
    search_fields = ('name', 'lgd_code', 'district__name')
    list_filter = ('district__state', 'is_active')


@admin.register(Village)
class VillageAdmin(admin.ModelAdmin):
    list_display = ('lgd_code', 'name', 'subdistrict', 'district', 'pincode', 'is_active')
    search_fields = ('name', 'lgd_code', 'pincode', 'subdistrict__name', 'district__name')
    list_filter = ('district__state', 'is_active')


@admin.register(UrbanLocalBody)
class UrbanLocalBodyAdmin(admin.ModelAdmin):
    list_display = ('lgd_code', 'name', 'ulb_type', 'district', 'is_active')
    search_fields = ('name', 'lgd_code', 'district__name')
    list_filter = ('ulb_type', 'district__state', 'is_active')


@admin.register(Ward)
class WardAdmin(admin.ModelAdmin):
    list_display = ('lgd_code', 'ward_number', 'name', 'urban_local_body', 'pincode', 'is_active')
    search_fields = ('name', 'ward_number', 'urban_local_body__name', 'pincode')
    list_filter = ('urban_local_body__district__state', 'is_active')


@admin.register(PincodeMapping)
class PincodeMappingAdmin(admin.ModelAdmin):
    list_display = ('pincode', 'office_name', 'taluka', 'district', 'state')
    search_fields = ('pincode', 'office_name', 'taluka', 'district__name')
    list_filter = ('state',)


@admin.register(CustomLocationRequest)
class CustomLocationRequestAdmin(admin.ModelAdmin):
    list_display = ('proposed_name', 'location_type', 'district', 'state', 'requested_by', 'status', 'created_at')
    search_fields = ('proposed_name', 'district__name', 'requested_by__email')
    list_filter = ('status', 'location_type', 'state')


@admin.register(LGDImportLog)
class LGDImportLogAdmin(admin.ModelAdmin):
    list_display = ('source_name', 'status', 'states_count', 'districts_count', 'villages_count', 'ulbs_count', 'import_started_at')
    list_filter = ('status',)
