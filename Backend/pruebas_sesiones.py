"""Verifica cierre y revocación de sesión en una base SQLite en memoria."""
import os
import json
from uuid import uuid4
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Backend.settings')
from django.conf import settings
settings.DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}
import django
django.setup()
from django.apps import apps
from django.core import signing
from django.test import RequestFactory
from django.db import connection
from django.utils import timezone
from django.urls import resolve
from bibliotecaapp.models import Roles, Usuarios, Alumnos
from bibliotecaapp.sesiones import sesion_actual, cerrar_sesion
from bibliotecaapp.panel_alumno import mis_cursos, inscribirme
from bibliotecaapp.gestion import catalogo

with connection.schema_editor() as editor:
    for modelo in apps.get_app_config('bibliotecaapp').get_models():
        editor.create_model(modelo)

rol = Roles.objects.create(nombre_rol='Alumno', estado=1)
usuario = Usuarios.objects.create(id_rol=rol, nombre_usuario='Prueba', email='prueba@example.com',
    password_hash='prueba', fecha_creacion=timezone.now(), estado=1)
Alumnos.objects.create(id_usuario=usuario, matricula='TEST', nombre='Prueba', apellido_paterno='',
    fecha_registro=timezone.now(), estado=1)
identidad = {'id_usuario': usuario.pk, 'sesion': uuid4().hex}
panel = signing.dumps(identidad, salt='panel-roles')
alumno = signing.dumps(identidad, salt='panel-alumno')
factory = RequestFactory()
def request(token=None, metodo='get', cuerpo=None):
    kwargs = {'HTTP_AUTHORIZATION': 'Bearer '+token} if token else {}
    if metodo == 'get':
        return factory.get('/', **kwargs)
    return factory.post('/', data=json.dumps(cuerpo or {}), content_type='application/json', **kwargs)

assert sesion_actual(request()).status_code == 401
assert sesion_actual(request(panel)).status_code == 200
assert catalogo(request(panel)).status_code == 403
assert mis_cursos(request(alumno)).status_code == 200
for path in ['/api/alumnos/', '/api/usuarios/', '/api/pagos/', '/api/inscripciones/crear/']:
    vista = resolve(path).func
    assert vista(request()).status_code == 401, path
    assert vista(request(panel)).status_code == 403, path

# El cierre invalida ambos tokens aunque el cliente no envíe el token de alumno.
assert cerrar_sesion(request(panel, 'post')).status_code == 200
assert sesion_actual(request(panel)).status_code == 401
assert mis_cursos(request(alumno)).status_code == 401
assert inscribirme(request(alumno, 'post', {'id_curso': 1})).status_code == 401
assert cerrar_sesion(request(panel, 'post')).status_code == 200
# Una sesión nueva no hereda la revocación de la anterior.
nueva = signing.dumps({'id_usuario': usuario.pk, 'sesion': uuid4().hex}, salt='panel-roles')
assert sesion_actual(request(nueva)).status_code == 200
usuario.estado = 0
usuario.save()
assert sesion_actual(request(nueva)).status_code == 403
print('OK: sesión, permisos, consultas antiguas, cierre, revocación de ambos tokens y cuenta desactivada.')
