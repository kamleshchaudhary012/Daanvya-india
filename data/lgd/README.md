# Local Government Directory (LGD) — Official Data Import Guide
## DAANVYA INDIA Administrative Master Data System

This directory houses the official datasets from the **Government of India's Local Government Directory (LGD)**, maintained by the Ministry of Panchayati Raj.

### Official Government Sources
- **Official LGD Portal:** [https://lgdirectory.gov.in/](https://lgdirectory.gov.in/)
- **LGD Download Directory:** [https://lgdirectory.gov.in/downloadDirectory.do](https://lgdirectory.gov.in/downloadDirectory.do)
- **Open Government Data (OGD) Platform India:** [https://data.gov.in/catalog/local-government-directory-lgd](https://data.gov.in/catalog/local-government-directory-lgd)
- **Department of Posts PIN Code Directory:** [https://data.gov.in/resource/all-india-pincode-directory](https://data.gov.in/resource/all-india-pincode-directory)

---

### Supported File Formats & Placement

You can place official LGD export files (in CSV or JSON format) directly into this folder (`data/lgd/`). The management command automatically parses and imports them into the DAANVYA INDIA database:

| File Name | Level / Classification | Key Columns Expected |
|-----------|------------------------|----------------------|
| `states.csv` or `states.json` | States & Union Territories | `lgd_code`, `name`, `state_type` (`STATE` or `UT`), `census_code`, `state_code_short` |
| `districts.csv` or `districts.json` | Districts | `lgd_code`, `state_lgd_code` or `state_name`, `name`, `headquarters` |
| `subdistricts.csv` or `subdistricts.json` | Sub-Districts / Talukas / Tehsils | `lgd_code`, `district_lgd_code` or `district_name`, `name` |
| `blocks.csv` or `blocks.json` | Development Blocks (C.D. Blocks) | `lgd_code`, `district_lgd_code` or `district_name`, `name` |
| `gram_panchayats.csv` or `gram_panchayats.json` | Gram Panchayats | `lgd_code`, `district_lgd_code`, `block_lgd_code`, `name` |
| `villages.csv` or `villages.json` | Revenue Villages | `lgd_code`, `district_lgd_code`, `subdistrict_lgd_code`, `gp_lgd_code`, `name`, `pincode` |
| `urban_local_bodies.csv` or `urban_local_bodies.json` | Urban Local Bodies / Municipalities | `lgd_code`, `district_lgd_code`, `name`, `ulb_type` |
| `wards.csv` or `wards.json` | Urban Wards / Zones | `lgd_code`, `ulb_lgd_code`, `name`, `ward_number`, `pincode` |
| `pincodes.csv` or `pincodes.json` | Department of Posts PIN Mappings | `pincode`, `state_name`, `district_name`, `office_name`, `taluka` |

---

### Executing the Data Import

Run the official management command from the backend folder:

```bash
# Standard Import (uses files in data/lgd/ or built-in official LGD master data)
python manage.py import_lgd_locations

# Dry Run Mode (Validates dataset syntax without modifying the database)
python manage.py import_lgd_locations --dry-run

# Custom Directory
python manage.py import_lgd_locations --dir=/path/to/custom/lgd_exports
```

### Safety Guarantees
- **No Table Reset:** Never truncates or resets existing database tables.
- **Idempotent:** Safe to run repeatedly; uses `lgd_code` uniqueness to avoid duplicates.
- **Foreign Key Integrity:** Preserves valid parent-child relationships across all administrative tiers.
- **Project Preservation:** Existing NGO project location records remain 100% intact.
