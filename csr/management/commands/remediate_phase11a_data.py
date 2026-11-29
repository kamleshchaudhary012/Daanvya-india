"""
Management Command: remediate_phase11a_data
===========================================
Auditable, safe, transactional remediation tool for legacy test data identified
during the Phase 11A Master Data Integrity Audit on DAANVYA INDIA.

Supports:
- --dry-run: Simulates changes without committing to the database.
- --step: [all|companies|legal|bank|disbursements|orphans]

Author: Antigravity AI
Phase: Phase 11A Data Remediation
"""

import logging
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from csr.models import (
    CompanyProfile,
    CompanyVerificationStatus,
    CSRDisbursement,
)
from ngo.models import (
    NGOProfile,
    NGOLegalInfo,
    NGOBankInfo,
    NGOVerification,
)

User = get_user_model()
logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Safely remediates legacy test records to satisfy Phase 11A data integrity rules."

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help="Simulate the remediation process without persisting changes to the database.",
        )
        parser.add_argument(
            '--step',
            type=str,
            default='all',
            choices=['all', 'companies', 'legal', 'bank', 'disbursements', 'orphans'],
            help="Target a specific remediation step.",
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        step = options['step']

        self.stdout.write(self.style.NOTICE(f"=== Starting Phase 11A Data Remediation (dry_run={dry_run}, step={step}) ==="))

        with transaction.atomic():
            if step in ['all', 'companies']:
                self.remediate_companies()

            if step in ['all', 'legal']:
                self.remediate_ngo_legal_info()

            if step in ['all', 'bank']:
                self.remediate_ngo_bank_info()

            if step in ['all', 'disbursements']:
                self.remediate_disbursements()

            if step in ['all', 'orphans']:
                self.remediate_orphans()

            if dry_run:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING("\n[DRY RUN COMPLETE] All simulated mutations rolled back cleanly. No changes committed to the database."))
            else:
                self.stdout.write(self.style.SUCCESS("\n[COMMITTED] All remediation changes have been persisted successfully."))

    def remediate_companies(self):
        self.stdout.write("\n--- [Step 1: Remediating Corporate Profiles] ---")
        # Target duplicate Apex Technologies India Limited
        profiles = list(CompanyProfile.objects.filter(legal_name__iexact="Apex Technologies India Limited").order_by('created_at'))
        if len(profiles) > 1:
            primary = profiles[0]
            self.stdout.write(f"Primary Canonical Company: {primary.company_name} (ID: {primary.id})")
            for idx, secondary in enumerate(profiles[1:], start=2):
                old_name = secondary.legal_name
                secondary.legal_name = f"Apex Technologies India Limited (Test Seed {idx})"
                secondary.company_name = f"Apex Technologies (Test {idx})"
                secondary.cin_number = f"U72200MH2018PTC39999{idx}"
                secondary.pan_number = f"AAACA123{idx}C"
                secondary.save()
                self.stdout.write(self.style.SUCCESS(
                    f"Remediated duplicate company {secondary.id}: '{old_name}' -> '{secondary.legal_name}', CIN={secondary.cin_number}"
                ))
        else:
            self.stdout.write("No duplicate company profiles found.")

    def remediate_ngo_legal_info(self):
        self.stdout.write("\n--- [Step 2: Remediating NGO Statutory Identifiers] ---")
        # Find duplicate 12A numbers
        from collections import defaultdict
        twelve_a_map = defaultdict(list)
        for legal in NGOLegalInfo.objects.exclude(twelve_a_number="").order_by('id'):
            twelve_a_map[legal.twelve_a_number].append(legal)

        for num, records in twelve_a_map.items():
            if len(records) > 1:
                self.stdout.write(f"Found shared 12A number '{num}' across {len(records)} NGOs.")
                for idx, dup in enumerate(records[1:], start=1):
                    old_num = dup.twelve_a_number
                    dup.twelve_a_number = f"{old_num}-T{idx}"
                    if dup.eighty_g_number and dup.eighty_g_number == records[0].eighty_g_number:
                        dup.eighty_g_number = f"{dup.eighty_g_number}-T{idx}"
                    dup.save()
                    self.stdout.write(self.style.SUCCESS(
                        f"Re-keyed NGO {dup.ngo_id} 12A: '{old_num}' -> '{dup.twelve_a_number}'"
                    ))

    def remediate_ngo_bank_info(self):
        self.stdout.write("\n--- [Step 3: Remediating NGO Bank Accounts] ---")
        from collections import defaultdict
        account_map = defaultdict(list)
        for bank in NGOBankInfo.objects.exclude(account_number="").order_by('id'):
            key = (bank.account_number, bank.ifsc_code)
            account_map[key].append(bank)

        for (acc, ifsc), records in account_map.items():
            if len(records) > 1:
                self.stdout.write(f"Found shared bank account '{acc}' / '{ifsc}' across {len(records)} NGOs.")
                for idx, dup in enumerate(records[1:], start=1):
                    old_acc = dup.account_number
                    # Append or modify last digit to create a unique test account
                    prefix = old_acc[:-len(str(idx))] if len(old_acc) > 4 else old_acc
                    dup.account_number = f"{prefix}{idx:02d}"
                    dup.save()
                    self.stdout.write(self.style.SUCCESS(
                        f"Re-keyed NGO {dup.ngo_id} Bank Account: '{old_acc}' -> '{dup.account_number}'"
                    ))

    def remediate_disbursements(self):
        self.stdout.write("\n--- [Step 4: Remediating CSR Disbursements] ---")
        empty_utr_disbursements = CSRDisbursement.objects.filter(transfer_reference="").order_by('disbursement_date', 'id')
        count = empty_utr_disbursements.count()
        if count > 0:
            self.stdout.write(f"Found {count} disbursements with empty transfer_reference (UTR).")
            for d in empty_utr_disbursements:
                short_id = str(d.id).replace('-', '')[:8].upper()
                d.transfer_reference = f"LEGACY-UTR-{short_id}"
                d.save()
                self.stdout.write(self.style.SUCCESS(
                    f"Populated UTR for disbursement {d.id} (Amount: {d.amount}): -> '{d.transfer_reference}'"
                ))
        else:
            self.stdout.write("All disbursements possess non-empty transfer references.")

    def remediate_orphans(self):
        self.stdout.write("\n--- [Step 5: Remediating Orphaned User Accounts] ---")
        # 1. Company orphans
        company_users = User.objects.filter(role=User.Role.COMPANY).order_by('created_at')
        comp_orphans_repaired = 0
        for user in company_users:
            if not CompanyProfile.objects.filter(user=user).exists():
                user_prefix = user.email.split('@')[0].replace('.', ' ').replace('_', ' ').title()
                CompanyProfile.objects.create(
                    user=user,
                    company_name=f"{user_prefix} (Auto-Repaired)",
                    legal_name=f"{user_prefix} Private Limited",
                    verification_status=CompanyVerificationStatus.DRAFT,
                )
                comp_orphans_repaired += 1
                self.stdout.write(self.style.SUCCESS(f"Initialized draft CompanyProfile for user: {user.email}"))

        # 2. NGO orphans
        ngo_users = User.objects.filter(role=User.Role.NGO).order_by('created_at')
        ngo_orphans_repaired = 0
        for user in ngo_users:
            if not NGOProfile.objects.filter(user=user).exists():
                user_prefix = user.email.split('@')[0].replace('.', ' ').replace('_', ' ').title()
                org_name = f"{user_prefix} Foundation"
                profile = NGOProfile.objects.create(
                    user=user,
                    legal_name=org_name,
                    display_name=org_name,
                    category=NGOProfile.Category.OTHER,
                    description=f"Initial draft registration profile for {org_name}. Pending legal details.",
                    year_established=timezone.now().year,
                    official_email=user.email,
                    official_phone=getattr(user, 'phone', None) or '+919999999999',
                    status=NGOProfile.Status.DRAFT,
                    is_active=False,
                )
                NGOVerification.objects.get_or_create(ngo=profile)
                ngo_orphans_repaired += 1
                self.stdout.write(self.style.SUCCESS(f"Initialized draft NGOProfile for user: {user.email}"))

        self.stdout.write(f"Orphan remediation complete. Repaired: {comp_orphans_repaired} Companies, {ngo_orphans_repaired} NGOs.")
