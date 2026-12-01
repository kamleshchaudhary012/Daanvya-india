import os
import csv
import json
from datetime import datetime
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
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
    LGDImportLog,
)
from locations.lgd_official import OfficialLGDImporter, has_official_sources
from locations.seed_data import (
    STATES_DATA,
    DISTRICTS_DATA,
    SUBDISTRICTS_DATA,
    BLOCKS_DATA,
    GRAM_PANCHAYATS_DATA,
    VILLAGES_DATA,
    URBAN_LOCAL_BODIES_DATA,
    WARDS_DATA,
    PINCODES_DATA,
)


class Command(BaseCommand):
    help = 'Import and synchronize official Government of India LGD administrative master data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dir',
            type=str,
            default='data/lgd',
            help='Directory containing official LGD CSV or JSON dataset files',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Validate source datasets without committing database changes',
        )
        parser.add_argument(
            '--source',
            choices=['auto', 'official', 'seed'],
            default='auto',
            help='auto: use official raw LGD CSVs when present in --dir, else bundled seed data',
        )
        parser.add_argument(
            '--skip-villages',
            action='store_true',
            help='Skip the (large) village dataset when importing official LGD files',
        )
        parser.add_argument(
            '--export-samples',
            action='store_true',
            help='Export official sample CSV/JSON template files into the target directory',
        )

    def handle(self, *args, **options):
        dir_path = options['dir']
        dry_run = options['dry_run']
        export_samples = options['export_samples']

        # Ensure directory exists
        os.makedirs(dir_path, exist_ok=True)

        if export_samples:
            self._export_samples(dir_path)
            self.stdout.write(self.style.SUCCESS(f"Successfully exported template sample files to {dir_path}"))
            return

        self.stdout.write(self.style.MIGRATE_HEADING("=" * 72))
        self.stdout.write(self.style.MIGRATE_HEADING("DAANVYA INDIA — Government of India LGD Master Data Import"))
        self.stdout.write(self.style.MIGRATE_HEADING("=" * 72))
        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN MODE: No database changes will be committed.\n"))

        import_log = LGDImportLog.objects.create(
            source_name="Government of India Local Government Directory (Ministry of Panchayati Raj)",
            dataset_version="LGD 2026.11 / Department of Posts",
            status="IN_PROGRESS" if not dry_run else "DRY_RUN",
        )

        source = options.get('source', 'auto')
        if source == 'official' or (source == 'auto' and has_official_sources(dir_path)):
            if not has_official_sources(dir_path):
                self.stderr.write(self.style.ERROR(f"No official LGD raw files found in {dir_path}"))
                import_log.status = 'FAILED'
                import_log.save()
                return
            self._run_official(dir_path, dry_run, options.get('skip_villages', False), import_log)
            return

        stats = {
            'states': {'created': 0, 'updated': 0, 'skipped': 0},
            'districts': {'created': 0, 'updated': 0, 'skipped': 0},
            'subdistricts': {'created': 0, 'updated': 0, 'skipped': 0},
            'blocks': {'created': 0, 'updated': 0, 'skipped': 0},
            'gram_panchayats': {'created': 0, 'updated': 0, 'skipped': 0},
            'villages': {'created': 0, 'updated': 0, 'skipped': 0},
            'ulbs': {'created': 0, 'updated': 0, 'skipped': 0},
            'wards': {'created': 0, 'updated': 0, 'skipped': 0},
            'pincodes': {'created': 0, 'updated': 0, 'skipped': 0},
            'errors': [],
        }

        with transaction.atomic():
            # 1. States / UTs
            self._import_states(dir_path, stats)

            # 2. Districts
            self._import_districts(dir_path, stats)

            # 3. Sub-Districts / Talukas
            self._import_subdistricts(dir_path, stats)

            # 4. Development Blocks
            self._import_blocks(dir_path, stats)

            # 5. Gram Panchayats
            self._import_gram_panchayats(dir_path, stats)

            # 6. Villages
            self._import_villages(dir_path, stats)

            # 7. Urban Local Bodies
            self._import_ulbs(dir_path, stats)

            # 8. Wards
            self._import_wards(dir_path, stats)

            # 9. Pincodes
            self._import_pincodes(dir_path, stats)

            if dry_run:
                transaction.set_rollback(True)

        # Update log
        import_log.import_completed_at = timezone.now()
        import_log.status = "SUCCESS" if not stats['errors'] else "PARTIAL"
        import_log.states_count = stats['states']['created'] + stats['states']['updated']
        import_log.districts_count = stats['districts']['created'] + stats['districts']['updated']
        import_log.subdistricts_count = stats['subdistricts']['created'] + stats['subdistricts']['updated']
        import_log.blocks_count = stats['blocks']['created'] + stats['blocks']['updated']
        import_log.gram_panchayats_count = stats['gram_panchayats']['created'] + stats['gram_panchayats']['updated']
        import_log.villages_count = stats['villages']['created'] + stats['villages']['updated']
        import_log.ulbs_count = stats['ulbs']['created'] + stats['ulbs']['updated']
        import_log.wards_count = stats['wards']['created'] + stats['wards']['updated']
        import_log.pincodes_count = stats['pincodes']['created'] + stats['pincodes']['updated']
        import_log.errors_count = len(stats['errors'])
        import_log.details = {
            'breakdown': stats,
            'completed_at': import_log.import_completed_at.isoformat(),
        }
        if not dry_run:
            import_log.save()

        # Print Output Report (Phase 10 Compliant)
        self._print_report(import_log, stats)

    # --------------------------------------------------------------------------
    # Official LGD raw-file import
    # --------------------------------------------------------------------------

    def _run_official(self, dir_path, dry_run, skip_villages, import_log):
        importer = OfficialLGDImporter(dir_path, stdout=self.stdout, skip_villages=skip_villages)
        try:
            with transaction.atomic():
                stats = importer.run()
                if dry_run:
                    transaction.set_rollback(True)
        except Exception as e:  # noqa: BLE001
            import_log.status = 'FAILED'
            import_log.errors_count = 1
            import_log.details = {'error': str(e)}
            import_log.import_completed_at = timezone.now()
            import_log.save()
            raise

        def total(level):
            s = stats.get(level, {})
            return s.get('created', 0) + s.get('updated', 0) + s.get('rekeyed', 0) + s.get('unchanged', 0)

        skipped = sum(s.get('skipped', 0) for s in stats.values())
        import_log.import_completed_at = timezone.now()
        import_log.status = 'DRY_RUN' if dry_run else ('SUCCESS' if not importer.errors else 'PARTIAL')
        import_log.dataset_version = 'LGD official raw export'
        import_log.states_count = total('states')
        import_log.districts_count = total('districts')
        import_log.subdistricts_count = total('subdistricts')
        import_log.blocks_count = total('blocks')
        import_log.villages_count = total('villages')
        import_log.ulbs_count = total('ulbs')
        import_log.skipped_count = skipped
        import_log.errors_count = len(importer.errors)
        import_log.details = {
            'mode': 'official',
            'sources': importer.sources,
            'breakdown': stats,
            'warnings': importer.warnings,
            'errors': importer.errors[:100],
            'completed_at': import_log.import_completed_at.isoformat(),
        }
        import_log.save()

        self.stdout.write(self.style.SUCCESS('=' * 110))
        self.stdout.write(self.style.SUCCESS('OFFICIAL LGD IMPORT REPORT'))
        self.stdout.write(self.style.SUCCESS('=' * 110))
        hdr = f"{'Level':<16}{'Source file':<30}{'Rows':>8}{'Unique':>8}{'Created':>9}{'Updated':>9}{'Rekeyed':>9}{'Same':>8}{'Deact.':>8}{'Skipped':>9}"
        self.stdout.write(hdr)
        self.stdout.write('-' * 110)
        for lvl, s in stats.items():
            self.stdout.write(
                f"{lvl:<16}{s.get('source_file', '')[:29]:<30}{s.get('source_rows', 0):>8}{s.get('source_unique', 0):>8}"
                f"{s.get('created', 0):>9}{s.get('updated', 0):>9}{s.get('rekeyed', 0):>9}{s.get('unchanged', 0):>8}"
                f"{s.get('deactivated_legacy', 0):>8}{s.get('skipped', 0):>9}")
        for lvl, s in stats.items():
            for sample in s.get('skipped_samples', [])[:5]:
                self.stdout.write(self.style.WARNING(f"  skipped [{lvl}] {sample}"))
        for w in importer.warnings:
            self.stdout.write(self.style.WARNING(f"  note: {w}"))
        for e in importer.errors[:10]:
            self.stdout.write(self.style.ERROR(f"  error: {e}"))
        self.stdout.write(f"Status: {import_log.status}")

    # --------------------------------------------------------------------------
    # Import Handlers (bundled seed data / standardised CSV-JSON files)
    # --------------------------------------------------------------------------

    def _import_states(self, dir_path, stats):
        raw_items = self._read_data_file(dir_path, 'states') or STATES_DATA
        for item in raw_items:
            try:
                lgd_code = int(item['lgd_code'])
                name = item['name'].strip()
                state_type = item.get('state_type', 'STATE').strip().upper()
                obj, created = State.objects.update_or_create(
                    lgd_code=lgd_code,
                    defaults={
                        'name': name,
                        'state_type': state_type,
                        'state_code_short': item.get('state_code_short', '').strip().upper(),
                        'census_2011_code': str(item.get('census_2011_code', '')).strip(),
                        'is_active': True,
                    }
                )
                if created:
                    stats['states']['created'] += 1
                else:
                    stats['states']['updated'] += 1
            except Exception as e:
                stats['errors'].append(f"State error: {e}")

    def _import_districts(self, dir_path, stats):
        raw_items = self._read_data_file(dir_path, 'districts') or DISTRICTS_DATA
        for item in raw_items:
            try:
                lgd_code = int(item['lgd_code'])
                state_code = item.get('state_lgd_code')
                state = None
                if state_code:
                    state = State.objects.filter(lgd_code=int(state_code)).first()
                if not state and 'state_name' in item:
                    state = State.objects.filter(name__iexact=item['state_name'].strip()).first()
                if not state:
                    stats['districts']['skipped'] += 1
                    continue

                obj, created = District.objects.update_or_create(
                    lgd_code=lgd_code,
                    defaults={
                        'state': state,
                        'name': item['name'].strip(),
                        'headquarters': item.get('headquarters', '').strip(),
                        'census_2011_code': str(item.get('census_2011_code', '')).strip(),
                        'is_active': True,
                    }
                )
                if created:
                    stats['districts']['created'] += 1
                else:
                    stats['districts']['updated'] += 1
            except Exception as e:
                stats['errors'].append(f"District error: {e}")

    def _import_subdistricts(self, dir_path, stats):
        raw_items = self._read_data_file(dir_path, 'subdistricts') or SUBDISTRICTS_DATA
        for item in raw_items:
            try:
                lgd_code = int(item['lgd_code'])
                district_code = item.get('district_lgd_code')
                district = None
                if district_code:
                    district = District.objects.filter(lgd_code=int(district_code)).first()
                if not district and 'district_name' in item:
                    district = District.objects.filter(name__iexact=item['district_name'].strip()).first()
                if not district:
                    stats['subdistricts']['skipped'] += 1
                    continue

                obj, created = SubDistrict.objects.update_or_create(
                    lgd_code=lgd_code,
                    defaults={
                        'district': district,
                        'name': item['name'].strip(),
                        'census_2011_code': str(item.get('census_2011_code', '')).strip(),
                        'is_active': True,
                    }
                )
                if created:
                    stats['subdistricts']['created'] += 1
                else:
                    stats['subdistricts']['updated'] += 1
            except Exception as e:
                stats['errors'].append(f"SubDistrict error: {e}")

    def _import_blocks(self, dir_path, stats):
        raw_items = self._read_data_file(dir_path, 'blocks') or BLOCKS_DATA
        for item in raw_items:
            try:
                lgd_code = int(item['lgd_code'])
                district = District.objects.filter(lgd_code=int(item['district_lgd_code'])).first()
                if not district:
                    stats['blocks']['skipped'] += 1
                    continue

                obj, created = Block.objects.update_or_create(
                    lgd_code=lgd_code,
                    defaults={
                        'district': district,
                        'name': item['name'].strip(),
                        'is_active': True,
                    }
                )
                if created:
                    stats['blocks']['created'] += 1
                else:
                    stats['blocks']['updated'] += 1
            except Exception as e:
                stats['errors'].append(f"Block error: {e}")

    def _import_gram_panchayats(self, dir_path, stats):
        raw_items = self._read_data_file(dir_path, 'gram_panchayats') or GRAM_PANCHAYATS_DATA
        for item in raw_items:
            try:
                lgd_code = int(item['lgd_code'])
                district = District.objects.filter(lgd_code=int(item['district_lgd_code'])).first()
                if not district:
                    stats['gram_panchayats']['skipped'] += 1
                    continue

                block = Block.objects.filter(lgd_code=int(item['block_lgd_code'])).first() if item.get('block_lgd_code') else None
                subdistrict = SubDistrict.objects.filter(lgd_code=int(item['subdistrict_lgd_code'])).first() if item.get('subdistrict_lgd_code') else None

                obj, created = GramPanchayat.objects.update_or_create(
                    lgd_code=lgd_code,
                    defaults={
                        'district': district,
                        'block': block,
                        'subdistrict': subdistrict,
                        'name': item['name'].strip(),
                        'is_active': True,
                    }
                )
                if created:
                    stats['gram_panchayats']['created'] += 1
                else:
                    stats['gram_panchayats']['updated'] += 1
            except Exception as e:
                stats['errors'].append(f"GramPanchayat error: {e}")

    def _import_villages(self, dir_path, stats):
        raw_items = self._read_data_file(dir_path, 'villages') or VILLAGES_DATA
        for item in raw_items:
            try:
                lgd_code = int(item['lgd_code'])
                district = District.objects.filter(lgd_code=int(item['district_lgd_code'])).first()
                subdistrict = SubDistrict.objects.filter(lgd_code=int(item['subdistrict_lgd_code'])).first()
                if not district or not subdistrict:
                    stats['villages']['skipped'] += 1
                    continue

                gp = None
                if item.get('gp_lgd_code'):
                    gp = GramPanchayat.objects.filter(lgd_code=int(item['gp_lgd_code'])).first()

                obj, created = Village.objects.update_or_create(
                    lgd_code=lgd_code,
                    defaults={
                        'district': district,
                        'subdistrict': subdistrict,
                        'gram_panchayat': gp,
                        'name': item['name'].strip(),
                        'pincode': item.get('pincode', '').strip(),
                        'is_active': True,
                    }
                )
                if created:
                    stats['villages']['created'] += 1
                else:
                    stats['villages']['updated'] += 1
            except Exception as e:
                stats['errors'].append(f"Village error: {e}")

    def _import_ulbs(self, dir_path, stats):
        raw_items = self._read_data_file(dir_path, 'urban_local_bodies') or URBAN_LOCAL_BODIES_DATA
        for item in raw_items:
            try:
                lgd_code = int(item['lgd_code'])
                district = District.objects.filter(lgd_code=int(item['district_lgd_code'])).first()
                if not district:
                    stats['ulbs']['skipped'] += 1
                    continue

                obj, created = UrbanLocalBody.objects.update_or_create(
                    lgd_code=lgd_code,
                    defaults={
                        'district': district,
                        'name': item['name'].strip(),
                        'ulb_type': item.get('ulb_type', 'MUNICIPALITY').strip().upper(),
                        'is_active': True,
                    }
                )
                if created:
                    stats['ulbs']['created'] += 1
                else:
                    stats['ulbs']['updated'] += 1
            except Exception as e:
                stats['errors'].append(f"ULB error: {e}")

    def _import_wards(self, dir_path, stats):
        raw_items = self._read_data_file(dir_path, 'wards') or WARDS_DATA
        for item in raw_items:
            try:
                lgd_code = int(item['lgd_code'])
                ulb = UrbanLocalBody.objects.filter(lgd_code=int(item['ulb_lgd_code'])).first()
                if not ulb:
                    stats['wards']['skipped'] += 1
                    continue

                obj, created = Ward.objects.update_or_create(
                    lgd_code=lgd_code,
                    defaults={
                        'urban_local_body': ulb,
                        'name': item['name'].strip(),
                        'ward_number': str(item.get('ward_number', '')).strip(),
                        'pincode': str(item.get('pincode', '')).strip(),
                        'is_active': True,
                    }
                )
                if created:
                    stats['wards']['created'] += 1
                else:
                    stats['wards']['updated'] += 1
            except Exception as e:
                stats['errors'].append(f"Ward error: {e}")

    def _import_pincodes(self, dir_path, stats):
        raw_items = self._read_data_file(dir_path, 'pincodes') or PINCODES_DATA
        for item in raw_items:
            try:
                pincode = str(item['pincode']).strip()
                state = State.objects.filter(lgd_code=int(item['state_lgd_code'])).first()
                district = District.objects.filter(lgd_code=int(item['district_lgd_code'])).first()
                if not state or not district:
                    stats['pincodes']['skipped'] += 1
                    continue

                obj, created = PincodeMapping.objects.update_or_create(
                    pincode=pincode,
                    district=district,
                    office_name=item.get('office_name', '').strip(),
                    defaults={
                        'state': state,
                        'taluka': item.get('taluka', '').strip(),
                        'is_active': True,
                    }
                )
                if created:
                    stats['pincodes']['created'] += 1
                else:
                    stats['pincodes']['updated'] += 1
            except Exception as e:
                stats['errors'].append(f"Pincode error: {e}")

    # --------------------------------------------------------------------------
    # Helper Utilities
    # --------------------------------------------------------------------------

    def _read_data_file(self, dir_path, base_name):
        """Reads CSV or JSON file if present in dir_path."""
        json_path = os.path.join(dir_path, f"{base_name}.json")
        csv_path = os.path.join(dir_path, f"{base_name}.csv")

        if os.path.exists(json_path):
            with open(json_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        elif os.path.exists(csv_path):
            items = []
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    items.append(row)
            return items
        return None

    def _export_samples(self, dir_path):
        """Exports template sample files to data/lgd for user reference."""
        files = {
            'states_sample.json': STATES_DATA[:5],
            'districts_sample.json': DISTRICTS_DATA[:10],
            'subdistricts_sample.json': SUBDISTRICTS_DATA[:10],
            'blocks_sample.json': BLOCKS_DATA[:5],
            'gram_panchayats_sample.json': GRAM_PANCHAYATS_DATA[:10],
            'villages_sample.json': VILLAGES_DATA[:10],
            'urban_local_bodies_sample.json': URBAN_LOCAL_BODIES_DATA[:5],
            'wards_sample.json': WARDS_DATA[:6],
            'pincodes_sample.json': PINCODES_DATA[:5],
        }
        for filename, data in files.items():
            filepath = os.path.join(dir_path, filename)
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)

    def _print_report(self, import_log, stats):
        self.stdout.write("\n" + self.style.SUCCESS("=" * 72))
        self.stdout.write(self.style.SUCCESS("LGD MASTER DATA IMPORT REPORT"))
        self.stdout.write(self.style.SUCCESS("=" * 72))
        self.stdout.write(f"Source: {import_log.source_name}")
        self.stdout.write(f"Dataset Version: {import_log.dataset_version}")
        self.stdout.write(f"Import Started: {import_log.import_started_at.strftime('%Y-%m-%d %H:%M:%S UTC')}")
        self.stdout.write(f"Status: {import_log.status}\n")

        headers = [
            ("Administrative Tier", "Created", "Updated", "Total"),
            ("-" * 35, "-" * 8, "-" * 8, "-" * 8),
            ("1. States & Union Territories", str(stats['states']['created']), str(stats['states']['updated']), str(stats['states']['created'] + stats['states']['updated'])),
            ("2. Districts", str(stats['districts']['created']), str(stats['districts']['updated']), str(stats['districts']['created'] + stats['districts']['updated'])),
            ("3. Sub-Districts / Talukas", str(stats['subdistricts']['created']), str(stats['subdistricts']['updated']), str(stats['subdistricts']['created'] + stats['subdistricts']['updated'])),
            ("4. Development Blocks", str(stats['blocks']['created']), str(stats['blocks']['updated']), str(stats['blocks']['created'] + stats['blocks']['updated'])),
            ("5. Gram Panchayats", str(stats['gram_panchayats']['created']), str(stats['gram_panchayats']['updated']), str(stats['gram_panchayats']['created'] + stats['gram_panchayats']['updated'])),
            ("6. Revenue Villages", str(stats['villages']['created']), str(stats['villages']['updated']), str(stats['villages']['created'] + stats['villages']['updated'])),
            ("7. Urban Local Bodies (ULBs)", str(stats['ulbs']['created']), str(stats['ulbs']['updated']), str(stats['ulbs']['created'] + stats['ulbs']['updated'])),
            ("8. Urban Wards / Zones", str(stats['wards']['created']), str(stats['wards']['updated']), str(stats['wards']['created'] + stats['wards']['updated'])),
            ("9. PIN Code Mappings", str(stats['pincodes']['created']), str(stats['pincodes']['updated']), str(stats['pincodes']['created'] + stats['pincodes']['updated'])),
        ]

        for col1, col2, col3, col4 in headers:
            self.stdout.write(f"{col1:<38} {col2:>8} {col3:>8} {col4:>8}")

        self.stdout.write("-" * 72)
        if stats['errors']:
            self.stdout.write(self.style.ERROR(f"Import Errors Encountered ({len(stats['errors'])}):"))
            for err in stats['errors'][:5]:
                self.stdout.write(self.style.ERROR(f"  • {err}"))
        else:
            self.stdout.write(self.style.SUCCESS("All official LGD records synchronized with ZERO errors.\n"))
