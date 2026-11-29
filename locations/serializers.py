from rest_framework import serializers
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


class StateSerializer(serializers.ModelSerializer):
    class Meta:
        model = State
        fields = [
            'id',
            'lgd_code',
            'name',
            'state_type',
            'state_code_short',
            'census_2011_code',
        ]


class DistrictSerializer(serializers.ModelSerializer):
    state_name = serializers.ReadOnlyField(source='state.name')
    state_lgd_code = serializers.ReadOnlyField(source='state.lgd_code')

    class Meta:
        model = District
        fields = [
            'id',
            'lgd_code',
            'state',
            'state_name',
            'state_lgd_code',
            'name',
            'headquarters',
            'census_2011_code',
        ]


class SubDistrictSerializer(serializers.ModelSerializer):
    district_name = serializers.ReadOnlyField(source='district.name')

    class Meta:
        model = SubDistrict
        fields = [
            'id',
            'lgd_code',
            'district',
            'district_name',
            'name',
            'census_2011_code',
        ]


class BlockSerializer(serializers.ModelSerializer):
    district_name = serializers.ReadOnlyField(source='district.name')

    class Meta:
        model = Block
        fields = [
            'id',
            'lgd_code',
            'district',
            'district_name',
            'name',
        ]


class GramPanchayatSerializer(serializers.ModelSerializer):
    district_name = serializers.ReadOnlyField(source='district.name')
    block_name = serializers.ReadOnlyField(source='block.name')

    class Meta:
        model = GramPanchayat
        fields = [
            'id',
            'lgd_code',
            'district',
            'district_name',
            'block',
            'block_name',
            'subdistrict',
            'name',
        ]


class VillageSerializer(serializers.ModelSerializer):
    district_name = serializers.ReadOnlyField(source='district.name')
    subdistrict_name = serializers.ReadOnlyField(source='subdistrict.name')
    gram_panchayat_name = serializers.ReadOnlyField(source='gram_panchayat.name')

    class Meta:
        model = Village
        fields = [
            'id',
            'lgd_code',
            'district',
            'district_name',
            'subdistrict',
            'subdistrict_name',
            'gram_panchayat',
            'gram_panchayat_name',
            'name',
            'pincode',
            'census_2011_code',
        ]


class UrbanLocalBodySerializer(serializers.ModelSerializer):
    district_name = serializers.ReadOnlyField(source='district.name')
    ulb_type_display = serializers.CharField(source='get_ulb_type_display', read_only=True)

    class Meta:
        model = UrbanLocalBody
        fields = [
            'id',
            'lgd_code',
            'district',
            'district_name',
            'name',
            'ulb_type',
            'ulb_type_display',
        ]


class WardSerializer(serializers.ModelSerializer):
    urban_local_body_name = serializers.ReadOnlyField(source='urban_local_body.name')

    class Meta:
        model = Ward
        fields = [
            'id',
            'lgd_code',
            'urban_local_body',
            'urban_local_body_name',
            'name',
            'ward_number',
            'pincode',
        ]


class PincodeMappingSerializer(serializers.ModelSerializer):
    state_name = serializers.ReadOnlyField(source='state.name')
    district_name = serializers.ReadOnlyField(source='district.name')

    class Meta:
        model = PincodeMapping
        fields = [
            'pincode',
            'state',
            'state_name',
            'district',
            'district_name',
            'taluka',
            'office_name',
        ]


class CustomLocationRequestSerializer(serializers.ModelSerializer):
    requested_by_email = serializers.ReadOnlyField(source='requested_by.email')
    state_name = serializers.ReadOnlyField(source='state.name')
    district_name = serializers.ReadOnlyField(source='district.name')

    class Meta:
        model = CustomLocationRequest
        fields = [
            'id',
            'location_type',
            'state',
            'state_name',
            'district',
            'district_name',
            'subdistrict_name',
            'block_name',
            'gram_panchayat_name',
            'proposed_name',
            'pincode',
            'status',
            'admin_notes',
            'requested_by_email',
            'created_at',
        ]
        read_only_fields = ['id', 'status', 'admin_notes', 'created_at']


class LGDImportLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = LGDImportLog
        fields = '__all__'
