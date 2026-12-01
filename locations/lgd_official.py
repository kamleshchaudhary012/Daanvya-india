"""
Official Government of India LGD (Local Government Directory) raw-file importer.

Reads the raw CSV exports published at https://lgdirectory.gov.in/ (and mirrored on
https://data.gov.in/catalog/local-government-directory-lgd) and synchronises them
into the existing ``locations`` models.

Design goals
------------
* Idempotent: re-running never creates duplicates (``lgd_code`` is the identity).
* Safe for legacy data: earlier sample/seed rows used LGD codes that do NOT match the
  official directory. Those rows are *re-keyed* to the correct official code by
  matching their name under the same (official) parent. Rows that cannot be matched
  to any official record are deactivated (``is_active=False``), never deleted, so no
  foreign keys (e.g. CustomLocationRequest) are broken.
* Existing display names are preserved when a legacy row is re-keyed, so free-text
  location values stored on existing Projects keep matching.
* Fast: bulk_create / bulk_update with in-memory indexes (662k+ villages).
* Nothing is fabricated: only records present in the official files are created.
"""
import csv
import os
import re
from collections import defaultdict
from difflib import SequenceMatcher

from locations.models import (
    State,
    District,
    SubDistrict,
    Block,
    Village,
    UrbanLocalBody,
    UrbanLocalBodyType,
    Ward,
    GramPanchayat,
)

# Temporary code space used while swapping legacy codes (PositiveIntegerField max = 2147483647)
TEMP_CODE_OFFSET = 2_000_000_000
BATCH_SIZE = 5000
NAME_MAX = 128

# --------------------------------------------------------------------------------------
# Source file aliases (raw LGD export name first, then standardised names)
# --------------------------------------------------------------------------------------
SOURCE_FILES = {
    'states': ['states_raw.csv', 'allStateofIndia.csv', 'states_lgd.csv'],
    'districts': ['districts_raw.csv', 'allDistrictofIndia.csv', 'districts_lgd.csv'],
    'subdistricts': ['subdistricts_raw.csv', 'subDistrictofIndia.csv', 'subdistricts_lgd.csv'],
    'blocks': ['blocks_raw.csv', 'blockofIndia.csv', 'blocks_lgd.csv'],
    'ulbs': ['ulb_raw.csv', 'urbanLocalBodies.csv', 'ulbs_lgd.csv'],
    'ulb_district_map': ['municipal_directory_raw.csv', 'municipalDirectory.csv'],
    'villages': ['4-village.csv', 'villages_raw.csv', 'villageofIndia.csv', 'villages_lgd.csv'],
}

# Header aliases (normalised: lowercase, alnum only)
H = {
    'state_code': ['statecode', 'statelgdcode'],
    'state_name': ['statenameinenglish', 'statename'],
    'state_or_ut': ['stateorut'],
    'census2011': ['census2011code'],
    'district_code': ['districtcode', 'districtlgdcode'],
    'district_name': ['districtnameinenglish', 'districtname'],
    'subdistrict_code': ['subdistrictcode', 'subdistrictlgdcode'],
    'subdistrict_name': ['subdistrictnameinenglish', 'subdistrictname'],
    'block_code': ['blockcode', 'blocklgdcode'],
    'block_name': ['blocknameinenglish', 'blockname'],
    'localbody_code': ['localbodycode', 'localbodylgdcode'],
    'localbody_name': ['localbodynameinenglish', 'localbodyname'],
    'localbody_type': ['localbodytypecode'],
    'village_code': ['villagecode', 'villagelgdcode'],
    'village_name': ['villagenameinenglish', 'villagenameinenglsih', 'villagename'],
}

