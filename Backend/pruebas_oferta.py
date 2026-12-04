"""Prueba el reemplazo en SQLite en memoria, sin usar MySQL."""
import os
import json
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Backend.settings')
from django.conf import settings
settings.DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}
import django
django.setup()

from django.apps import apps
from django.core.management import call_command
from django.db import connection
from rest_framework.test import APIRequestFactory
from bibliotecaapp.models import Cursos, MaterialCurso, OfertaCurso
from bibliotecaapp.views import obtener_cursos_completos, obtener_cursos

with connection.schema_editor() as editor:
    for modelo in apps.get_app_config('bibliotecaapp').get_models():
        editor.create_model(modelo)

anterior = Cursos.objects.create(nombre_curso='Curso anterior', estado=1)
protegido = Cursos.objects.create(nombre_curso='Curso con material', estado=1)
MaterialCurso.objects.create(curso=protegido, titulo='Conservar material')
with TemporaryDirectory() as carpeta:
    def ejecutar(**kwargs):
        call_command('reemplazar_oferta', respaldo=carpeta, stdout=StringIO(), **kwargs)

    ejecutar()
    assert Cursos.objects.count() == 2 and not list(Path(carpeta).iterdir())
    # Un fallo al guardar debe revertir también la eliminación de cursos previos.
    with patch.object(OfertaCurso.objects, 'update_or_create', side_effect=RuntimeError('fallo simulado')):
        try:
            ejecutar(aplicar=True)
        except RuntimeError:
            pass
        else:
            raise AssertionError('No se propagó el fallo de guardado')
    assert Cursos.objects.filter(pk=anterior.pk, estado=1).exists()
    assert Cursos.objects.filter(pk=protegido.pk, estado=1).exists()
    assert OfertaCurso.objects.count() == 0
    ejecutar(aplicar=True)
    ids = list(OfertaCurso.objects.values_list('curso_id', flat=True))
    ejecutar(aplicar=True)
    assert ids == list(OfertaCurso.objects.values_list('curso_id', flat=True))
    assert not Cursos.objects.filter(pk=anterior.pk).exists()
    protegido.refresh_from_db()
    assert protegido.estado == 0 and MaterialCurso.objects.count() == 1
    respaldo = json.loads(sorted(Path(carpeta).iterdir())[0].read_text(encoding='utf-8'))
    assert len(respaldo['cursos']) == 2

factory = APIRequestFactory()
respuesta = obtener_cursos_completos(factory.get('/'))
assert len(respuesta.data) == 8
assert len(obtener_cursos(factory.get('/')).data) == 8
assert all(fila['oferta']['inscripcion'] == 500 for fila in respuesta.data)
semanal = next(fila for fila in respuesta.data if fila['oferta']['periodicidad'] == 'semanal')
assert semanal['costo'] == 1200
young = OfertaCurso.objects.get(clave='young-learners')
assert young.horarios == [{'dias': 'Martes y jueves', 'inicio': '16:00', 'fin': '17:30'}]
print('OK: vista previa, respaldo, rollback, reemplazo, historial, idempotencia y API pública.')
