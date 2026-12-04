from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = 'Crea las tablas académicas heredadas únicamente en una instalación nueva, antes de migrate.'

    def handle(self, *args, **options):
        modelos = [m for m in apps.get_app_config('bibliotecaapp').get_models() if not m._meta.managed]
        existentes = set(connection.introspection.table_names())
        if any(m._meta.db_table in existentes for m in modelos):
            raise CommandError('Ya hay tablas académicas. No se modificó nada. Usa migrate en esta instalación.')
        with connection.schema_editor() as editor:
            for modelo in modelos:
                editor.create_model(modelo)
        self.stdout.write(self.style.SUCCESS('Tablas heredadas creadas. Ejecuta migrate.'))