# LGD "Localbody Type Code" -> internal ULB type
ULB_TYPE_MAP = {
    '4': UrbanLocalBodyType.MUNICIPAL_CORPORATION,
    '5': UrbanLocalBodyType.MUNICIPALITY,
    '6': UrbanLocalBodyType.TOWN_PANCHAYAT,   # Notified Area Council
    '7': UrbanLocalBodyType.TOWN_PANCHAYAT,   # Town Panchayat / Nagar Panchayat
    '8': UrbanLocalBodyType.CANTONMENT_BOARD,
}

# Well-known official renames (normalised legacy name -> normalised LGD name variants)
NAME_ALIASES = {
    'chhatrapatisambhajinagar': ['aurangabad'],
    'dharashiv': ['osmanabad'],
    'ahilyanagar': ['ahmednagar', 'ahmadnagar'],
    'ahmednagar': ['ahilyanagar', 'ahmadnagar'],
    'ahmedabad': ['ahmadabad'],
    'gurugram': ['gurgaon'],
    'nuh': ['mewat'],
    'prayagraj': ['allahabad'],
    'ayodhya': ['faizabad'],
    'bengaluruurban': ['bangaloreurban'],
    'bengalururural': ['bangalorerural'],
    'mysuru': ['mysore'],
    'belagavi': ['belgaum'],
    'kalaburagi': ['gulbarga'],
    'dahod': ['dohad'],
    'kutch': ['kachchh'],
    'mehsana': ['mahesana'],
    'mumbaicity': ['mumbai'],
    'maval': ['mawal'],
    'north24parganas': ['24paraganasnorth', 'northtwentyfourparganas'],
    'south24parganas': ['24paraganassouth', 'southtwentyfourparganas'],
    # Delhi revenue districts are listed in LGD without the "Delhi" suffix
    'centraldelhi': ['central'],
    'eastdelhi': ['east'],
    'northdelhi': ['north'],
    'northeastdelhi': ['northeast'],
    'northwestdelhi': ['northwest'],
    'southdelhi': ['south'],
    'southeastdelhi': ['southeast'],
    'southwestdelhi': ['southwest'],
    'westdelhi': ['west'],
}

STRIP_SUFFIXES = [
    'municipal corporation', 'municipal council', 'municipal board', 'municipality',
    'nagar nigam', 'nagar palika parishad', 'nagar palika', 'nagar panchayat',
    'town panchayat', 'cantonment board', 'block', 'taluka', 'tehsil', 'mandal',
]

SMALL_WORDS = {'and', 'of', 'the', 'in', 'on', 'at', 'by', 'for'}


# --------------------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------------------
def _norm_header(h):
    return re.sub(r'[^a-z0-9]', '', (h or '').lower())


