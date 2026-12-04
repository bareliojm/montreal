"""Servidor para pruebas de navegador: base y archivos temporales obligatorios."""
from .settings import *
import os
from django.core.exceptions import ImproperlyConfigured

if not os.environ.get('MONTREAL_TEST_DATABASE') or not os.environ.get('MONTREAL_TEST_MEDIA'):
    raise ImproperlyConfigured('Las pruebas requieren rutas temporales explícitas.')
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': os.environ['MONTREAL_TEST_DATABASE']}}
MEDIA_ROOT = os.environ['MONTREAL_TEST_MEDIA']
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
DEBUG = True
ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver']
