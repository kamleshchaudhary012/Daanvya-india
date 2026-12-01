import os
from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv

# ============================================================
# BASE CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env
load_dotenv(BASE_DIR / '.env')

# Custom User Model
AUTH_USER_MODEL = 'users.User'


# ============================================================
# SECRET KEY & DEBUG
# ============================================================

SECRET_KEY = os.getenv('SECRET_KEY')

DEBUG = os.getenv('DEBUG', 'False').strip().lower() in (
    'true', '1', 't'
)

if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = (
            'django-insecure-dev-fallback-key-for-local-testing-only'
        )
    else:
        from django.core.exceptions import ImproperlyConfigured
        raise ImproperlyConfigured(
            "SECRET_KEY environment variable is required in production."
        )


# ============================================================
# ALLOWED HOSTS - RENDER CONFIGURATION
# ============================================================

_env_allowed_hosts = [
    host.strip()
    for host in os.getenv('ALLOWED_HOSTS', '').split(',')
    if host.strip()
]

_default_allowed_hosts = [
    'daanvya-india.onrender.com',
    'localhost',
    '127.0.0.1',
    '0.0.0.0',
    'testserver',
]

ALLOWED_HOSTS = list(dict.fromkeys(
    _env_allowed_hosts + _default_allowed_hosts
))


# ============================================================
# APPLICATION DEFINITION
# ============================================================

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Foundation Third-Party Apps
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',

    # Local Apps
    'users',
    'ngo',
    'campaigns',
    'csr',
    'grievances',
    'analytics',
    'projects',
    'locations',

    # Additional Apps
    'django_extensions',
    'storages',
]


# ============================================================
# MIDDLEWARE
# ============================================================

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',

    # CORS Middleware - Must be before CommonMiddleware
    'corsheaders.middleware.CorsMiddleware',

    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


ROOT_URLCONF = 'DaanProject.urls'


# ============================================================
# TEMPLATES
# ============================================================

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]


WSGI_APPLICATION = 'DaanProject.wsgi.application'


# ============================================================
# DATABASE CONFIGURATION - POSTGRESQL
# ============================================================

DATABASES = {
    'default': {
        'ENGINE': os.getenv(
            'DB_ENGINE',
            'django.db.backends.postgresql'
        ),
        'NAME': os.getenv('DB_NAME', 'daangives_db'),
        'USER': os.getenv('DB_USER', 'daan_user'),
        'PASSWORD': os.getenv('DB_PASSWORD', 'daan_password_dev'),
        'HOST': os.getenv('DB_HOST', '127.0.0.1'),
        'PORT': os.getenv('DB_PORT', '5432'),
    }
}


# ============================================================
# PASSWORD VALIDATION
# ============================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': (
            'django.contrib.auth.password_validation.'
            'UserAttributeSimilarityValidator'
        ),
    },
    {
        'NAME': (
            'django.contrib.auth.password_validation.'
            'MinimumLengthValidator'
        ),
    },
    {
        'NAME': (
            'django.contrib.auth.password_validation.'
            'CommonPasswordValidator'
        ),
    },
    {
        'NAME': (
            'django.contrib.auth.password_validation.'
            'NumericPasswordValidator'
        ),
    },
]


# ============================================================
# INTERNATIONALIZATION
# ============================================================

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# ============================================================
# STATIC FILES
# ============================================================

STATIC_URL = 'static/'

STATIC_ROOT = BASE_DIR / 'staticfiles'


# ============================================================
# MEDIA FILES
# ============================================================

MEDIA_URL = '/media/'

MEDIA_ROOT = BASE_DIR / 'media'


# ============================================================
# AWS S3 & STORAGE CONFIGURATION
# ============================================================

USE_S3 = os.getenv(
    'USE_S3', 'False'
).strip().lower() in ('true', '1', 'yes')


