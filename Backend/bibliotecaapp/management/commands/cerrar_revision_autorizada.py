from decimal import Decimal
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from bibliotecaapp.models import Calificaciones, EventoAuditoria, PoliticaAcademica


class Command(BaseCommand):
    help = 'Aplica únicamente las conversiones de notas y asistencia autorizadas por Montreal.'

    def handle(self, *args, **options):
        cambios = {1: ('95', '9.5'), 3: ('70', '7'), 4: ('78', '7.8')}
        with transaction.atomic():
            for pk, (anterior, nuevo) in cambios.items():
                nota = Calificaciones.objects.select_for_update().get(pk=pk)
                if nota.calificacion == Decimal(nuevo):
                    continue
                if nota.calificacion != Decimal(anterior):
                    raise CommandError(f'La nota {pk} cambió desde la revisión. No se aplicó ningún cambio.')
                nota.calificacion = Decimal(nuevo)
                nota.save(update_fields=['calificacion'])
                EventoAuditoria.objects.create(accion='Normalizar', tabla='calificaciones', registro=str(pk),
                    detalle={'anterior': anterior, 'nuevo': nuevo, 'motivo': 'Conversión 0-100 a 0-10 autorizada por el responsable del proyecto.'})
            politica = PoliticaAcademica.objects.first() or PoliticaAcademica()
            anterior = politica.asistencia_minima
            politica.asistencia_minima = 80
            politica.full_clean()
            politica.save()
            if anterior != 80:
                EventoAuditoria.objects.create(accion='Configurar', tabla='politica_academica', registro=str(politica.pk),
                    detalle={'asistencia_anterior': anterior, 'asistencia_minima': 80, 'motivo': 'Mínimo de asistencia autorizado: 80%.'})
        self.stdout.write('Notas autorizadas normalizadas. Asistencia mínima: 80%. Historial conservado.')
