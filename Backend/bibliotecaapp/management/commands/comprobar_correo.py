from django.conf import settings
from django.core.mail import get_connection
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Comprueba la conexión y autenticación SMTP sin enviar mensajes.'

    def handle(self, *args, **options):
        if settings.EMAIL_BACKEND != 'django.core.mail.backends.smtp.EmailBackend' or not settings.EMAIL_HOST_PASSWORD:
            raise CommandError('Falta configurar SMTP y MONTREAL_EMAIL_PASSWORD. No compartas la credencial por chat.')
        try:
            with get_connection() as conexion:
                conexion.open()
        except Exception:
            raise CommandError('No se pudo autenticar con SMTP. Revisa la credencial de aplicación y la conectividad.') from None
        self.stdout.write('Autenticación SMTP correcta. No se envió ningún mensaje.')