if USE_S3:

    AWS_ACCESS_KEY_ID = os.getenv(
        'AWS_ACCESS_KEY_ID', ''
    )

    AWS_SECRET_ACCESS_KEY = os.getenv(
        'AWS_SECRET_ACCESS_KEY', ''
    )

    AWS_STORAGE_BUCKET_NAME = os.getenv(
        'AWS_STORAGE_BUCKET_NAME', ''
    )

    AWS_S3_REGION_NAME = os.getenv(
        'AWS_S3_REGION_NAME', 'ap-south-1'
    )

    AWS_S3_SIGNATURE_VERSION = 's3v4'

    AWS_DEFAULT_ACL = 'private'

    AWS_QUERYSTRING_AUTH = True

    AWS_QUERYSTRING_EXPIRE = int(
        os.getenv('AWS_QUERYSTRING_EXPIRE', 900)
    )

    AWS_S3_FILE_OVERWRITE = False

    STORAGES = {
        "default": {
            "BACKEND": "DaanProject.storage_backends.PrivateMediaStorage",
        },
        "staticfiles": {
            "BACKEND": (
                "django.contrib.staticfiles.storage.StaticFilesStorage"
            ),
        },
    }

else:

    STORAGES = {
        "default": {
            "BACKEND": (
                "django.core.files.storage.FileSystemStorage"
            ),
        },
        "staticfiles": {
            "BACKEND": (
                "django.contrib.staticfiles.storage.StaticFilesStorage"
            ),
        },
    }


# ============================================================
# CORS CONFIGURATION - FRONTEND / BACKEND CONNECTION
# ============================================================

# Frontend Render URL + local development URLs
DEFAULT_CORS_ORIGINS = [
    'https://daanvya-india-frontend.onrender.com',
    'http://localhost:5173',
    'http://127.0.0.1:5173',
]

_env_cors_origins = [
    origin.strip().rstrip('/')
    for origin in os.getenv(
        'CORS_ALLOWED_ORIGINS', ''
    ).split(',')
    if origin.strip()
]

CORS_ALLOWED_ORIGINS = list(dict.fromkeys(
    DEFAULT_CORS_ORIGINS + _env_cors_origins
))

# Allow credentials when required
CORS_ALLOW_CREDENTIALS = True

# Preserve Django's default safe CORS behavior.
CORS_ALLOW_ALL_ORIGINS = False


# ============================================================
# CSRF CONFIGURATION
# ============================================================

DEFAULT_CSRF_ORIGINS = [
    'https://daanvya-india-frontend.onrender.com',
    'https://daanvya-india.onrender.com',
    'http://localhost:5173',
    'http://127.0.0.1:5173',
]

_env_csrf_origins = [
    origin.strip().rstrip('/')
    for origin in os.getenv(
        'CSRF_TRUSTED_ORIGINS', ''
    ).split(',')
    if origin.strip()
]

CSRF_TRUSTED_ORIGINS = list(dict.fromkeys(
    DEFAULT_CSRF_ORIGINS + _env_csrf_origins
))


# ============================================================
# DJANGO REST FRAMEWORK CONFIGURATION
# ============================================================

REST_FRAMEWORK = {

    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],

    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],

    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],

    'DEFAULT_THROTTLE_RATES': {
        'anon': os.getenv(
            'THROTTLE_ANON_RATE', '200/minute'
        ),

        'user': os.getenv(
            'THROTTLE_USER_RATE', '1000/minute'
        ),

        'login': os.getenv(
            'THROTTLE_LOGIN_RATE', '10/minute'
        ),

        'register': os.getenv(
            'THROTTLE_REGISTER_RATE', '10/minute'
        ),

        'password_reset': os.getenv(
            'THROTTLE_PASSWORD_RESET_RATE', '5/minute'
        ),

        'sensitive_action': os.getenv(
            'THROTTLE_SENSITIVE_RATE', '30/minute'
        ),
    },
}


# ============================================================
# SIMPLE JWT CONFIGURATION
# ============================================================

SIMPLE_JWT = {

    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),

    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),

    'ROTATE_REFRESH_TOKENS': True,

    'BLACKLIST_AFTER_ROTATION': False,

    'AUTH_HEADER_TYPES': ('Bearer',),

    'USER_ID_FIELD': 'id',

    'USER_ID_CLAIM': 'user_id',
}


# ============================================================
# LOGGING CONFIGURATION
# ============================================================

LOGGING = {

    'version': 1,

    'disable_existing_loggers': False,

    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
    },

    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },

    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },

    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}


# ============================================================
# EMAIL CONFIGURATION
# ============================================================

