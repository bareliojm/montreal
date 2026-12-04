from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import identify_hasher, is_password_usable, make_password
from django.db import transaction
from bibliotecaapp.models import Usuarios, SeguridadCuenta


class Command(BaseCommand):
    help = 'Protege las claves que el login heredado compara como texto, sin mostrar su contenido.'

    def add_arguments(self, parser):
        parser.add_argument('--aplicar', action='store_true')

    def handle(self, *args, **options):
        cantidad = 0
        with transaction.atomic():
            for usuario in Usuarios.objects.select_for_update().all():
                if not is_password_usable(usuario.password_hash):
                    continue
                try:
                    identify_hasher(usuario.password_hash)
                except ValueError:
                    cantidad += 1
                    if options['aplicar']:
                        usuario.password_hash = make_password(usuario.password_hash)
                        usuario.save(update_fields=['password_hash'])
                        seguridad, _ = SeguridadCuenta.objects.get_or_create(usuario=usuario)
                        seguridad.version += 1
                        seguridad.save()
        self.stdout.write(f'{cantidad} claves ' + ('protegidas; sesiones anteriores invalidadas.' if options['aplicar'] else 'pendientes. Usa --aplicar después de respaldar.'))
