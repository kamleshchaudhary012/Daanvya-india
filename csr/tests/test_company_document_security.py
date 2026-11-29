"""
Phase 10 — Company Document Security Tests
==========================================
Verifies that company verification documents (Certificate of Incorporation, etc.)
are protected against unauthorized access, are not exposed via direct public media URLs,
and can only be accessed by the company owner and authorized administrators.
"""

import os
import tempfile
from decimal import Decimal
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from csr.models import CompanyProfile, CompanyVerificationStatus
from csr.serializers.company_serializers import CompanyProfileReadSerializer, CompanyProfileAdminSerializer
from csr.tests.helpers import make_user, make_company_profile
from users.models import User


class TestCompanyDocumentSecurity(APITestCase):

    def setUp(self):
        self.temp_media = tempfile.mkdtemp()
        self.override_media = override_settings(MEDIA_ROOT=self.temp_media)
        self.override_media.enable()

        self.company_user_a = make_user(email='comp_a@test.com', role=User.Role.COMPANY)
        self.company_a = make_company_profile(user=self.company_user_a, company_name='Alpha Corp')

        self.company_user_b = make_user(email='comp_b@test.com', role=User.Role.COMPANY)
        self.company_b = make_company_profile(user=self.company_user_b, company_name='Beta Corp', verification_document=None)

        self.admin_user = make_user(email='admin@daanvya.org', role=User.Role.ADMIN)
        self.donor_user = make_user(email='donor@test.com', role=User.Role.DONOR)
        self.ngo_user = make_user(email='ngo@test.com', role=User.Role.NGO)

        # Attach sample verification document to Company A
        self.sample_doc = SimpleUploadedFile(
            'Incorporation_Cert_Alpha.pdf',
            b'%PDF-1.4 sample incorporation certificate content',
            content_type='application/pdf',
        )
        self.company_a.verification_document = self.sample_doc
        self.company_a.save()

        self.owner_download_url = reverse('csr-company-verification-doc-download')
        self.admin_download_url = reverse('csr-admin-company-verification-doc-download', kwargs={'id': self.company_a.id})

    def tearDown(self):
        self.override_media.disable()

    def test_01_authorized_company_owner_can_download_own_document(self):
        """Company owner can securely download their own verification document."""
        self.client.force_authenticate(user=self.company_user_a)
        response = self.client.get(self.owner_download_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('Certificate_of_Incorporation.pdf', response['Content-Disposition'])

    def test_02_admin_can_download_company_verification_document(self):
        """Platform administrator can securely download any company's verification document."""
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get(self.admin_download_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('Certificate_of_Incorporation.pdf', response['Content-Disposition'])

    def test_03_another_company_cannot_download_document(self):
        """Company B cannot download Company A's verification document."""
        self.client.force_authenticate(user=self.company_user_b)
        # Attempting admin download route -> 403 Forbidden
        response = self.client.get(self.admin_download_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Calling owner route downloads Company B's document, NOT Company A's
        response2 = self.client.get(self.owner_download_url)
        # Company B has no document uploaded -> 404
        self.assertEqual(response2.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response2.data['detail'], 'Verification document not found.')

    def test_04_unauthenticated_request_is_rejected(self):
        """Unauthenticated requests are rejected with 401 Unauthorized."""
        response = self.client.get(self.owner_download_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        response_admin = self.client.get(self.admin_download_url)
        self.assertEqual(response_admin.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_05_unauthorized_donor_or_ngo_is_rejected(self):
        """Donor and NGO users are rejected with 403 Forbidden."""
        self.client.force_authenticate(user=self.donor_user)
        response = self.client.get(self.owner_download_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        response_admin = self.client.get(self.admin_download_url)
        self.assertEqual(response_admin.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.ngo_user)
        response = self.client.get(self.owner_download_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_06_serializer_does_not_expose_public_media_urls(self):
        """CompanyProfileReadSerializer and CompanyProfileAdminSerializer return protected API endpoints, never /media/ URLs."""
        # Authenticated as owner
        serializer = CompanyProfileReadSerializer(self.company_a, context={'request': type('Req', (), {'user': self.company_user_a})()})
        doc_url = serializer.data['verification_document_url']
        self.assertIsNotNone(doc_url)
        self.assertNotIn('/media/company_verification_docs/', doc_url)
        self.assertEqual(doc_url, '/api/v1/csr/profile/verification-document/download/')

        # Authenticated as admin
        admin_serializer = CompanyProfileAdminSerializer(self.company_a, context={'request': type('Req', (), {'user': self.admin_user})()})
        admin_doc_url = admin_serializer.data['verification_document_url']
        self.assertIsNotNone(admin_doc_url)
        self.assertNotIn('/media/company_verification_docs/', admin_doc_url)
        self.assertEqual(admin_doc_url, f'/api/v1/admin/csr/companies/{self.company_a.id}/verification-document/download/')

    def test_07_public_or_unauthenticated_serializer_hides_document_url(self):
        """Public or unauthenticated serializer calls return None for verification_document_url."""
        # Unauthenticated request context
        serializer = CompanyProfileReadSerializer(self.company_a, context={'request': type('Req', (), {'user': None})()})
        self.assertIsNone(serializer.data['verification_document_url'])

        # Context without request
        serializer_no_ctx = CompanyProfileReadSerializer(self.company_a, context={})
        self.assertIsNone(serializer_no_ctx.data['verification_document_url'])

        # Context with another company user
        serializer_other = CompanyProfileReadSerializer(self.company_a, context={'request': type('Req', (), {'user': self.company_user_b})()})
        self.assertIsNone(serializer_other.data['verification_document_url'])

    def test_08_missing_file_on_storage_returns_safe_404(self):
        """When document file is missing on storage, return safe 404 without leaking paths."""
        self.company_a.verification_document = 'company_verification_docs/non_existent.pdf'
        self.company_a.save()

        self.client.force_authenticate(user=self.company_user_a)
        response = self.client.get(self.owner_download_url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response.data['detail'], 'File not found on server.')

        self.client.force_authenticate(user=self.admin_user)
        response_admin = self.client.get(self.admin_download_url)
        self.assertEqual(response_admin.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response_admin.data['detail'], 'File not found on server.')