EMAIL_BACKEND = os.getenv(
    'EMAIL_BACKEND',
    'django.core.mail.backends.console.EmailBackend'
)

EMAIL_HOST = os.getenv('EMAIL_HOST', 'localhost')

EMAIL_PORT = int(os.getenv('EMAIL_PORT', '25'))

EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')

EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')

EMAIL_USE_TLS = os.getenv(
    'EMAIL_USE_TLS', 'False'
).lower() in ('true', '1', 't')

EMAIL_USE_SSL = os.getenv(
    'EMAIL_USE_SSL', 'False'
).lower() in ('true', '1', 't')

EMAIL_TIMEOUT = int(os.getenv('EMAIL_TIMEOUT', '10'))

DEFAULT_FROM_EMAIL = os.getenv(
    'DEFAULT_FROM_EMAIL',
    'DAANVYA INDIA <noreply@daanvya.org>'
)


# ============================================================
# CELERY TASK QUEUE CONFIGURATION
# ============================================================

CELERY_BROKER_URL = os.getenv(
    'CELERY_BROKER_URL',
    'redis://localhost:6379/0'
)

CELERY_RESULT_BACKEND = os.getenv(
    'CELERY_RESULT_BACKEND',
    'redis://localhost:6379/0'
)

CELERY_ACCEPT_CONTENT = ['json']

CELERY_TASK_SERIALIZER = 'json'

CELERY_RESULT_SERIALIZER = 'json'

CELERY_TIMEZONE = TIME_ZONE

CELERY_ENABLE_UTC = True

CELERY_TASK_ALWAYS_EAGER = os.getenv(
    'CELERY_TASK_ALWAYS_EAGER', 'True'
).lower() in ('true', '1', 't')

CELERY_TASK_EAGER_PROPAGATES = True


# ============================================================
# RAZORPAY PAYMENT GATEWAY SETTINGS
# ============================================================

RAZORPAY_KEY_ID = os.getenv(
    'RAZORPAY_KEY_ID',
    'rzp_test_placeholder_key_id'
)

RAZORPAY_KEY_SECRET = os.getenv(
    'RAZORPAY_KEY_SECRET',
    'placeholder_secret_key_12345'
)

RAZORPAY_WEBHOOK_SECRET = os.getenv(
    'RAZORPAY_WEBHOOK_SECRET',
    'placeholder_webhook_secret_12345'
)


# ============================================================
# PRODUCTION SECURITY HEADERS & COOKIE SETTINGS
# ============================================================

SECURE_SSL_REDIRECT = os.getenv(
    'SECURE_SSL_REDIRECT', 'False'
).lower() in ('true', '1', 't')

SESSION_COOKIE_SECURE = os.getenv(
    'SESSION_COOKIE_SECURE', 'False'
).lower() in ('true', '1', 't')

CSRF_COOKIE_SECURE = os.getenv(
    'CSRF_COOKIE_SECURE', 'False'
).lower() in ('true', '1', 't')

SECURE_CONTENT_TYPE_NOSNIFF = True

SECURE_BROWSER_XSS_FILTER = True

X_FRAME_OPTIONS = 'DENY'

SECURE_REFERRER_POLICY = os.getenv(
    'SECURE_REFERRER_POLICY', 'same-origin'
)


_hsts_seconds = int(
    os.getenv('SECURE_HSTS_SECONDS', '0')
)

if _hsts_seconds > 0:

    SECURE_HSTS_SECONDS = _hsts_seconds

    SECURE_HSTS_INCLUDE_SUBDOMAINS = os.getenv(
        'SECURE_HSTS_INCLUDE_SUBDOMAINS', 'False'
    ).lower() in ('true', '1', 't')

    SECURE_HSTS_PRELOAD = os.getenv(
        'SECURE_HSTS_PRELOAD', 'False'
    ).lower() in ('true', '1', 't')


# ============================================================
# DEFAULT PRIMARY KEY
# ============================================================

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'



# """
# Django settings for DaanProject project.

# Generated by 'django-admin startproject' using Django 6.1.

# For more information on this file, see
# https://docs.djangoproject.com/en/6.1/topics/settings/

# For the full list of settings and their values, see
# https://docs.djangoproject.com/en/6.1/ref/settings/
# """

# import os
# from pathlib import Path
# from datetime import timedelta
# from dotenv import load_dotenv

