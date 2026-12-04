"""Pruebas aisladas en MariaDB/MySQL: no escriben en la base Montreal."""
import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import date
from tempfile import TemporaryDirectory
from pathlib import Path
import importlib
import pymysql

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Backend.settings')
config = importlib.import_module('Backend.settings').DATABASES['default']
nombre = 'mtl_test_' + secrets.token_hex(8)
servidor = pymysql.connect(host=config['HOST'], port=int(config['PORT']), user=config['USER'], password=config['PASSWORD'], autocommit=True)
with servidor.cursor() as cursor:
    cursor.execute(f'CREATE DATABASE `{nombre}` CHARACTER SET utf8mb4')
os.environ['MONTREAL_DB_NAME'] = nombre
from django.conf import settings
settings.DATABASES['default']['NAME'] = nombre
import django
django.setup()
from django.core.management import call_command
from django.core.exceptions import ValidationError
from django.db import connections, connection
from django.test import override_settings
from django.utils import timezone
from bibliotecaapp import models as m


def concurrentes(funciones):
    barrera = Barrier(len(funciones))
    def correr(funcion):
        connections.close_all()
        try:
            barrera.wait(timeout=10)
            funcion()
            return 'guardado'
        except ValidationError:
            return 'rechazado'
        finally:
            connections.close_all()
    with ThreadPoolExecutor(max_workers=len(funciones)) as pool:
        return list(pool.map(correr, funciones))


try:
    call_command('inicializar_legado', verbosity=0)
    call_command('migrate', verbosity=0, interactive=False)
    curso = m.Cursos.objects.create(nombre_curso='Curso de prueba', estado=1)
    docente = m.Docentes.objects.create(nombre='Docente', apellido_paterno='Prueba', estado=1)
    periodo = m.Periodos.objects.create(nombre_periodo='Periodo prueba', fecha_inicio=date.today(), fecha_fin=date.today(), estado=1)
    grupo = m.Grupos.objects.create(id_curso=curso, id_docente=docente, id_periodo=periodo, nombre_grupo='Prueba', cupo_maximo=1, estado=1)
    alumnos = [m.Alumnos.objects.create(nombre='Alumno', apellido_paterno='Prueba', matricula=f'TEST-{i}', estado=1, fecha_registro=timezone.now()) for i in range(2)]
    def inscribir(alumno):
        return lambda: m.Inscripciones.objects.create(id_alumno_id=alumno.pk, id_grupo_id=grupo.pk, fecha_inscripcion=date.today(), estado=1)
    assert sorted(concurrentes([inscribir(a) for a in alumnos])) == ['guardado', 'rechazado']
    assert m.Inscripciones.objects.filter(id_grupo=grupo, estado=1).count() == 1
    print('OK: dos alumnos concurrentes, un solo lugar.')
    inscripcion = m.Inscripciones.objects.get()
    def evaluacion():
        m.Evaluaciones.objects.create(id_grupo_id=grupo.pk, nombre_evaluacion='Prueba', porcentaje=60, estado=1)
    assert sorted(concurrentes([evaluacion, evaluacion])) == ['guardado', 'rechazado']
    print('OK: evaluaciones concurrentes no superan 100%.')
    ev = m.Evaluaciones.objects.get()
    def nota():
        m.Calificaciones.objects.create(id_inscripcion_id=inscripcion.pk, id_evaluacion_id=ev.pk, calificacion=8, estado=1, fecha_registro=timezone.now())
    assert sorted(concurrentes([nota, nota])) == ['guardado', 'rechazado']
    print('OK: una sola calificación por evaluación y alumno.')
    from bibliotecaapp.seguridad_cuentas import permitir_intento
    barrera = Barrier(10)
    def intento(_):
        connections.close_all()
        try:
            barrera.wait(timeout=10)
            return permitir_intento('prueba-concurrente', 3)
        finally:
            connections.close_all()
    with ThreadPoolExecutor(max_workers=10) as pool:
        assert sum(pool.map(intento, range(10))) == 3
    print('OK: límite de acceso compartido entre conexiones simultáneas.')
    with TemporaryDirectory(prefix='montreal-restauracion-') as temporal:
        base = Path(temporal)
        origen = base / 'origen'
        origen.mkdir()
        (origen / 'ejemplo.txt').write_text('Material de prueba', encoding='utf-8')
        archivo = base / 'respaldo.zip'
        with override_settings(MEDIA_ROOT=origen):
            call_command('respaldar_montreal', str(archivo), verbosity=0)
        from django.apps import apps
        modelos = list(apps.get_app_config('bibliotecaapp').get_models())
        cantidades = {modelo._meta.label: modelo.objects.count() for modelo in modelos}
        # Solo se vacía la base aleatoria creada por este mismo proceso.
        assert connection.settings_dict['NAME'] == nombre and nombre.startswith('mtl_test_')
        with connection.constraint_checks_disabled(), connection.cursor() as cursor:
            for modelo in modelos:
                cursor.execute(f'DELETE FROM {connection.ops.quote_name(modelo._meta.db_table)}')
        destino = base / 'restaurados'
        with override_settings(MEDIA_ROOT=destino):
            call_command('restaurar_montreal', str(archivo), verbosity=0)
            from django.core.management.base import CommandError
            try:
                call_command('restaurar_montreal', str(archivo), verbosity=0)
            except CommandError:
                pass
            else:
                raise AssertionError('Se permitió restaurar sobre datos existentes.')
        assert cantidades == {modelo._meta.label: modelo.objects.count() for modelo in modelos}
        assert (destino / 'ejemplo.txt').read_text(encoding='utf-8') == 'Material de prueba'
        assert m.Calificaciones.objects.get().calificacion == 8
        print('OK: restauración de tablas, relaciones y archivos; rechazo de sobrescritura.')
finally:
    connections.close_all()
    assert nombre.startswith('mtl_test_') and len(nombre) == 25
    with servidor.cursor() as cursor:
        cursor.execute(f'DROP DATABASE `{nombre}`')
    servidor.close()
