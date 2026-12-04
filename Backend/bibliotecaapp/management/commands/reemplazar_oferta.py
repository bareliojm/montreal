import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.core.serializers import serialize
from django.db import transaction, IntegrityError
from django.db.models.deletion import ProtectedError
from django.utils import timezone

from bibliotecaapp.models import Cursos, Grupos, OfertaCurso
from bibliotecaapp.oferta_plan import CURSOS


class Command(BaseCommand):
    help = 'Reemplaza el catálogo con el plan de cursos de noviembre de 2026.'

    def add_arguments(self, parser):
        parser.add_argument('--aplicar', action='store_true')
        parser.add_argument('--respaldo', default='respaldos')

    def handle(self, *args, **options):
        claves = [item['clave'] for item in CURSOS]
        anteriores = Cursos.objects.exclude(oferta__clave__in=claves)
        self.stdout.write(f'Oferta nueva: {len(CURSOS)} cursos/modalidades; anteriores: {anteriores.count()}.')
        if not options['aplicar']:
            self.stdout.write('Vista previa. Usa --aplicar para guardar; los cursos con historial se desactivan.')
            return

        with transaction.atomic():
            # Bloquea el catálogo mientras se respalda y reemplaza.
            list(Cursos.objects.select_for_update())
            destino = Path(options['respaldo']) / f'oferta-{timezone.now():%Y%m%d-%H%M%S-%f}.json'
            destino.parent.mkdir(parents=True, exist_ok=True)
            respaldo = {
                'cursos': json.loads(serialize('json', Cursos.objects.all())),
                'ofertas': json.loads(serialize('json', OfertaCurso.objects.all())),
            }
            with destino.open('x', encoding='utf-8') as archivo:
                json.dump(respaldo, archivo, ensure_ascii=False, indent=2)
            eliminados = archivados = 0
            for curso in anteriores:
                # No destruir inscripciones, pagos, evaluaciones ni materiales.
                if Grupos.objects.filter(id_curso=curso).exists():
                    curso.estado = 0
                    curso.save(update_fields=['estado'])
                    archivados += 1
                    continue
                try:
                    with transaction.atomic():
                        curso.delete()
                    eliminados += 1
                except (IntegrityError, ProtectedError):
                    curso.estado = 0
                    curso.save(update_fields=['estado'])
                    archivados += 1

            for item in CURSOS:
                oferta = OfertaCurso.objects.filter(clave=item['clave']).first()
                curso = oferta.curso if oferta else Cursos()
                curso.nombre_curso = item['nombre']
                curso.descripcion = item['descripcion']
                curso.nivel = item['nivel']
                curso.costo = item['costo']
                curso.duracion_horas = None  # El plan no especifica duración total.
                curso.estado = 1
                curso.full_clean()
                curso.save()
                OfertaCurso.objects.update_or_create(clave=item['clave'], defaults={
                    'curso': curso, 'inscripcion': '500.00',
                    'periodicidad': item.get('periodicidad', 'mensual'),
                    'publico': item['publico'], 'horarios': item['horarios'],
                    'notas': item.get('notas', ''),
                })
            if Cursos.objects.filter(estado=1).count() != len(CURSOS):
                raise CommandError('La verificación del catálogo falló; se revierte la operación.')
        self.stdout.write(self.style.SUCCESS(
            f'Guardados {len(CURSOS)}. Eliminados {eliminados}; archivados con historial {archivados}. Respaldo: {destino}'
        ))