# # Build paths inside the project like this: BASE_DIR / 'subdir'.
# BASE_DIR = Path(__file__).resolve().parent.parent

# # Load environment variables from .env file
# load_dotenv(BASE_DIR / '.env')

# # Custom User Model
# AUTH_USER_MODEL = 'users.User'

# # Quick-start development settings - unsuitable for production
# # See https://docs.djangoproject.com/en/6.1/howto/deployment/checklist/

# # SECURITY WARNING: keep the secret key used in production secret!
# SECRET_KEY = os.getenv('SECRET_KEY')

# # SECURITY WARNING: don't run with debug turned on in production!
# DEBUG = os.getenv('DEBUG', 'False').lower() in ('true', '1', 't')

# if not SECRET_KEY:
#     if DEBUG:
#         SECRET_KEY = 'django-insecure-dev-fallback-key-for-local-testing-only'
#     else:
#         from django.core.exceptions import ImproperlyConfigured
#         raise ImproperlyConfigured("SECRET_KEY environment variable is required in production.")

# _env_allowed_hosts = [host.strip() for host in os.getenv('ALLOWED_HOSTS', '').split(',') if host.strip()]
# if DEBUG:
#     ALLOWED_HOSTS = list(dict.fromkeys(_env_allowed_hosts + ['testserver', 'localhost', '127.0.0.1', '0.0.0.0']))
# else:
#     # In production, require explicit configured hosts; keep testserver for automated testing
#     ALLOWED_HOSTS = list(dict.fromkeys(_env_allowed_hosts + ['testserver'])) if _env_allowed_hosts else ['localhost', '127.0.0.1', 'testserver']



# # Application definition

# INSTALLED_APPS = [
#     'django.contrib.admin',
#     'django.contrib.auth',
#     'django.contrib.contenttypes',
#     'django.contrib.sessions',
#     'django.contrib.messages',
#     'django.contrib.staticfiles',
#     # Foundation Third-Party Apps
#     'rest_framework',
#     'rest_framework_simplejwt',
#     'corsheaders',
#     # Local Apps
#     'users',
#     'ngo',
#     'campaigns',
#     'csr',
#     'grievances',
#     'analytics',
#     'projects',
#     'locations',

#     #all url check
#    'django_extensions',
#    'storages',

# ]

# MIDDLEWARE = [
#     'django.middleware.security.SecurityMiddleware',
#     'django.contrib.sessions.middleware.SessionMiddleware',
#     'corsheaders.middleware.CorsMiddleware',
#     'django.middleware.common.CommonMiddleware',
#     'django.middleware.csrf.CsrfViewMiddleware',
#     'django.contrib.auth.middleware.AuthenticationMiddleware',
#     'django.contrib.messages.middleware.MessageMiddleware',
#     'django.middleware.clickjacking.XFrameOptionsMiddleware',
# ]

# ROOT_URLCONF = 'DaanProject.urls'

# TEMPLATES = [
#     {
#         'BACKEND': 'django.template.backends.django.DjangoTemplates',
#         'DIRS': [],
#         'APP_DIRS': True,
#         'OPTIONS': {
#             'context_processors': [
#                 'django.template.context_processors.request',
#                 'django.contrib.auth.context_processors.auth',
#                 'django.contrib.messages.context_processors.messages',
#             ],
#         },
#     },
# ]

# WSGI_APPLICATION = 'DaanProject.wsgi.application'


# # Database
# # https://docs.djangoproject.com/en/6.1/ref/settings/#databases

# DATABASES = {
#     'default': {
#         'ENGINE': os.getenv('DB_ENGINE', 'django.db.backends.postgresql'),
#         'NAME': os.getenv('DB_NAME', 'daangives_db'),
#         'USER': os.getenv('DB_USER', 'daan_user'),
#         'PASSWORD': os.getenv('DB_PASSWORD', 'daan_password_dev'),
#         'HOST': os.getenv('DB_HOST', '127.0.0.1'),
#         'PORT': os.getenv('DB_PORT', '5432'),
#     }
# }


# # Password validation
# # https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

# AUTH_PASSWORD_VALIDATORS = [
#     {
#         'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
#     },
#     {
#         'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
#     },
#     {
#         'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
#     },
#     {
#         'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
#     },
# ]


