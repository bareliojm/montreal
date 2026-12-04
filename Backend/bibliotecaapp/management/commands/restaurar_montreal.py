import hashlib
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
from django.apps import apps
from django.conf import settings
from django.core import serializers
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction


class Command(BaseCommand):
    help = 'Restaura un respaldo verificado SOLO en tablas de Montreal vacías y una carpeta privada vacía.'

    def add_arguments(self, parser):
        parser.add_argument('archivo')

    def handle(self, *args, **options):
        modelos = list(apps.get_app_config('bibliotecaapp').get_models())
        if any(m.objects.exists() for m in modelos):
            raise CommandError('La base destino contiene datos de Montreal. No se sobrescribió ningún registro.')
        raiz = Path(settings.MEDIA_ROOT).resolve()
        if raiz.exists() and any(raiz.iterdir()):
            raise CommandError('La carpeta de archivos privados debe estar vacía.')
        tablas = {'tablas/' + m._meta.model_name + '.json': m._meta.label_lower for m in modelos}
        creados = []
        try:
            with ZipFile(options['archivo']) as respaldo:
                nombres = respaldo.namelist()
                if len(nombres) != len(set(nombres)):
                    raise CommandError('El respaldo tiene entradas duplicadas.')
                manifiesto = json.loads(respaldo.read('manifest.json'))
                if set(nombres) != set(manifiesto) | {'manifest.json'} or not set(tablas).issubset(manifiesto):
                    raise CommandError('El respaldo no corresponde al esquema actual o está incompleto.')
                for nombre, huella in manifiesto.items():
                    ruta = PurePosixPath(nombre)
                    if ruta.is_absolute() or '..' in ruta.parts or '\\' in nombre or ':' in nombre:
                        raise CommandError('El respaldo contiene una ruta no permitida.')
                    if nombre not in tablas and not nombre.startswith('archivos/'):
                        raise CommandError('Archivo no reconocido en el respaldo.')
                    if hashlib.sha256(respaldo.read(nombre)).hexdigest() != huella:
                        raise CommandError('El respaldo no supera la verificación de integridad.')
                with connection.constraint_checks_disabled():
                    with transaction.atomic():
                        for nombre, modelo in tablas.items():
                            contenido = respaldo.read(nombre)
                            if any(fila.get('model') != modelo for fila in json.loads(contenido)):
                                raise CommandError('El contenido no corresponde a su tabla.')
                            for registro in serializers.deserialize('json', contenido):
                                registro.save()  # Guarda valores históricos sin aplicar reglas de altas nuevas.
                        connection.check_constraints(table_names=[m._meta.db_table for m in modelos])
                        for nombre in manifiesto:
                            if nombre.startswith('archivos/'):
                                destino = (raiz / nombre[len('archivos/'):]).resolve()
                                if not destino.is_relative_to(raiz):
                                    raise CommandError('Ruta de archivo no permitida.')
                                destino.parent.mkdir(parents=True, exist_ok=True)
                                with destino.open('xb') as salida:
                                    creados.append(destino)
                                    salida.write(respaldo.read(nombre))
        except Exception:
            for ruta in creados:
                ruta.unlink(missing_ok=True)
            raise
        self.stdout.write('Restauración finalizada: integridad y relaciones comprobadas.')
