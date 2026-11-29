from unittest.mock import patch, MagicMock
from django.test import TestCase, override_settings
from django.core.files.storage import default_storage, FileSystemStorage
from storages.backends.s3boto3 import S3Boto3Storage
from DaanProject.storage_backends import PrivateMediaStorage, PublicMediaStorage


class StorageConfigurationSecurityTests(TestCase):
    """
    Automated Test Suite for Phase 10:
    Private AWS S3 Storage Readiness, Pre-signed URL Security,
    Default ACL Enforcement, and Local FileSystem Fallback.
    """

    def test_default_storage_fallback_is_filesystem(self):
        """When USE_S3 is False/unset, default storage must fallback cleanly to FileSystemStorage."""
        self.assertIsInstance(default_storage, FileSystemStorage)

    def test_private_media_storage_security_attributes(self):
        """Verify that PrivateMediaStorage enforces strict data privacy invariants."""
        storage = PrivateMediaStorage()

        # 1. Bucket ACL must be strictly private (no public read)
        self.assertEqual(storage.default_acl, 'private')

        # 2. Must generate time-limited authenticated presigned query strings
        self.assertTrue(storage.querystring_auth)

        # 3. Expiry must be bounded (default 900 seconds / 15 minutes)
        self.assertEqual(storage.querystring_expire, 900)

        # 4. Custom domain (CloudFront/public CNAME) must be disabled to prevent direct access
        self.assertFalse(storage.custom_domain)

        # 5. Overwrite must be disabled to prevent collision data clobbering
        self.assertFalse(storage.file_overwrite)

        # 6. Location namespace must be media
        self.assertEqual(storage.location, 'media')

    def test_public_media_storage_attributes(self):
        """Verify PublicMediaStorage attributes for non-sensitive public assets."""
        storage = PublicMediaStorage()
        self.assertEqual(storage.default_acl, 'public-read')
        self.assertFalse(storage.querystring_auth)
        self.assertFalse(storage.file_overwrite)
        self.assertEqual(storage.location, 'public')

    @patch('DaanProject.storage_backends.S3Boto3Storage.url')
    def test_private_storage_url_generates_presigned_link(self, mock_s3_url):
        """PrivateMediaStorage.url delegates to boto3 with querystring authentication enabled."""
        mock_s3_url.return_value = 'https://daanvya-private.s3.amazonaws.com/media/ngo/doc.pdf?X-Amz-Expires=900&X-Amz-Signature=sig123'

        storage = PrivateMediaStorage()
        generated_url = storage.url('ngo/doc.pdf')

        self.assertIn('X-Amz-Expires=900', generated_url)
        self.assertIn('X-Amz-Signature=', generated_url)
        mock_s3_url.assert_called_once_with('ngo/doc.pdf')

    @override_settings(
        STORAGES={
            "default": {
                "BACKEND": "DaanProject.storage_backends.PrivateMediaStorage",
            },
            "staticfiles": {
                "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
            },
        }
    )
    def test_storages_setting_switches_to_private_s3(self):
        """When STORAGES['default'] is set to PrivateMediaStorage, storages['default'] uses it."""
        from django.core.files.storage import StorageHandler
        test_storages = StorageHandler()
        configured_backend = test_storages['default']
        self.assertIsInstance(configured_backend, PrivateMediaStorage)
        self.assertEqual(configured_backend.default_acl, 'private')
        self.assertTrue(configured_backend.querystring_auth)
