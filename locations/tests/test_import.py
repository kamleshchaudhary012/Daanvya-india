import os
import shutil
import tempfile

from django.core.management import call_command
from django.test import TestCase

from locations.lgd_official import names_match, smart_title
from locations.models import (
    State, District, SubDistrict, Block, Village, UrbanLocalBody, LGDImportLog,
)


class LGDImportCommandTests(TestCase):
    """Bundled seed fallback (used when no official raw LGD files are present)."""

    def setUp(self):
        self.empty_dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.empty_dir, ignore_errors=True)

    def test_import_command_execution_and_idempotency(self):
        call_command('import_lgd_locations', '--dir', self.empty_dir, '--source', 'seed')

        states_first = State.objects.count()
        districts_first = District.objects.count()
        subdistricts_first = SubDistrict.objects.count()
        villages_first = Village.objects.count()
        ulbs_first = UrbanLocalBody.objects.count()

        self.assertGreaterEqual(states_first, 36, "All 36 States/UTs should be seeded")
        self.assertGreaterEqual(districts_first, 100, "Districts should be seeded")
        self.assertGreaterEqual(villages_first, 15, "Villages should be seeded")

        self.assertTrue(State.objects.filter(name='Gujarat', lgd_code=24).exists())
        self.assertTrue(District.objects.filter(name='Mehsana', state__name='Gujarat').exists())
        self.assertTrue(SubDistrict.objects.filter(name='Kadi', district__name='Mehsana').exists())

        log = LGDImportLog.objects.first()
        self.assertIsNotNone(log)
        self.assertEqual(log.status, 'SUCCESS')

        call_command('import_lgd_locations', '--dir', self.empty_dir, '--source', 'seed')

        self.assertEqual(State.objects.count(), states_first)
        self.assertEqual(District.objects.count(), districts_first)
        self.assertEqual(SubDistrict.objects.count(), subdistricts_first)
        self.assertEqual(Village.objects.count(), villages_first)
        self.assertEqual(UrbanLocalBody.objects.count(), ulbs_first)


OFFICIAL_FILES = {
    'states_raw.csv': (
        "S.No.,State Code,State Version,State Name,State Name,Census 2001 Code,Census 2011 Code,State or UT\n"
        "1,24,1,GUJARAT,GUJARAT,24,24,S\n"
        "2,10,1,BIHAR,BIHAR,10,10,S\n"
        "3,38,1,THE DADRA AND NAGAR HAVELI AND DAMAN AND DIU,X,38,38,U\n"
    ),
    'districts_raw.csv': (
        '"State Code","State Name","District Code","District Name","Census 2001 Code","Census 2011 Code"\n'
        '24,"GUJARAT",451,MAHESANA,4,471\n'
        '24,"GUJARAT",449,KACHCHH,1,468\n'
        '10,"BIHAR",235,AURANGABAD,,235\n'
        '38,"THE DADRA AND NAGAR HAVELI AND DAMAN AND DIU",463,DAMAN,2,495\n'
    ),
    'subdistricts_raw.csv': (
        "S.No.,State Code,State Name,District Code,District Name,Sub-district Code,Sub-district Version,Sub-district Name,Census 2001 code,Census 2011 code\n"
        "1,24,GUJARAT,451,MAHESANA,3759,1,Kadi,,03759\n"
        "2,24,GUJARAT,451,MAHESANA,3757,1,Mahesana,,03757\n"
        "3,24,GUJARAT,449,KACHCHH,3700,1,Bhuj,,00000\n"
        "4,10,BIHAR,235,AURANGABAD,1200,1,Obra,,00000\n"
    ),
    'blocks_raw.csv': (
        "S.No.,State Code,State Name,District Code,District Name,Block Code,Block Version,Block Name ,Block Name\n"
        "1,24,GUJARAT,451,MAHESANA,4001,1,KADI,\n"
        "2,24,GUJARAT,451,MAHESANA,4001,1,KADI,\n"
    ),
    'ulb_raw.csv': (
        'S.No.,"Local Body Code","Local Body Version",Local Body Name,"Local Body Name (In Local)","Localbody Type Code",Census 2011 Code,State Code,State Name\n'
        "1,251001,1,Kadi,,5,,24,GUJARAT\n"
        "2,251002,1,Orphan Town,,7,,24,GUJARAT\n"
    ),
    'municipal_directory_raw.csv': (
        "S.No,State Name,Localbody Code,Localbody Name,Census 2011 Code,District Code,District Name,Subdistrict Code,Subdistrict Name,Village Code,Village Name\n"
        "1,GUJARAT,251001,Kadi,,451,MAHESANA,3759,Kadi,,\n"
    ),
    '4-village.csv': (
        "S.No.,District Code,District Name (In English),Subdistrict Code,Subdistrict Name (In English),Village Code,Village Version,Village Name (In Englsih),Village Name (In Local),Village Status,Census 2001 Code,Census 2011 Code,State Code,State Name (In English)\r\r\n"
        "1,451,MAHESANA,3759,Kadi,509623,1,Nandasan,,Inhabitant,,509623,24,GUJARAT\r\r\n"
        "2,451,MAHESANA,3759,Kadi,509716,1,Thol,,Inhabitant,,509716,24,GUJARAT\r\r\n"
        "3,235,AURANGABAD,1200,Obra,700001,1,Obra Khas,,Inhabitant,,700001,10,BIHAR\r\r\n"
        "4,999,UNKNOWN,9999,Ghost,700002,1,Ghost Village,,Inhabitant,,,10,BIHAR\r\r\n"
    ),
}


