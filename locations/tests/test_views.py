from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

from locations.models import (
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
)

User = get_user_model()


class LocationAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='ngo_user@example.com',
            password='testpassword123',
            role='VILLAGE',
            full_name='Test NGO Representative'
        )

        # Create master location hierarchy
        self.state_gj = State.objects.create(
            lgd_code=24,
            name='Gujarat',
            state_type='STATE',
            state_code_short='GJ',
        )
        self.state_rj = State.objects.create(
            lgd_code=8,
            name='Rajasthan',
            state_type='STATE',
            state_code_short='RJ',
        )

        self.district_mehsana = District.objects.create(
            lgd_code=449,
            state=self.state_gj,
            name='Mehsana',
            headquarters='Mehsana',
        )
        self.district_jaipur = District.objects.create(
            lgd_code=105,
            state=self.state_rj,
            name='Jaipur',
            headquarters='Jaipur',
        )

        self.taluka_kadi = SubDistrict.objects.create(
            lgd_code=3770,
            district=self.district_mehsana,
            name='Kadi',
        )

        self.block_kadi = Block.objects.create(
            lgd_code=2001,
            district=self.district_mehsana,
            name='Kadi Block',
        )

        self.gp_nandasan = GramPanchayat.objects.create(
            lgd_code=1001,
            district=self.district_mehsana,
            subdistrict=self.taluka_kadi,
            block=self.block_kadi,
            name='Nandasan',
        )

        self.village_nandasan = Village.objects.create(
            lgd_code=509201,
            district=self.district_mehsana,
            subdistrict=self.taluka_kadi,
            gram_panchayat=self.gp_nandasan,
            name='Nandasan',
            pincode='382705',
        )

        self.ulb_kadi = UrbanLocalBody.objects.create(
            lgd_code=250001,
            district=self.district_mehsana,
            name='Kadi Municipality',
            ulb_type='MUNICIPALITY',
        )

        self.ward_one = Ward.objects.create(
            lgd_code=90001,
            urban_local_body=self.ulb_kadi,
            name='Station Road',
            ward_number='1',
            pincode='382715',
        )

        self.pincode_map = PincodeMapping.objects.create(
            pincode='382715',
            state=self.state_gj,
            district=self.district_mehsana,
            taluka='Kadi',
            office_name='Kadi SO',
        )

    def test_state_list(self):
        res = self.client.get('/api/v1/locations/states/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.json()), 2)

        # Filter by search q
        res_search = self.client.get('/api/v1/locations/states/?q=Guj')
        self.assertEqual(res_search.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_search.json()), 1)
        self.assertEqual(res_search.json()[0]['name'], 'Gujarat')

    def test_district_list_filtered(self):
        # Filter by state name
        res = self.client.get('/api/v1/locations/districts/?state_name=Gujarat')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.json()), 1)
        self.assertEqual(res.json()[0]['name'], 'Mehsana')

        # Filter by state_id
        res_id = self.client.get(f'/api/v1/locations/districts/?state_id={self.state_rj.id}')
        self.assertEqual(res_id.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_id.json()), 1)
        self.assertEqual(res_id.json()[0]['name'], 'Jaipur')

    def test_subdistrict_list(self):
        res = self.client.get(f'/api/v1/locations/subdistricts/?district_id={self.district_mehsana.id}')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.json()), 1)
        self.assertEqual(res.json()[0]['name'], 'Kadi')

        # Test alias /talukas/
        res_alias = self.client.get(f'/api/v1/locations/talukas/?district_id={self.district_mehsana.id}')
        self.assertEqual(res_alias.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_alias.json()), 1)

    def test_block_list(self):
        res = self.client.get(f'/api/v1/locations/blocks/?district_id={self.district_mehsana.id}')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.json()), 1)
        self.assertEqual(res.json()[0]['name'], 'Kadi Block')

    def test_gram_panchayat_list(self):
        res = self.client.get(f'/api/v1/locations/gram-panchayats/?subdistrict_id={self.taluka_kadi.id}')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.json()), 1)
        self.assertEqual(res.json()[0]['name'], 'Nandasan')

    def test_village_list(self):
        res = self.client.get(f'/api/v1/locations/villages/?subdistrict_id={self.taluka_kadi.id}')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.json()), 1)
        self.assertEqual(res.json()[0]['name'], 'Nandasan')
        self.assertEqual(res.json()[0]['pincode'], '382705')

    def test_urban_local_body_list(self):
        res = self.client.get(f'/api/v1/locations/urban-local-bodies/?district_id={self.district_mehsana.id}')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.json()), 1)
        self.assertEqual(res.json()[0]['name'], 'Kadi Municipality')

        # Test alias /cities/
        res_cities = self.client.get(f'/api/v1/locations/cities/?district_id={self.district_mehsana.id}')
        self.assertEqual(res_cities.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_cities.json()), 1)

    def test_ward_list(self):
        res = self.client.get(f'/api/v1/locations/wards/?ulb_id={self.ulb_kadi.id}')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.json()), 1)
        self.assertEqual(res.json()[0]['name'], 'Station Road')
        self.assertEqual(res.json()[0]['ward_number'], '1')

    def test_pincode_lookup_success(self):
        res = self.client.get('/api/v1/locations/pincode/?pincode=382715')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()
        self.assertTrue(data['found'])
        self.assertEqual(data['pincode'], '382715')
        self.assertEqual(data['state_name'], 'Gujarat')
        self.assertEqual(data['district_name'], 'Mehsana')
        self.assertEqual(data['taluka'], 'Kadi')

    def test_pincode_lookup_invalid_format(self):
        res = self.client.get('/api/v1/locations/pincode/?pincode=ABC123')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_pincode_lookup_missing_param(self):
        res = self.client.get('/api/v1/locations/pincode/')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_custom_location_request_authenticated(self):
        self.client.force_authenticate(user=self.user)
        payload = {
            'location_type': 'VILLAGE',
            'state': self.state_gj.id,
            'district': self.district_mehsana.id,
            'subdistrict_name': 'Kadi',
            'proposed_name': 'New Adraj Hamlet',
            'pincode': '382715',
        }
        res = self.client.post('/api/v1/locations/custom-request/', payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(CustomLocationRequest.objects.filter(proposed_name='New Adraj Hamlet').exists())

    def test_custom_location_request_unauthenticated(self):
        payload = {
            'location_type': 'VILLAGE',
            'state': self.state_gj.id,
            'district': self.district_mehsana.id,
            'proposed_name': 'Unauthorized Village',
        }
        res = self.client.post('/api/v1/locations/custom-request/', payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_location_stats(self):
        res = self.client.get('/api/v1/locations/stats/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()
        self.assertIn('counts', data)
        self.assertEqual(data['counts']['states'], 2)
        self.assertEqual(data['counts']['districts'], 2)
        self.assertEqual(data['counts']['subdistricts'], 1)


class LocationCompletenessAPITests(TestCase):
    """Regression tests for the LGD completeness fixes (village cap, ULB state filters)."""

    def setUp(self):
        self.client = APIClient()
        self.state = State.objects.create(lgd_code=24, name='Gujarat')
        self.other_state = State.objects.create(lgd_code=10, name='Bihar')
        self.district = District.objects.create(lgd_code=451, state=self.state, name='Mehsana')
        self.other_district = District.objects.create(lgd_code=235, state=self.other_state, name='Aurangabad')
        self.taluka = SubDistrict.objects.create(lgd_code=3759, district=self.district, name='Kadi')
        Village.objects.bulk_create([
            Village(lgd_code=600000 + i, district=self.district, subdistrict=self.taluka, name=f'Village {i:03d}')
            for i in range(150)
        ])
        UrbanLocalBody.objects.create(lgd_code=251001, district=self.district, name='Kadi')
        UrbanLocalBody.objects.create(lgd_code=251002, district=self.other_district, name='Aurangabad')

    def test_village_list_returns_all_villages_for_taluka(self):
        res = self.client.get(f'/api/v1/locations/villages/?subdistrict_id={self.taluka.id}')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.json()), 150)

    def test_village_list_respects_explicit_limit_and_all(self):
        res = self.client.get(f'/api/v1/locations/villages/?subdistrict_id={self.taluka.id}&limit=20')
        self.assertEqual(len(res.json()), 20)
        res_all = self.client.get(f'/api/v1/locations/villages/?district_id={self.district.id}&limit=all')
        self.assertEqual(len(res_all.json()), 150)

    def test_unscoped_village_list_keeps_safety_cap(self):
        res = self.client.get('/api/v1/locations/villages/')
        self.assertEqual(len(res.json()), 100)

    def test_ulb_filter_by_state(self):
        res = self.client.get(f'/api/v1/locations/urban-local-bodies/?state_id={self.state.id}')
        self.assertEqual([u['name'] for u in res.json()], ['Kadi'])
        res_name = self.client.get('/api/v1/locations/urban-local-bodies/?state_name=bihar')
        self.assertEqual([u['name'] for u in res_name.json()], ['Aurangabad'])

    def test_inactive_legacy_records_hidden(self):
        District.objects.create(lgd_code=2000000001, state=self.state, name='Legacy Sample', is_active=False)
        res = self.client.get(f'/api/v1/locations/districts/?state_id={self.state.id}')
        self.assertEqual([d['name'] for d in res.json()], ['Mehsana'])
