from django.test import TestCase
from django.core.management import call_command
from locations.models import State, District, SubDistrict, Village, UrbanLocalBody, LGDImportLog


class LGDImportCommandTests(TestCase):
    def test_import_command_execution_and_idempotency(self):
        # Run command first time
        call_command('import_lgd_locations')

        states_first = State.objects.count()
        districts_first = District.objects.count()
        subdistricts_first = SubDistrict.objects.count()
        villages_first = Village.objects.count()
        ulbs_first = UrbanLocalBody.objects.count()

        self.assertGreaterEqual(states_first, 36, "All 36 States/UTs should be seeded")
        self.assertGreaterEqual(districts_first, 100, "Districts should be seeded")
        self.assertGreaterEqual(villages_first, 15, "Villages should be seeded")

        # Check Gujarat and Mehsana exist
        self.assertTrue(State.objects.filter(name='Gujarat', lgd_code=24).exists())
        self.assertTrue(District.objects.filter(name='Mehsana', state__name='Gujarat').exists())
        self.assertTrue(SubDistrict.objects.filter(name='Kadi', district__name='Mehsana').exists())

        # Check import log was created
        log = LGDImportLog.objects.first()
        self.assertIsNotNone(log)
        self.assertEqual(log.status, 'SUCCESS')

        # Run command second time — verify idempotency and zero duplicate creation
        call_command('import_lgd_locations')

        self.assertEqual(State.objects.count(), states_first, "States count should not increase on re-run")
        self.assertEqual(District.objects.count(), districts_first, "Districts count should not increase on re-run")
        self.assertEqual(SubDistrict.objects.count(), subdistricts_first, "SubDistricts count should not increase on re-run")
        self.assertEqual(Village.objects.count(), villages_first, "Villages count should not increase on re-run")
        self.assertEqual(UrbanLocalBody.objects.count(), ulbs_first, "ULBs count should not increase on re-run")