# # Internationalization
# # https://docs.djangoproject.com/en/6.1/topics/i18n/

# LANGUAGE_CODE = 'en-us'

# TIME_ZONE = 'UTC'

# USE_I18N = True

# USE_TZ = True


# # Static files (CSS, JavaScript, Images)
# # https://docs.djangoproject.com/en/6.1/howto/static-files/

# STATIC_URL = 'static/'
# STATIC_ROOT = BASE_DIR / 'staticfiles'

# # Media files (User uploads)
# MEDIA_URL = '/media/'
# MEDIA_ROOT = BASE_DIR / 'media'

# # AWS S3 & Storage Configuration (Phase 10)
# USE_S3 = os.getenv('USE_S3', 'False').strip().lower() in ('true', '1', 'yes')

# if USE_S3:
#     AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID', '')
#     AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY', '')
#     AWS_STORAGE_BUCKET_NAME = os.getenv('AWS_STORAGE_BUCKET_NAME', '')
#     AWS_S3_REGION_NAME = os.getenv('AWS_S3_REGION_NAME', 'ap-south-1')
#     AWS_S3_SIGNATURE_VERSION = 's3v4'
#     AWS_DEFAULT_ACL = 'private'
#     AWS_QUERYSTRING_AUTH = True
#     AWS_QUERYSTRING_EXPIRE = int(os.getenv('AWS_QUERYSTRING_EXPIRE', 900))
#     AWS_S3_FILE_OVERWRITE = False

#     STORAGES = {
#         "default": {
#             "BACKEND": "DaanProject.storage_backends.PrivateMediaStorage",
#         },
#         "staticfiles": {
#             "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
#         },
#     }
# else:
#     STORAGES = {
#         "default": {
#             "BACKEND": "django.core.files.storage.FileSystemStorage",
#         },
#         "staticfiles": {
#             "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
#         },
#     }


# # CORS & CSRF Configuration
# CORS_ALLOWED_ORIGINS = [
#     origin.strip() for origin in os.getenv('CORS_ALLOWED_ORIGINS', 'http://localhost:5173').split(',') if origin.strip()
# ]
# CORS_ALLOW_CREDENTIALS = True

# CSRF_TRUSTED_ORIGINS = [
#     origin.strip() for origin in os.getenv('CSRF_TRUSTED_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173').split(',') if origin.strip()
# ]


# # REST Framework Configuration
# REST_FRAMEWORK = {
#     'DEFAULT_AUTHENTICATION_CLASSES': [
#         'rest_framework_simplejwt.authentication.JWTAuthentication',
#         'rest_framework.authentication.SessionAuthentication',
#     ],
#     'DEFAULT_PERMISSION_CLASSES': [
#         'rest_framework.permissions.IsAuthenticated',
#     ],
#     'DEFAULT_THROTTLE_CLASSES': [
#         'rest_framework.throttling.AnonRateThrottle',
#         'rest_framework.throttling.UserRateThrottle',
#     ],
#     'DEFAULT_THROTTLE_RATES': {
#         'anon': os.getenv('THROTTLE_ANON_RATE', '200/minute'),
#         'user': os.getenv('THROTTLE_USER_RATE', '1000/minute'),
#         'login': os.getenv('THROTTLE_LOGIN_RATE', '10/minute'),
#         'register': os.getenv('THROTTLE_REGISTER_RATE', '10/minute'),
#         'password_reset': os.getenv('THROTTLE_PASSWORD_RESET_RATE', '5/minute'),
#         'sensitive_action': os.getenv('THROTTLE_SENSITIVE_RATE', '30/minute'),
#     },
# }

# # SimpleJWT Configuration
# SIMPLE_JWT = {
#     'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
#     'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
#     'ROTATE_REFRESH_TOKENS': True,
#     'BLACKLIST_AFTER_ROTATION': False,
#     'AUTH_HEADER_TYPES': ('Bearer',),
#     'USER_ID_FIELD': 'id',
#     'USER_ID_CLAIM': 'user_id',
# }