def norm_name(name):
    s = (name or '').lower().replace('&', ' and ')
    s = re.sub(r'\(.*?\)', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    for suf in STRIP_SUFFIXES:
        if s.endswith(' ' + suf):
            s = s[: -len(suf) - 1].strip()
    return re.sub(r'[^a-z0-9]', '', s)


def names_match(a, b, threshold=0.85):
    na, nb = norm_name(a), norm_name(b)
    if not na or not nb:
        return False
    if na == nb or nb in NAME_ALIASES.get(na, []) or na in NAME_ALIASES.get(nb, []):
        return True
    return SequenceMatcher(None, na, nb).ratio() >= threshold


def name_score(a, b):
    na, nb = norm_name(a), norm_name(b)
    if not na or not nb:
        return 0.0
    if na == nb or nb in NAME_ALIASES.get(na, []) or na in NAME_ALIASES.get(nb, []):
        return 1.0
    return SequenceMatcher(None, na, nb).ratio()


def smart_title(name):
    """Title-case names that the LGD export ships in ALL CAPS; leave mixed-case names alone."""
    name = re.sub(r'\s+', ' ', (name or '').strip())
    letters = [c for c in name if c.isalpha()]
    if not letters or not all(c.isupper() for c in letters if c.isascii()):
        return name
    words = name.split(' ')
    out = []
    for i, w in enumerate(words):
        lw = w.lower()
        if i > 0 and lw in SMALL_WORDS:
            out.append(lw)
        else:
            out.append('-'.join(p[:1].upper() + p[1:].lower() if p else p for p in w.split('-')))
    return ' '.join(out)


def _int(v):
    try:
        v = str(v).strip()
        return int(v) if v else None
    except (TypeError, ValueError):
        return None


def clean_census(v):
    v = (v or '').strip()
    return '' if not v or set(v) <= {'0'} else v[:16]


def find_source(dir_path, key):
    for fname in SOURCE_FILES[key]:
        p = os.path.join(dir_path, fname)
        if os.path.exists(p):
            return p
    return None


def has_official_sources(dir_path):
    return bool(find_source(dir_path, 'districts') and find_source(dir_path, 'states'))


def read_rows(path):
    """Yield dict rows with normalised headers. Handles BOM and stray CRs."""
    with open(path, 'r', encoding='utf-8-sig', newline='') as f:
        reader = csv.reader((line.replace('\r', '') for line in f))
        headers = None
        for row in reader:
            if headers is None:
                headers = [_norm_header(h) for h in row]
                continue
            if not row or not any(c.strip() for c in row):
                continue
            d = {}
            for h, v in zip(headers, row):
                if h and h not in d:  # first occurrence wins (some exports repeat columns)
                    d[h] = v.strip()
                elif h and not d.get(h) and v.strip():
                    d[h] = v.strip()
            yield d


def pick(row, key):
    for alias in H[key]:
        v = row.get(alias)
        if v not in (None, ''):
            return v
    return ''


# --------------------------------------------------------------------------------------
# Importer
# --------------------------------------------------------------------------------------
class OfficialLGDImporter:
    def __init__(self, dir_path, stdout=None, skip_villages=False):
        self.dir_path = dir_path
        self.stdout = stdout
        self.skip_villages = skip_villages
        self.stats = {}
        self.sources = {}
        self.errors = []
        self.warnings = []

    def log(self, msg):
        if self.stdout:
            self.stdout.write(msg)

    def _stat(self, level):
        return self.stats.setdefault(level, {
            'source_file': '', 'source_rows': 0, 'source_unique': 0,
            'created': 0, 'updated': 0, 'rekeyed': 0, 'unchanged': 0,
            'deactivated_legacy': 0, 'skipped': 0, 'skipped_samples': [],
        })

    # ---------------------------------------------------------------- generic sync
    def sync_level(self, level, model, official, parent_field, parent_id_by_code,
                   build_fields, unique_name=True, update_names=False):
        """
        official: {code: {'parent': parent_code, 'name': str, ...}}
        parent_field: FK attname (e.g. 'state_id')
        parent_id_by_code: {official parent code: parent pk}
        build_fields: fn(code, rec) -> dict of extra model fields
        """
        st = self._stat(level)
        st['source_unique'] = len(official)
        code_by_parent_id = {v: k for k, v in parent_id_by_code.items()}

        existing = list(model.objects.values('id', 'lgd_code', 'name', parent_field, 'is_active'))
        by_parent_official = defaultdict(list)
        for code, rec in official.items():
            by_parent_official[rec['parent']].append(code)

        claimed = {}          # official code -> existing id
        to_match = []
        for row in existing:
            rec = official.get(row['lgd_code'])
            if rec and names_match(row['name'], rec['name']):
                claimed[row['lgd_code']] = row['id']
            else:
                to_match.append(row)

        rekey = {}            # existing id -> official code
        unmatched = []
        for row in to_match:
            pcode = code_by_parent_id.get(row[parent_field])
            best, best_score = None, 0.0
            for code in by_parent_official.get(pcode, []):
                if code in claimed:
                    continue
                sc = name_score(row['name'], official[code]['name'])
                if sc > best_score:
                    best, best_score = code, sc
            if best is not None and best_score >= 0.85:
                claimed[best] = row['id']
                rekey[row['id']] = best
            else:
                unmatched.append(row)

        # Phase A: move legacy rows that need a new code out of the way
        moving_ids = list(rekey.keys()) + [r['id'] for r in unmatched]
        if moving_ids:
            objs = list(model.objects.filter(id__in=moving_ids))
            for o in objs:
                o.lgd_code = TEMP_CODE_OFFSET + o.id
            model.objects.bulk_update(objs, ['lgd_code'], batch_size=BATCH_SIZE)

        # Phase B: assign official codes to matched rows, deactivate unmatched ones
        if rekey:
            objs = list(model.objects.filter(id__in=rekey.keys()))
            fields_to_update = {'lgd_code', 'is_active', parent_field}
            for o in objs:
                code = rekey[o.id]
                rec = official[code]
                o.lgd_code = code
                o.is_active = True
                pid = parent_id_by_code.get(rec['parent'])
                if pid:
                    setattr(o, parent_field, pid)
                for k, v in build_fields(code, rec).items():
                    setattr(o, k, v)
                    fields_to_update.add(k)
            model.objects.bulk_update(objs, list(fields_to_update), batch_size=BATCH_SIZE)
            st['rekeyed'] += len(objs)
        if unmatched:
            model.objects.filter(id__in=[r['id'] for r in unmatched]).update(is_active=False)
            st['deactivated_legacy'] += len(unmatched)
            st['deactivated_samples'] = [r['name'] for r in unmatched[:15]]

        # Phase C: refresh records that already carried the correct code
        correct_ids = {claimed[c] for c in claimed} - set(rekey.keys())
        if correct_ids:
            changed = []
            upd_fields = {'is_active', parent_field}
            for o in model.objects.filter(id__in=correct_ids).iterator(chunk_size=BATCH_SIZE):
                rec = official[o.lgd_code]
                dirty = False
                pid = parent_id_by_code.get(rec['parent'])
                if pid and getattr(o, parent_field) != pid:
                    setattr(o, parent_field, pid)
                    dirty = True
                if not o.is_active:
                    o.is_active = True
                    dirty = True
                for k, v in build_fields(o.lgd_code, rec).items():
                    if getattr(o, k) != v:
                        setattr(o, k, v)
                        upd_fields.add(k)
                        dirty = True
                if dirty:
                    changed.append(o)
            if changed:
                model.objects.bulk_update(changed, list(upd_fields), batch_size=BATCH_SIZE)
            st['updated'] += len(changed)
            st['unchanged'] += len(correct_ids) - len(changed)

        # Phase D: create every official record not yet present
        used_names = set()
        if unique_name:
            for pid, nm in model.objects.values_list(parent_field, 'name'):
                used_names.add((pid, nm.lower()))
        new_objs = []
        for code, rec in official.items():
            if code in claimed:
                continue
            pid = parent_id_by_code.get(rec['parent'])
            if not pid:
                st['skipped'] += 1
                if len(st['skipped_samples']) < 15:
                    st['skipped_samples'].append(
                        f"{rec['name']} (LGD {code}): parent LGD {rec['parent']} not found")
                continue
            name = smart_title(rec['name'])[:NAME_MAX] or f'LGD {code}'
            if unique_name:
                if (pid, name.lower()) in used_names:
                    name = f"{name} ({code})"[:NAME_MAX]
                used_names.add((pid, name.lower()))
            kwargs = {'lgd_code': code, 'name': name, parent_field: pid, 'is_active': True}
            kwargs.update(build_fields(code, rec))
            new_objs.append(model(**kwargs))
            if len(new_objs) >= BATCH_SIZE:
                model.objects.bulk_create(new_objs, batch_size=BATCH_SIZE)
                st['created'] += len(new_objs)
                new_objs = []
        if new_objs:
            model.objects.bulk_create(new_objs, batch_size=BATCH_SIZE)
            st['created'] += len(new_objs)

        return dict(model.objects.filter(lgd_code__lt=TEMP_CODE_OFFSET)
                    .values_list('lgd_code', 'id'))

    # ---------------------------------------------------------------- loaders
    def _load(self, level, key, parse):
        path = find_source(self.dir_path, key)
        st = self._stat(level)
        if not path:
            self.warnings.append(f"{level}: no official source file found ({', '.join(SOURCE_FILES[key])})")
            return None
        st['source_file'] = os.path.basename(path)
        self.sources[level] = st['source_file']
        out = {}
        for row in read_rows(path):
            st['source_rows'] += 1
            try:
                item = parse(row)
            except Exception as e:  # noqa: BLE001
                item = None
                self.errors.append(f"{level}: {e}")
            if not item:
                st['skipped'] += 1
                if len(st['skipped_samples']) < 15:
                    st['skipped_samples'].append(f"invalid row: {dict(list(row.items())[:6])}")
                continue
            code, rec = item
            out[code] = rec  # duplicate codes collapse onto one record
        st['duplicate_codes_in_source'] = st['source_rows'] - st['skipped'] - len(out)
        return out

    # ---------------------------------------------------------------- run
    def run(self):
        # 1. States / UTs ---------------------------------------------------
        def p_state(r):
            code, name = _int(pick(r, 'state_code')), pick(r, 'state_name')
            if not code or not name:
                return None
            ut = pick(r, 'state_or_ut').upper()
            return code, {'parent': 0, 'name': name,
                          'state_type': 'UT' if ut == 'U' else 'STATE',
                          'census': clean_census(pick(r, 'census2011'))}

        states = self._load('states', 'states', p_state) or {}
        st = self._stat('states')
        st['source_unique'] = len(states)
        existing_states = {s.lgd_code: s for s in State.objects.all()}
        for code, rec in states.items():
            obj = existing_states.get(code)
            if obj:
                changed = False
                for k, v in (('state_type', rec['state_type']), ('census_2011_code', rec['census']), ('is_active', True)):
                    if getattr(obj, k) != v:
                        setattr(obj, k, v)
                        changed = True
                if changed:
                    obj.save(update_fields=['state_type', 'census_2011_code', 'is_active', 'updated_at'])
                    st['updated'] += 1
                else:
                    st['unchanged'] += 1
            else:
                State.objects.create(lgd_code=code, name=smart_title(rec['name']),
                                     state_type=rec['state_type'], census_2011_code=rec['census'])
                st['created'] += 1
        state_ids = dict(State.objects.values_list('lgd_code', 'id'))

        # 2. Districts -------------------------------------------------------
        def p_district(r):
            code, scode, name = _int(pick(r, 'district_code')), _int(pick(r, 'state_code')), pick(r, 'district_name')
            if not code or not scode or not name:
                return None
            return code, {'parent': scode, 'name': name, 'census': pick(r, 'census2011')}

        districts = self._load('districts', 'districts', p_district)
        district_ids = {}
        if districts is not None:
            district_ids = self.sync_level(
                'districts', District, districts, 'state_id', state_ids,
                lambda c, r: {'census_2011_code': clean_census(r['census'])})

        # 3. Sub-districts ---------------------------------------------------
        def p_sub(r):
            code, dcode, name = _int(pick(r, 'subdistrict_code')), _int(pick(r, 'district_code')), pick(r, 'subdistrict_name')
            if not code or not dcode or not name:
                return None
            return code, {'parent': dcode, 'name': name, 'census': pick(r, 'census2011')}

        subs = self._load('subdistricts', 'subdistricts', p_sub)
        sub_ids = {}
        sub_district = {}
        if subs is not None:
            sub_district = {c: r['parent'] for c, r in subs.items()}
            sub_ids = self.sync_level(
                'subdistricts', SubDistrict, subs, 'district_id', district_ids,
                lambda c, r: {'census_2011_code': clean_census(r['census'])})

        # 4. Blocks ----------------------------------------------------------
        def p_block(r):
            code, dcode, name = _int(pick(r, 'block_code')), _int(pick(r, 'district_code')), pick(r, 'block_name')
            if not code or not dcode or not name:
                return None
            return code, {'parent': dcode, 'name': name}

        blocks = self._load('blocks', 'blocks', p_block)
        if blocks is not None:
            self.sync_level('blocks', Block, blocks, 'district_id', district_ids, lambda c, r: {})

        # 5. Urban Local Bodies ---------------------------------------------
        ulb_district = {}
        map_path = find_source(self.dir_path, 'ulb_district_map')
        if map_path:
            self.sources['ulb_district_map'] = os.path.basename(map_path)
            for r in read_rows(map_path):
                lb, dc = _int(pick(r, 'localbody_code')), _int(pick(r, 'district_code'))
                if lb and dc and lb not in ulb_district:
                    ulb_district[lb] = dc

        def p_ulb(r):
            code, name = _int(pick(r, 'localbody_code')), pick(r, 'localbody_name')
            if not code or not name:
                return None
            return code, {'parent': ulb_district.get(code), 'name': name,
                          'type': ULB_TYPE_MAP.get(pick(r, 'localbody_type'), UrbanLocalBodyType.OTHER)}

        ulbs = self._load('ulbs', 'ulbs', p_ulb)
        ulb_ids = {}
        if ulbs is not None:
            ulb_ids = self.sync_level('ulbs', UrbanLocalBody, ulbs, 'district_id', district_ids,
                                      lambda c, r: {'ulb_type': r['type']})

        # 6. Villages --------------------------------------------------------
        if not self.skip_villages:
            def p_village(r):
                code, scode, name = _int(pick(r, 'village_code')), _int(pick(r, 'subdistrict_code')), pick(r, 'village_name')
                if not code or not scode or not name:
                    return None
                return code, {'parent': scode, 'name': name,
                              'district': _int(pick(r, 'district_code')) or sub_district.get(scode),
                              'census': pick(r, 'census2011')}

            villages = self._load('villages', 'villages', p_village)
            if villages is not None:
                def v_fields(c, r):
                    # district is derived from the official sub-district (authoritative parent)
                    dcode = sub_district.get(r['parent']) or r['district']
                    return {'district_id': district_ids.get(dcode),
                            'census_2011_code': clean_census(r['census'])}
                # villages whose district cannot be resolved are skipped (parent check covers it)
                valid = {c: r for c, r in villages.items()
                         if district_ids.get(sub_district.get(r['parent']) or r['district'])}
                st = self._stat('villages')
                dropped = len(villages) - len(valid)
                if dropped:
                    st['skipped'] += dropped
                    for c, r in list((c, r) for c, r in villages.items() if c not in valid)[:15]:
                        st['skipped_samples'].append(
                            f"{r['name']} (LGD {c}): sub-district LGD {r['parent']} not in official sub-district file")
                self.sync_level('villages', Village, valid, 'subdistrict_id', sub_ids, v_fields,
                                unique_name=False)
                st['source_unique'] = len(villages)

        # 7. Legacy GP / Ward rows: official datasets not supplied -> keep, but
        #    deactivate those whose parent was deactivated as non-official.
        gp_off = GramPanchayat.objects.filter(district__is_active=False, is_active=True).update(is_active=False)
        ward_off = Ward.objects.filter(urban_local_body__is_active=False, is_active=True).update(is_active=False)
        self._stat('gram_panchayats')['deactivated_legacy'] = gp_off
        self._stat('wards')['deactivated_legacy'] = ward_off
        for lvl in ('gram_panchayats', 'wards'):
            if lvl not in self.sources:
                self.warnings.append(
                    f"{lvl}: official LGD dataset not present in {self.dir_path}; existing records left as-is")

        return self.stats
