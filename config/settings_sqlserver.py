"""Backend Django trên cơ sở dữ liệu SQL Server của Mộc Fashion."""

from os import environ

from .settings import (
    BASE_DIR,
    DEFAULT_AUTO_FIELD as DEFAULT_AUTO_FIELD,
    INSTALLED_APPS as BASE_APPS,
    LANGUAGE_CODE as LANGUAGE_CODE,
    MIDDLEWARE as BASE_MIDDLEWARE,
    STATIC_URL as STATIC_URL,
    STATICFILES_DIRS as STATICFILES_DIRS,
    TEMPLATES as TEMPLATES,
    TIME_ZONE as TIME_ZONE,
    USE_TZ as USE_TZ,
    WSGI_APPLICATION as WSGI_APPLICATION,
)

DEBUG = environ.get("MOC_DEBUG", "1") == "1"
SECRET_KEY = environ.get("MOC_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise RuntimeError("MOC_SECRET_KEY is required when MOC_DEBUG=0")
    import secrets

    # Giữ phiên và OTP ổn định khi runserver nạp lại mã nguồn.
    key_file = BASE_DIR / ".moc-local-secret"
    try:
        with key_file.open("x", encoding="ascii") as key:
            key.write(secrets.token_urlsafe(64))
    except FileExistsError:
        pass
    SECRET_KEY = key_file.read_text(encoding="ascii").strip()

ALLOWED_HOSTS = environ.get("MOC_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1],testserver").split(",")
if environ.get("MOC_TRUST_PROXY_HTTPS") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = environ.get("MOC_REQUIRE_HTTPS") == "1"
SECURE_HSTS_SECONDS = 3600 if SECURE_SSL_REDIRECT else 0
ROOT_URLCONF = "config.urls_sqlserver"
INSTALLED_APPS = [*BASE_APPS, "django.contrib.sessions", "banhang.apps.BanHangConfig"]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    *BASE_MIDDLEWARE,
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
if environ.get("MOC_TRUST_PROXY_CLIENT_IP") == "1":
    MIDDLEWARE.insert(0, "config.middleware.proxy_client_ip")
CSRF_FAILURE_VIEW = "banhang.api.http.csrf_failure"
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_AGE = 60 * 60 * 8
DATA_UPLOAD_MAX_MEMORY_SIZE = 128 * 1024
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
FILE_UPLOAD_PERMISSIONS = 0o644 if environ.get("MOC_SERVE_PUBLIC_MEDIA") == "1" else 0o600
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
STATIC_ROOT = BASE_DIR / "staticfiles"
EMAIL_HOST = environ.get("MOC_SMTP_HOST", "localhost")
EMAIL_PORT = int(environ.get("MOC_SMTP_PORT", "587"))
EMAIL_HOST_USER = environ.get("MOC_SMTP_USER", "")
EMAIL_HOST_PASSWORD = environ.get("MOC_SMTP_PASSWORD", "")
EMAIL_USE_TLS = environ.get("MOC_SMTP_TLS", "1") == "1"
EMAIL_BACKEND = environ.get(
    "MOC_EMAIL_BACKEND",
    "django.core.mail.backends.smtp.EmailBackend" if EMAIL_HOST_USER or not DEBUG
    else "django.core.mail.backends.console.EmailBackend",
)
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = environ.get("MOC_EMAIL_FROM") or EMAIL_HOST_USER or "noreply@moc-fashion.example"
MOC_SUPPORT_INBOX = environ.get("MOC_SUPPORT_INBOX", "")
MOC_DEMO_PAYMENTS = DEBUG and environ.get("MOC_DEMO_PAYMENTS", "1") == "1"
MOC_DEMO_PAYMENT_PROVIDERS = tuple(
    name.strip() for name in environ.get("MOC_DEMO_PAYMENT_PROVIDERS", "").split(",") if name.strip()
)
MOC_PAYMENT_HOLD_MINUTES = 30
MOC_REVIEW_EDIT_DAYS = 30
MOC_REVIEW_BLOCKED_TERMS = tuple(
    word.strip().casefold() for word in environ.get("MOC_REVIEW_BLOCKED_TERMS", "").split(",") if word.strip()
)
MOC_MOMO = {key: environ.get(f"MOC_MOMO_{key.upper()}", "") for key in (
    "partner_code", "access_key", "secret_key", "redirect_url", "ipn_url",
)}
MOC_PAYMENT_PUBLIC_ORIGIN = environ.get("MOC_PAYMENT_PUBLIC_ORIGIN", "").strip()
MOC_PAYMENT_LOCAL_DEMO_ORIGIN = environ.get("MOC_PAYMENT_LOCAL_DEMO_ORIGIN", "").strip()
MOC_PAYMENT_QUERY_ONLY = environ.get("MOC_PAYMENT_QUERY_ONLY") == "1"
MOC_VNPAY = {key: environ.get(f"MOC_VNPAY_{key.upper()}", "") for key in ("tmn_code", "hash_secret")}
MOC_VNPAY_QUERY_IP = environ.get("MOC_VNPAY_QUERY_IP", "127.0.0.1")
MOC_ZALOPAY = {key: environ.get(f"MOC_ZALOPAY_{key.upper()}", "") for key in ("app_id", "key1", "key2")}
MOC_SHOPEEPAY = {key: environ.get(f"MOC_SHOPEEPAY_{key.upper()}", "") for key in (
    "client_id", "secret_key", "merchant_ext_id", "store_ext_id",
)}

database_options = {"driver": environ.get("MOC_DB_DRIVER", "ODBC Driver 17 for SQL Server")}
if environ.get("MOC_DB_TRUST_SERVER_CERTIFICATE") == "1":
    database_options["extra_params"] = "TrustServerCertificate=yes"

DATABASES = {
    "default": {
        "ENGINE": "mssql",
        "NAME": environ.get("MOC_DB_NAME", "MocFashion_Nhom13"),
        "HOST": environ.get("MOC_DB_HOST", "localhost"),
        "PORT": environ.get("MOC_DB_PORT", ""),
        "USER": environ.get("MOC_DB_USER", ""),
        "PASSWORD": environ.get("MOC_DB_PASSWORD", ""),
        "OPTIONS": database_options,
    },
}

