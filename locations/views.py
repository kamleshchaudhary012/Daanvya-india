import re
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.db.models import Q
from django.shortcuts import get_object_or_404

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
from .serializers import (
    StateSerializer,
    DistrictSerializer,
    SubDistrictSerializer,
    BlockSerializer,
    GramPanchayatSerializer,
    VillageSerializer,
    UrbanLocalBodySerializer,
    WardSerializer,
    PincodeMappingSerializer,
    CustomLocationRequestSerializer,
    LGDImportLogSerializer,
)


class StateListView(APIView):
    """
    GET /api/v1/locations/states/
    Lists all official States & Union Territories per Government of India LGD.
    Query params:
        - state_type: STATE or UT
        - q: search keyword
        - all: if 'true', include inactive states
    """
    permission_classes = [AllowAny]

    def get(self, request):
        queryset = State.objects.all()
        if request.query_params.get('all', '').lower() != 'true':
            queryset = queryset.filter(is_active=True)

        state_type = request.query_params.get('state_type')
        if state_type:
            queryset = queryset.filter(state_type=state_type.upper())

        q = request.query_params.get('q', '').strip()
        if q:
            filter_q = Q(name__icontains=q) | Q(state_code_short__iexact=q)
            if q.isdigit():
                filter_q |= Q(lgd_code=int(q))
            queryset = queryset.filter(filter_q)

        serializer = StateSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class DistrictListView(APIView):
    """
    GET /api/v1/locations/districts/
    Lists official Districts, optionally filtered by State.
    Query params:
        - state_id: State primary key ID
        - state_code / state_lgd_code: State official LGD code
        - state_name: State name (case-insensitive)
        - q: search keyword
    """
    permission_classes = [AllowAny]

    def get(self, request):
        queryset = District.objects.filter(is_active=True).select_related('state')

        state_id = request.query_params.get('state_id')
        state_code = request.query_params.get('state_code') or request.query_params.get('state_lgd_code')
        state_name = request.query_params.get('state_name')

        if state_id:
            queryset = queryset.filter(state_id=state_id)
        elif state_code:
            queryset = queryset.filter(state__lgd_code=state_code)
        elif state_name:
            queryset = queryset.filter(state__name__iexact=state_name.strip())

        q = request.query_params.get('q', '').strip()
        if q:
            filter_q = Q(name__icontains=q) | Q(headquarters__icontains=q)
            if q.isdigit():
                filter_q |= Q(lgd_code=int(q))
            queryset = queryset.filter(filter_q)

        serializer = DistrictSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class SubDistrictListView(APIView):
    """
    GET /api/v1/locations/subdistricts/
    Lists official Sub-Districts / Talukas / Tehsils, filtered by District.
    Query params:
        - district_id: District primary key ID
        - district_code / district_lgd_code: District official LGD code
        - district_name: District name (case-insensitive)
        - state_id / state_name: State filter
        - q: search keyword
    """
    permission_classes = [AllowAny]

    def get(self, request):
        queryset = SubDistrict.objects.filter(is_active=True).select_related('district', 'district__state')

        district_id = request.query_params.get('district_id')
        district_code = request.query_params.get('district_code') or request.query_params.get('district_lgd_code')
        district_name = request.query_params.get('district_name')

        if district_id:
            queryset = queryset.filter(district_id=district_id)
        elif district_code:
            queryset = queryset.filter(district__lgd_code=district_code)
        elif district_name:
            queryset = queryset.filter(district__name__iexact=district_name.strip())

        state_id = request.query_params.get('state_id')
        state_name = request.query_params.get('state_name')
        if state_id:
            queryset = queryset.filter(district__state_id=state_id)
        elif state_name:
            queryset = queryset.filter(district__state__name__iexact=state_name.strip())

        q = request.query_params.get('q', '').strip()
        if q:
            filter_q = Q(name__icontains=q)
            if q.isdigit():
                filter_q |= Q(lgd_code=int(q))
            queryset = queryset.filter(filter_q)

        serializer = SubDistrictSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class BlockListView(APIView):
    """
    GET /api/v1/locations/blocks/
    Lists Development Blocks, filtered by District.
    Query params:
        - district_id: District primary key ID
        - district_code: District LGD code
        - district_name: District name
        - q: search keyword
    """
    permission_classes = [AllowAny]

    def get(self, request):
        queryset = Block.objects.filter(is_active=True).select_related('district')

        district_id = request.query_params.get('district_id')
        district_code = request.query_params.get('district_code')
        district_name = request.query_params.get('district_name')

        if district_id:
            queryset = queryset.filter(district_id=district_id)
        elif district_code:
            queryset = queryset.filter(district__lgd_code=district_code)
        elif district_name:
            queryset = queryset.filter(district__name__iexact=district_name.strip())

        q = request.query_params.get('q', '').strip()
        if q:
            queryset = queryset.filter(name__icontains=q)

        serializer = BlockSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class GramPanchayatListView(APIView):
    """
    GET /api/v1/locations/gram-panchayats/
    Lists Gram Panchayats, filtered by Block or SubDistrict or District.
    Query params:
        - block_id: Block primary key ID
        - subdistrict_id: SubDistrict primary key ID
        - district_id: District primary key ID
        - district_name: District name
        - q: search keyword
    """
    permission_classes = [AllowAny]

    def get(self, request):
        queryset = GramPanchayat.objects.filter(is_active=True).select_related('district', 'block', 'subdistrict')

        block_id = request.query_params.get('block_id')
        subdistrict_id = request.query_params.get('subdistrict_id')
        district_id = request.query_params.get('district_id')
        district_name = request.query_params.get('district_name')

        if block_id:
            queryset = queryset.filter(block_id=block_id)
        elif subdistrict_id:
            queryset = queryset.filter(subdistrict_id=subdistrict_id)
        elif district_id:
            queryset = queryset.filter(district_id=district_id)
        elif district_name:
            queryset = queryset.filter(district__name__iexact=district_name.strip())

        q = request.query_params.get('q', '').strip()
        if q:
            queryset = queryset.filter(name__icontains=q)

        serializer = GramPanchayatSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class VillageListView(APIView):
    """
    GET /api/v1/locations/villages/
    Lists official Revenue Villages, filtered by GP, SubDistrict or District.
    Query params:
        - gram_panchayat_id: Gram Panchayat primary key ID
        - subdistrict_id: SubDistrict (Taluka) primary key ID
        - subdistrict_name: Taluka name
        - district_id: District primary key ID
        - district_name: District name
        - pincode: 6-digit postal pincode
        - q: search keyword
        - limit: max records (default: unlimited when scoped to a taluka/GP, else 100;
                 0 or 'all' disables the cap)
    """
    permission_classes = [AllowAny]

    def get(self, request):
        queryset = Village.objects.filter(is_active=True).select_related('district', 'subdistrict', 'gram_panchayat')

        gram_panchayat_id = request.query_params.get('gram_panchayat_id')
        subdistrict_id = request.query_params.get('subdistrict_id')
        subdistrict_name = request.query_params.get('subdistrict_name')
        district_id = request.query_params.get('district_id')
        district_name = request.query_params.get('district_name')
        pincode = request.query_params.get('pincode')

        if gram_panchayat_id:
            queryset = queryset.filter(gram_panchayat_id=gram_panchayat_id)
        if subdistrict_id:
            queryset = queryset.filter(subdistrict_id=subdistrict_id)
        elif subdistrict_name:
            queryset = queryset.filter(subdistrict__name__iexact=subdistrict_name.strip())

        if district_id:
            queryset = queryset.filter(district_id=district_id)
        elif district_name:
            queryset = queryset.filter(district__name__iexact=district_name.strip())

        if pincode:
            queryset = queryset.filter(pincode=pincode.strip())

        q = request.query_params.get('q', '').strip()
        if q:
            filter_q = Q(name__icontains=q) | Q(pincode__icontains=q)
            if q.isdigit():
                filter_q |= Q(lgd_code=int(q))
            queryset = queryset.filter(filter_q)

        # When scoped to a single Taluka / Gram Panchayat, return the complete list
        # (a single sub-district can contain well over 100 villages). An unscoped
        # query keeps a safety cap. `limit=0` / `limit=all` always disables the cap.
        scoped = bool(gram_panchayat_id or subdistrict_id or subdistrict_name)
        raw_limit = str(request.query_params.get('limit', '')).strip().lower()
        if raw_limit in ('0', 'all', 'none'):
            limit = None
        elif raw_limit:
            try:
                limit = max(int(raw_limit), 1)
            except (ValueError, TypeError):
                limit = None if scoped else 100
        else:
            limit = None if scoped else 100

        if limit is not None:
            queryset = queryset[:limit]
        serializer = VillageSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class UrbanLocalBodyListView(APIView):
    """
    GET /api/v1/locations/urban-local-bodies/
    Lists Urban Local Bodies (Cities, Towns, Municipal Corporations) by District.
    Query params:
        - district_id: District primary key ID
        - district_code: District LGD code
        - district_name: District name
        - state_id / state_code / state_name: State filter
        - ulb_type: MUNICIPAL_CORPORATION, MUNICIPALITY, etc.
        - q: search keyword
    """
    permission_classes = [AllowAny]

    def get(self, request):
        queryset = UrbanLocalBody.objects.filter(is_active=True).select_related('district')

        district_id = request.query_params.get('district_id')
        district_code = request.query_params.get('district_code') or request.query_params.get('district_lgd_code')
        district_name = request.query_params.get('district_name')

        if district_id:
            queryset = queryset.filter(district_id=district_id)
        elif district_code:
            queryset = queryset.filter(district__lgd_code=district_code)
        elif district_name:
            queryset = queryset.filter(district__name__iexact=district_name.strip())

        state_id = request.query_params.get('state_id')
        state_code = request.query_params.get('state_code') or request.query_params.get('state_lgd_code')
        state_name = request.query_params.get('state_name')
        if state_id:
            queryset = queryset.filter(district__state_id=state_id)
        elif state_code:
            queryset = queryset.filter(district__state__lgd_code=state_code)
        elif state_name:
            queryset = queryset.filter(district__state__name__iexact=state_name.strip())

        ulb_type = request.query_params.get('ulb_type')
        if ulb_type:
            queryset = queryset.filter(ulb_type=ulb_type.upper())

        q = request.query_params.get('q', '').strip()
        if q:
            queryset = queryset.filter(name__icontains=q)

        serializer = UrbanLocalBodySerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class WardListView(APIView):
    """
    GET /api/v1/locations/wards/
    Lists Wards / Zones within an Urban Local Body (City/Town).
    Query params:
        - urban_local_body_id / ulb_id: UrbanLocalBody primary key ID
        - ulb_code: ULB LGD code
        - q: search keyword
    """
    permission_classes = [AllowAny]

    def get(self, request):
        queryset = Ward.objects.filter(is_active=True).select_related('urban_local_body')

        ulb_id = request.query_params.get('urban_local_body_id') or request.query_params.get('ulb_id')
        ulb_code = request.query_params.get('ulb_code')

        if ulb_id:
            queryset = queryset.filter(urban_local_body_id=ulb_id)
        elif ulb_code:
            queryset = queryset.filter(urban_local_body__lgd_code=ulb_code)

        q = request.query_params.get('q', '').strip()
        if q:
            queryset = queryset.filter(
                Q(name__icontains=q) |
                Q(ward_number__icontains=q) |
                Q(pincode__icontains=q)
            )

        serializer = WardSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class PincodeLookupView(APIView):
    """
    GET /api/v1/locations/pincode/
    Look up geographical administrative details for a 6-digit Indian PIN code.
    Query params:
        - pincode / code: 6-digit postal PIN code
    """
    permission_classes = [AllowAny]

    def get(self, request):
        pincode = (request.query_params.get('pincode') or request.query_params.get('code') or '').strip()
        if not pincode:
            return Response(
                {"detail": "pincode query parameter is required (e.g. ?pincode=382715)"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not re.match(r'^[1-9][0-9]{5}$', pincode):
            return Response(
                {"detail": "Invalid PIN code format. Must be a 6-digit Indian postal code."},
                status=status.HTTP_400_BAD_REQUEST
            )

        mapping = PincodeMapping.objects.filter(pincode=pincode, is_active=True).select_related('state', 'district').first()
        if mapping:
            return Response({
                "found": True,
                "pincode": mapping.pincode,
                "state_id": mapping.state.id,
                "state_name": mapping.state.name,
                "district_id": mapping.district.id,
                "district_name": mapping.district.name,
                "taluka": mapping.taluka,
                "office_name": mapping.office_name,
            }, status=status.HTTP_200_OK)

        # Fallback to village or ward pincode
        village = Village.objects.filter(pincode=pincode, is_active=True).select_related('district', 'subdistrict', 'district__state').first()
        if village:
            return Response({
                "found": True,
                "pincode": village.pincode,
                "state_id": village.district.state.id,
                "state_name": village.district.state.name,
                "district_id": village.district.id,
                "district_name": village.district.name,
                "taluka": village.subdistrict.name,
                "office_name": village.name,
            }, status=status.HTTP_200_OK)

        ward = Ward.objects.filter(pincode=pincode, is_active=True).select_related('urban_local_body', 'urban_local_body__district', 'urban_local_body__district__state').first()
        if ward:
            return Response({
                "found": True,
                "pincode": ward.pincode,
                "state_id": ward.urban_local_body.district.state.id,
                "state_name": ward.urban_local_body.district.state.name,
                "district_id": ward.urban_local_body.district.id,
                "district_name": ward.urban_local_body.district.name,
                "taluka": "",
                "office_name": ward.urban_local_body.name,
            }, status=status.HTTP_200_OK)

        return Response({
            "found": False,
            "pincode": pincode,
            "detail": "PIN code not mapped in local directory. You may select state and district manually."
        }, status=status.HTTP_200_OK)


class CustomLocationRequestView(APIView):
    """
    POST /api/v1/locations/custom-request/
    Submits a 'Location Not Listed' request for administrative review.
    GET /api/v1/locations/custom-request/
    Lists custom location requests made by the current authenticated user.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        requests_qs = CustomLocationRequest.objects.filter(requested_by=request.user).select_related('state', 'district')
        serializer = CustomLocationRequestSerializer(requests_qs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = CustomLocationRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"detail": "Validation error", "errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        custom_req = serializer.save(requested_by=request.user)
        return Response(
            {
                "detail": "Location request submitted successfully for administrative review.",
                "data": CustomLocationRequestSerializer(custom_req).data,
            },
            status=status.HTTP_201_CREATED
        )


class LocationStatsView(APIView):
    """
    GET /api/v1/locations/stats/
    Returns directory counts and latest LGD import audit metadata.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        last_log = LGDImportLog.objects.order_by('-import_started_at').first()
        return Response({
            "counts": {
                "states": State.objects.filter(is_active=True).count(),
                "districts": District.objects.filter(is_active=True).count(),
                "subdistricts": SubDistrict.objects.filter(is_active=True).count(),
                "blocks": Block.objects.filter(is_active=True).count(),
                "gram_panchayats": GramPanchayat.objects.filter(is_active=True).count(),
                "villages": Village.objects.filter(is_active=True).count(),
                "urban_local_bodies": UrbanLocalBody.objects.filter(is_active=True).count(),
                "wards": Ward.objects.filter(is_active=True).count(),
                "pincodes": PincodeMapping.objects.filter(is_active=True).count(),
            },
            "last_sync": LGDImportLogSerializer(last_log).data if last_log else None,
        }, status=status.HTTP_200_OK)
