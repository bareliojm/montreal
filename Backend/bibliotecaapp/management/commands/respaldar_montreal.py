import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from django.apps import apps
from django.conf import settings
from django.core import serializers
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = 'Exporta tablas de la aplicación y archivos privados. Ejecutar sin escrituras concurrentes.'

    def add_arguments(self, parser):
        parser.add_argument('destino')

    def handle(self, *args, **options):
        destino = Path(options['destino']).resolve()
        if destino.exists():
            raise CommandError('El destino ya existe; no se sobrescribirá.')
        destino.parent.mkdir(parents=True, exist_ok=True)
        manifiesto = {}
        with transaction.atomic(), ZipFile(destino, 'x', ZIP_DEFLATED) as archivo:
            for modelo in apps.get_app_config('bibliotecaapp').get_models():
                datos = serializers.serialize('json', modelo.objects.all()).encode('utf-8')
                nombre = 'tablas/' + modelo._meta.model_name + '.json'
                archivo.writestr(nombre, datos)
                manifiesto[nombre] = hashlib.sha256(datos).hexdigest()
            raiz = Path(settings.MEDIA_ROOT)
            if raiz.exists():
                for ruta in raiz.rglob('*'):
                    if ruta.is_file() and not ruta.is_symlink():
                        nombre = 'archivos/' + ruta.relative_to(raiz).as_posix()
                        datos = ruta.read_bytes()
                        archivo.writestr(nombre, datos)
                        manifiesto[nombre] = hashlib.sha256(datos).hexdigest()
            archivo.writestr('manifest.json', json.dumps(manifiesto, indent=2))
        self.stdout.write(self.style.SUCCESS('Respaldo creado. Contiene datos privados; no debe publicarse.'))
