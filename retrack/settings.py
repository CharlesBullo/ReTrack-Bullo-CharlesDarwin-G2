import os
from pathlib import Path

from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

def env_bool(name, default="False"):
    return os.environ.get(name, default).strip().lower() in {"1", "true", "yes", "on"}


DEBUG = env_bool("DJANGO_DEBUG")
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("Set DJANGO_SECRET_KEY in the deployment environment.")
    SECRET_KEY = "local-only-insecure-key-do-not-deploy"

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if host.strip()
]
render_hostname = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
if render_hostname and render_hostname not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(render_hostname)

CSRF_TRUSTED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]
if render_hostname:
    render_origin = f"https://{render_hostname}"
    if render_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(render_origin)

if not DEBUG:
    required_database_vars = ("DB_NAME", "DB_USER", "DB_PASSWORD", "DB_HOST")
    missing_database_vars = [name for name in required_database_vars if not os.environ.get(name)]
    if missing_database_vars:
        raise ImproperlyConfigured(
            "Set production database environment variables: " + ", ".join(missing_database_vars)
        )

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts.apps.AccountsConfig",
    "items",
    "organizations",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "retrack.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "retrack.wsgi.application"

# PostgreSQL / Supabase only. No SQLite.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("DB_NAME", "retrack"),
        "USER": os.environ.get("DB_USER", "postgres"),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "HOST": os.environ.get("DB_HOST", "localhost"),
        "PORT": os.environ.get("DB_PORT", "5432"),
        "OPTIONS": {"sslmode": os.environ.get("DB_SSLMODE", "prefer")},
        "DISABLE_SERVER_SIDE_CURSORS": True,
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Manila"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}
supabase_project_ref = os.environ.get("SUPABASE_PROJECT_REF", "").strip()
supabase_bucket = os.environ.get("SUPABASE_STORAGE_BUCKET", "").strip()
supabase_s3_key = os.environ.get("SUPABASE_S3_ACCESS_KEY", "")
supabase_s3_secret = os.environ.get("SUPABASE_S3_SECRET_KEY", "")
supabase_storage_values = (supabase_project_ref, supabase_bucket, supabase_s3_key, supabase_s3_secret)
if any(supabase_storage_values) and not all(supabase_storage_values):
    raise ImproperlyConfigured("Set all SUPABASE_* media storage environment variables together.")
if not DEBUG and not all(supabase_storage_values):
    raise ImproperlyConfigured("Configure Supabase Storage for durable production media uploads.")
if all(supabase_storage_values):
    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": supabase_bucket,
            "endpoint_url": f"https://{supabase_project_ref}.supabase.co/storage/v1/s3",
            "access_key": supabase_s3_key,
            "secret_key": supabase_s3_secret,
            "region_name": "us-east-1",
            "addressing_style": "path",
            "default_acl": None,
            "querystring_auth": True,
            "file_overwrite": False,
        },
    }
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

if os.environ.get("SUPABASE_S3_ENDPOINT"):
    _bucket = os.environ["SUPABASE_STORAGE_BUCKET"]
    _ref = os.environ["SUPABASE_PROJECT_REF"]
    STORAGES = {
        **globals().get("STORAGES", {}),
        "default": {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {
                "bucket_name": _bucket,
                "endpoint_url": os.environ["SUPABASE_S3_ENDPOINT"],
                "access_key": os.environ["SUPABASE_S3_ACCESS_KEY"],
                "secret_key": os.environ["SUPABASE_S3_SECRET_KEY"],
                "region_name": os.environ.get("SUPABASE_REGION", "ap-southeast-2"),
                "addressing_style": "path",
                "querystring_auth": False,
                "file_overwrite": False,
                "custom_domain": f"{_ref}.supabase.co/storage/v1/object/public/{_bucket}",
            },
        },
    }
    STORAGES.setdefault(
        "staticfiles", {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}
    )

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "accounts:dashboard"
LOGOUT_REDIRECT_URL = "accounts:login"

# Limitation: ReTrack serves one school/organization. Set to restrict sign-ups to its email domain.
RETRACK_EMAIL_DOMAIN = os.environ.get("RETRACK_EMAIL_DOMAIN", "").strip()