# # Development Logging Configuration
# LOGGING = {
#     'version': 1,
#     'disable_existing_loggers': False,
#     'formatters': {
#         'verbose': {
#             'format': '{levelname} {asctime} {module} {message}',
#             'style': '{',
#         },
#     },
#     'handlers': {
#         'console': {
#             'class': 'logging.StreamHandler',
#             'formatter': 'verbose',
#         },
#     },
#     'root': {
#         'handlers': ['console'],
#         'level': 'INFO',
#     },
#     'loggers': {
#         'django': {
#             'handlers': ['console'],
#             'level': 'INFO',
#             'propagate': False,
#         },
#     },
# }


# # Email Configuration
# # Development: prints emails to console (default).
# # Production: set EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
# # and configure EMAIL_HOST, EMAIL_PORT, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD via .env
# EMAIL_BACKEND = os.getenv(
#     'EMAIL_BACKEND',
#     'django.core.mail.backends.console.EmailBackend'
# )
# EMAIL_HOST = os.getenv('EMAIL_HOST', 'localhost')
# EMAIL_PORT = int(os.getenv('EMAIL_PORT', '25'))
# EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
# EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')
# EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS', 'False').lower() in ('true', '1', 't')
# EMAIL_USE_SSL = os.getenv('EMAIL_USE_SSL', 'False').lower() in ('true', '1', 't')
# EMAIL_TIMEOUT = int(os.getenv('EMAIL_TIMEOUT', '10'))
# DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'DAANVYA INDIA <noreply@daanvya.org>')

# # Celery Task Queue Configuration — Phase 10
# CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0')
# CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')
# CELERY_ACCEPT_CONTENT = ['json']
# CELERY_TASK_SERIALIZER = 'json'
# CELERY_RESULT_SERIALIZER = 'json'
# CELERY_TIMEZONE = TIME_ZONE
# CELERY_ENABLE_UTC = True
# # Safe development fallback:
# # When CELERY_TASK_ALWAYS_EAGER is True, tasks execute locally and synchronously without needing Redis.
# # In production with Redis running, set CELERY_TASK_ALWAYS_EAGER=False.
# CELERY_TASK_ALWAYS_EAGER = os.getenv('CELERY_TASK_ALWAYS_EAGER', 'True').lower() in ('true', '1', 't')
# CELERY_TASK_EAGER_PROPAGATES = True

# # ==============================================================================
# # RAZORPAY PAYMENT GATEWAY SETTINGS (Phase 4.2)
# # ==============================================================================
# RAZORPAY_KEY_ID = os.getenv('RAZORPAY_KEY_ID', 'rzp_test_placeholder_key_id')
# RAZORPAY_KEY_SECRET = os.getenv('RAZORPAY_KEY_SECRET', 'placeholder_secret_key_12345')
# RAZORPAY_WEBHOOK_SECRET = os.getenv('RAZORPAY_WEBHOOK_SECRET', 'placeholder_webhook_secret_12345')

# # ==============================================================================
# # PRODUCTION SECURITY HEADERS & COOKIE SETTINGS (Environment Controlled)
# # ==============================================================================
# SECURE_SSL_REDIRECT = os.getenv('SECURE_SSL_REDIRECT', 'False').lower() in ('true', '1', 't')
# SESSION_COOKIE_SECURE = os.getenv('SESSION_COOKIE_SECURE', 'False').lower() in ('true', '1', 't')
# CSRF_COOKIE_SECURE = os.getenv('CSRF_COOKIE_SECURE', 'False').lower() in ('true', '1', 't')
# SECURE_CONTENT_TYPE_NOSNIFF = True
# SECURE_BROWSER_XSS_FILTER = True
# X_FRAME_OPTIONS = 'DENY'
# SECURE_REFERRER_POLICY = os.getenv('SECURE_REFERRER_POLICY', 'same-origin')

# _hsts_seconds = int(os.getenv('SECURE_HSTS_SECONDS', '0'))
# if _hsts_seconds > 0:
#     SECURE_HSTS_SECONDS = _hsts_seconds
#     SECURE_HSTS_INCLUDE_SUBDOMAINS = os.getenv('SECURE_HSTS_INCLUDE_SUBDOMAINS', 'False').lower() in ('true', '1', 't')
#     SECURE_HSTS_PRELOAD = os.getenv('SECURE_HSTS_PRELOAD', 'False').lower() in ('true', '1', 't')
