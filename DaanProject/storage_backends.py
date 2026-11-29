import os
from django.conf import settings
from storages.backends.s3boto3 import S3Boto3Storage


class PrivateMediaStorage(S3Boto3Storage):
    """
    Secure Private Amazon S3 Storage Backend for sensitive documents.
    Used for:
    - NGO legal documents (PAN card, 80G/12A registration, FCRA certificates)
    - Company CSR statutory documents (Certificate of Incorporation, MCA registration)
    - Partnership MoUs and agreements
    - Milestone compliance evidence files
    - Section 80G tax receipt PDFs

    Security Controls:
    1. default_acl = 'private': Bucket object ACL is strictly private.
    2. querystring_auth = True: Always generates time-limited HMAC-signed presigned URLs.
    3. querystring_expire = 900: Presigned URLs expire after 15 minutes (configurable via AWS_QUERYSTRING_EXPIRE).
    4. custom_domain = False: Disables public CDN/CloudFront domains, preventing direct object access.
    5. file_overwrite = False: Prevents filename collision clobbering.
    6. location = 'media': Namespaces uploaded files inside the bucket under 'media/'.
    """
    default_acl = 'private'
    file_overwrite = False
    custom_domain = False
    querystring_auth = True
    querystring_expire = int(os.getenv('AWS_QUERYSTRING_EXPIRE', 900))
    location = os.getenv('AWS_LOCATION', 'media')


class PublicMediaStorage(S3Boto3Storage):
    """
    Amazon S3 Storage Backend for non-sensitive public media assets (e.g. campaign cover images, NGO logos).
    """
    default_acl = 'public-read'
    file_overwrite = False
    location = 'public'
    querystring_auth = False

