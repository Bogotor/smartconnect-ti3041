import os
from pathlib import Path
from datetime import timedelta
BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.getenv('DJANGO_DEBUG', '1') == '1'
LOCAL_DEMO = DEBUG
SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', 'local-academic-only-smartconnect-change-before-deployment-2026' if DEBUG else '')
if not SECRET_KEY:
    from django.core.exceptions import ImproperlyConfigured
    raise ImproperlyConfigured('DJANGO_SECRET_KEY es obligatoria con DEBUG=False.')
ALLOWED_HOSTS = os.getenv('DJANGO_ALLOWED_HOSTS', '127.0.0.1,localhost,testserver').split(',')
CSRF_TRUSTED_ORIGINS = [x for x in os.getenv('DJANGO_CSRF_TRUSTED_ORIGINS', '').split(',') if x]
PROJECT_AUTHORS = [x.strip() for x in os.getenv('PROJECT_AUTHORS', 'Claudio Tomás Romo Pizarro,Harold Concha').split(',') if x.strip()]
SIMULAR_CERCANIA = os.getenv('SIMULAR_CERCANIA', '1') == '1'
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
if os.getenv('DJANGO_TRUST_PROXY', '0') == '1':
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = os.getenv('DJANGO_SSL_REDIRECT', '0') == '1'
INSTALLED_APPS = ['django.contrib.admin', 'django.contrib.auth', 'django.contrib.contenttypes',
                  'django.contrib.sessions', 'django.contrib.messages', 'django.contrib.staticfiles',
                  'rest_framework', 'core']
MIDDLEWARE = ['django.middleware.security.SecurityMiddleware', 'whitenoise.middleware.WhiteNoiseMiddleware', 'django.contrib.sessions.middleware.SessionMiddleware',
              'django.middleware.common.CommonMiddleware', 'django.middleware.csrf.CsrfViewMiddleware',
              'django.contrib.auth.middleware.AuthenticationMiddleware', 'django.contrib.messages.middleware.MessageMiddleware',
              'django.middleware.clickjacking.XFrameOptionsMiddleware']
ROOT_URLCONF = 'config.urls'
TEMPLATES = [{'BACKEND': 'django.template.backends.django.DjangoTemplates', 'DIRS': [], 'APP_DIRS': True,
              'OPTIONS': {'context_processors': ['django.template.context_processors.request',
              'django.contrib.auth.context_processors.auth', 'django.contrib.messages.context_processors.messages']}}]
WSGI_APPLICATION = 'config.wsgi.application'
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': os.getenv('SMARTCONNECT_DB', str(BASE_DIR / 'db.sqlite3')),
                         'OPTIONS': {'timeout': 20}}}
AUTH_PASSWORD_VALIDATORS = [{'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'}]
LANGUAGE_CODE = 'es-cl'
TIME_ZONE = 'America/Santiago'
USE_I18N = True
USE_TZ = True
STATIC_URL = 'static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ['rest_framework_simplejwt.authentication.JWTAuthentication'],
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
    'EXCEPTION_HANDLER': 'core.exceptions.handler',
}
SIMPLE_JWT = {'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15), 'REFRESH_TOKEN_LIFETIME': timedelta(days=1)}

STATIC_ROOT = BASE_DIR / 'staticfiles'
CACHES = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache' if DEBUG else 'django.core.cache.backends.db.DatabaseCache',
                      'LOCATION': 'smartconnect-cache' if DEBUG else 'smartconnect_cache'}}
REST_FRAMEWORK.update({
    'DEFAULT_PAGINATION_CLASS': 'core.api_support.Pagination', 'PAGE_SIZE': 10,
    'DEFAULT_FILTER_BACKENDS': ['core.api_support.StableOrdering'],
    'DEFAULT_THROTTLE_RATES': {'qr_publico': os.getenv('QR_RATE', '60/min')},
})
# PostgreSQL opcional; SQLite en volumen persistente para la demostración de una instancia.
if os.getenv('DATABASE_URL'):
    from urllib.parse import urlparse, unquote, parse_qs
    db = urlparse(os.environ['DATABASE_URL'])
    if db.scheme not in ['postgres', 'postgresql']:
        raise ValueError('DATABASE_URL debe ser PostgreSQL.')
    DATABASES['default'] = {'ENGINE': 'django.db.backends.postgresql', 'NAME': db.path.lstrip('/'),
        'USER': unquote(db.username or ''), 'PASSWORD': unquote(db.password or ''),
        'HOST': db.hostname, 'PORT': db.port or 5432,
        'OPTIONS': {'sslmode': parse_qs(db.query).get('sslmode', ['require'])[0]}}
