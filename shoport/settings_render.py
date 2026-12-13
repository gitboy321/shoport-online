"""Dedicated public portfolio settings. No production credentials in source."""
from .settings import *
import os
import dj_database_url
DEBUG = False
SECRET_KEY = os.environ['DJANGO_SECRET_KEY']
host = os.environ['RENDER_EXTERNAL_HOSTNAME']
ALLOWED_HOSTS = [host]
CSRF_TRUSTED_ORIGINS = ['https://' + host]
DATABASES = {'default': dj_database_url.parse(os.environ['DATABASE_URL'], conn_max_age=60, conn_health_checks=True)}
MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STORAGES = {'default': {'BACKEND': 'store.storage.CatalogStorage'},
            'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage'}}
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 3600
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = False
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_REFERRER_POLICY = 'same-origin'
EMAIL_BACKEND = 'django.core.mail.backends.dummy.EmailBackend'
ORDER_NOTIFICATION_EMAIL = ''
RAZORPAY_KEY_ID = os.getenv('RAZORPAY_KEY_ID', '')
RAZORPAY_KEY_SECRET = os.getenv('RAZORPAY_KEY_SECRET', '')
if not RAZORPAY_KEY_ID.startswith('rzp_test_'):
    RAZORPAY_KEY_ID = RAZORPAY_KEY_SECRET = ''
