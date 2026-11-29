from django.urls import path
from .views import (
    StateListView,
    DistrictListView,
    SubDistrictListView,
    BlockListView,
    GramPanchayatListView,
    VillageListView,
    UrbanLocalBodyListView,
    WardListView,
    PincodeLookupView,
    CustomLocationRequestView,
    LocationStatsView,
)

app_name = 'locations'

urlpatterns = [
    path('states/', StateListView.as_view(), name='states_list'),
    path('districts/', DistrictListView.as_view(), name='districts_list'),
    path('subdistricts/', SubDistrictListView.as_view(), name='subdistricts_list'),
    path('talukas/', SubDistrictListView.as_view(), name='talukas_list'),  # Alias for subdistricts
    path('blocks/', BlockListView.as_view(), name='blocks_list'),
    path('gram-panchayats/', GramPanchayatListView.as_view(), name='gram_panchayats_list'),
    path('villages/', VillageListView.as_view(), name='villages_list'),
    path('urban-local-bodies/', UrbanLocalBodyListView.as_view(), name='urban_local_bodies_list'),
    path('cities/', UrbanLocalBodyListView.as_view(), name='cities_list'),  # Alias for ULBs
    path('wards/', WardListView.as_view(), name='wards_list'),
    path('pincode/', PincodeLookupView.as_view(), name='pincode_lookup'),
    path('custom-request/', CustomLocationRequestView.as_view(), name='custom_location_request'),
    path('stats/', LocationStatsView.as_view(), name='location_stats'),
]
