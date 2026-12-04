"""Inscripción sin grupo y confirmación administrativa: SQLite aislado."""
import os
import json
from datetime import date

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Backend.settings')
from django.conf import settings
settings.DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}
import django
django.setup()

from django.apps import apps
from django.core import signing
from django.db import connection
from django.test import RequestFactory
from django.utils import timezone
from bibliotecaapp import models as m
from bibliotecaapp.panel_alumno import inscribirme, mis_cursos
from bibliotecaapp.gestion import catalogo, guardar

with connection.schema_editor() as editor:
    for modelo in apps.get_app_config('bibliotecaapp').get_models():
        editor.create_model(modelo)

factory = RequestFactory()
def cuenta(nombre, rol):
    role, _ = m.Roles.objects.get_or_create(nombre_rol=rol, defaults={'estado': 1})
    return m.Usuarios.objects.create(nombre_usuario=nombre, email=nombre+'@example.com',
        id_rol=role, password_hash='prueba', estado=1, fecha_creacion=timezone.now())

usuario = cuenta('alumna', 'Alumno')
otro = cuenta('otro', 'Alumno')
admin = cuenta('admin', 'Administrador')
alumno = m.Alumnos.objects.create(id_usuario=usuario, nombre='Ana', apellido_paterno='Prueba',
    matricula='TEST-1', fecha_registro=timezone.now(), estado=1)
m.Alumnos.objects.create(id_usuario=otro, nombre='Otro', apellido_paterno='Prueba',
    matricula='TEST-2', fecha_registro=timezone.now(), estado=1)
curso = m.Cursos.objects.create(nombre_curso='Inglés', costo=1200, estado=1)
inactivo = m.Cursos.objects.create(nombre_curso='Anterior', estado=0)
m.OfertaCurso.objects.create(curso=curso, clave='ingles', publico='General', horarios=[
    {'dias': 'Martes y jueves', 'inicio': '16:00', 'fin': '18:00'}])

def request(user=usuario, method='get', body=None):
    token = signing.dumps({'id_usuario': user.pk}, salt='panel-roles' if user == admin else 'panel-alumno')
    kwargs = {'HTTP_AUTHORIZATION': 'Bearer '+token}
    if method == 'get':
        return factory.get('/', **kwargs)
    return getattr(factory, method)('/', data=json.dumps(body), content_type='application/json', **kwargs)

assert inscribirme(factory.post('/', data='{}', content_type='application/json')).status_code == 401
assert inscribirme(request(method='post', body=[])).status_code == 400
assert inscribirme(request(method='post', body={'id_curso': inactivo.pk})).status_code == 400
assert inscribirme(request(method='post', body={'id_curso': curso.pk, 'horario_preferido': 'Inventado'})).status_code == 400
assert m.SolicitudInscripcion.objects.count() == 0
preferencia = 'Martes y jueves | 16:00–18:00'
respuesta = inscribirme(request(method='post', body={'id_curso': curso.pk,
    'horario_preferido': preferencia, 'id_alumno': 999, 'costo_acordado': 1}))
assert respuesta.status_code == 201, respuesta.content
solicitud = m.SolicitudInscripcion.objects.get()
assert solicitud.alumno_id == alumno.pk and solicitud.costo_acordado == 1200
assert solicitud.inscripcion_acordada == 500 and solicitud.periodicidad == 'mensual'
assert solicitud.horario_preferido == preferencia and solicitud.estado_solicitud == 'Pendiente'
assert inscribirme(request(method='post', body={'id_curso': curso.pk})).status_code == 409
assert len(json.loads(mis_cursos(request()).content)['solicitudes']) == 1
assert not json.loads(mis_cursos(request(user=otro)).content)['solicitudes']
assert len(json.loads(catalogo(request(user=admin)).content)['tablas']['solicitudes']['registros']) == 1

docente = m.Docentes.objects.create(nombre='Docente', apellido_paterno='Prueba', fecha_contratacion=date.today(), estado=1)
periodo = m.Periodos.objects.create(nombre_periodo='Prueba', fecha_inicio=date.today(), fecha_fin=date.today(), estado=1)
grupo = m.Grupos.objects.create(id_curso=curso, id_docente=docente, id_periodo=periodo,
    nombre_grupo='Inglés tarde', cupo_maximo=0, estado=1)
datos = {'grupo': grupo.pk, 'estado_solicitud': 'Confirmada'}
assert guardar(request(user=admin, method='put', body=datos), 'solicitudes', solicitud.pk).status_code == 400
assert m.Inscripciones.objects.count() == 0
grupo.cupo_maximo = 10
grupo.save()
respuesta = guardar(request(user=admin, method='put', body=datos), 'solicitudes', solicitud.pk)
assert respuesta.status_code == 200, respuesta.content
solicitud.refresh_from_db()
assert solicitud.inscripcion.id_alumno_id == alumno.pk
assert solicitud.inscripcion.id_grupo_id == grupo.pk and solicitud.estado_solicitud == 'Confirmada'
assert len(json.loads(mis_cursos(request()).content)['cursos']) == 1
assert guardar(request(user=admin, method='put', body=datos), 'solicitudes', solicitud.pk).status_code == 400
assert m.Inscripciones.objects.count() == 1
print('OK: autenticación, horarios válidos, persistencia, costos del servidor, duplicados, privacidad, cupo y confirmación.')