class OfficialLGDImportTests(TestCase):
    """Official raw LGD export import path."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        for name, content in OFFICIAL_FILES.items():
            with open(os.path.join(self.dir, name), 'w', encoding='utf-8') as f:
                f.write(content)
        # Legacy sample rows with WRONG codes (as shipped by the old seed file)
        self.gj = State.objects.create(lgd_code=24, name='Gujarat', state_type='STATE')
        self.legacy_mehsana = District.objects.create(lgd_code=449, state=self.gj, name='Mehsana')
        self.legacy_kadi = SubDistrict.objects.create(lgd_code=3770, district=self.legacy_mehsana, name='Kadi')
        self.legacy_fake = District.objects.create(lgd_code=9999, state=self.gj, name='Not A Real District')

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def _run(self):
        call_command('import_lgd_locations', '--dir', self.dir)

    def test_full_import_counts_and_relationships(self):
        self._run()
        self.assertEqual(State.objects.count(), 3)
        self.assertEqual(District.objects.filter(is_active=True).count(), 4)
        self.assertEqual(SubDistrict.objects.filter(is_active=True).count(), 4)
        self.assertEqual(Block.objects.count(), 1)  # duplicate code collapsed
        self.assertEqual(UrbanLocalBody.objects.count(), 1)  # unmapped ULB skipped, not guessed
        self.assertEqual(Village.objects.count(), 3)  # village with unknown parent skipped
        obra = Village.objects.get(lgd_code=700001)
        self.assertEqual(obra.subdistrict.lgd_code, 1200)
        self.assertEqual(obra.district.state.name, 'Bihar')
        daman = District.objects.get(lgd_code=463)
        self.assertEqual(daman.state.name, 'The Dadra and Nagar Haveli and Daman and Diu')
        self.assertEqual(daman.state.state_type, 'UT')

    def test_legacy_rows_rekeyed_not_duplicated(self):
        self._run()
        self.legacy_mehsana.refresh_from_db()
        self.legacy_kadi.refresh_from_db()
        # Re-keyed to the official code, display name preserved for existing projects
        self.assertEqual(self.legacy_mehsana.lgd_code, 451)
        self.assertEqual(self.legacy_mehsana.name, 'Mehsana')
        self.assertEqual(self.legacy_kadi.lgd_code, 3759)
        # Official 449 is Kachchh, created as a separate district
        self.assertEqual(District.objects.get(lgd_code=449).name, 'Kachchh')
        self.assertEqual(District.objects.filter(state=self.gj, name__iexact='Mehsana').count(), 1)
        # Unverifiable legacy row is deactivated, not deleted
        self.legacy_fake.refresh_from_db()
        self.assertFalse(self.legacy_fake.is_active)

    def test_idempotent_rerun(self):
        self._run()
        counts = [M.objects.count() for M in (State, District, SubDistrict, Block, UrbanLocalBody, Village)]
        self._run()
        self.assertEqual(counts, [M.objects.count() for M in (State, District, SubDistrict, Block, UrbanLocalBody, Village)])
        log = LGDImportLog.objects.first()
        self.assertEqual(log.details['mode'], 'official')
        self.assertEqual(log.details['breakdown']['villages']['skipped'], 1)

    def test_dry_run_commits_nothing(self):
        call_command('import_lgd_locations', '--dir', self.dir, '--dry-run')
        self.assertEqual(District.objects.count(), 2)
        self.assertEqual(Village.objects.count(), 0)


class NameHelpersTests(TestCase):
    def test_smart_title(self):
        self.assertEqual(smart_title('NORTH AND MIDDLE ANDAMAN'), 'North and Middle Andaman')
        self.assertEqual(smart_title('Alluri Sitharama Raju'), 'Alluri Sitharama Raju')

    def test_names_match_aliases(self):
        self.assertTrue(names_match('Mehsana', 'MAHESANA'))
        self.assertTrue(names_match('Kutch', 'KACHCHH'))
        self.assertTrue(names_match('Pune Municipal Corporation (PMC)', 'Pune'))
        self.assertFalse(names_match('Jetpur', 'Khambhalia'))
