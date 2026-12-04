import json
from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import identify_hasher
from django.db.models import Count, Q
from bibliotecaapp import models as m


class Command(BaseCommand):
    help = 'Auditoría de solo lectura; muestra identificadores, nunca contraseñas ni datos personales.'

    def handle(self, *args, **options):
        informe = {}
        for nombre, modelo, campos, filtro in [
            ('inscripciones_duplicadas', m.Inscripciones, ['id_alumno_id', 'id_grupo_id'], {'estado': 1}),
            ('asistencias_duplicadas', m.Asistencias, ['id_inscripcion_id', 'fecha'], {}),
            ('calificaciones_duplicadas', m.Calificaciones, ['id_inscripcion_id', 'id_evaluacion_id'], {'estado': 1}),
            ('horarios_duplicados', m.Horarios, ['id_grupo_id', 'id_dia_id', 'hora_inicio', 'hora_fin'], {'estado': 1}),
        ]:
            informe[nombre] = list(modelo.objects.filter(**filtro).values(*campos).annotate(cantidad=Count('pk')).filter(cantidad__gt=1))
        informe['calificaciones_fuera_de_escala'] = list(m.Calificaciones.objects.filter(Q(calificacion__gt=10) | Q(calificacion__lt=0)).values_list('pk', flat=True))
        informe['usuarios_hash_por_revisar'] = []
        for usuario in m.Usuarios.objects.only('pk', 'password_hash'):
            try:
                identify_hasher(usuario.password_hash)
            except ValueError:
                informe['usuarios_hash_por_revisar'].append(usuario.pk)
        informe['inscripciones_sin_contrato'] = list(m.Inscripciones.objects.filter(estado=1).exclude(pk__in=m.ContratoInscripcion.objects.values('inscripcion_id')).values_list('pk', flat=True))
        informe['alumnos_incompletos'] = list(m.Alumnos.objects.filter(Q(nombre='') | Q(apellido_paterno='') | Q(matricula='')).values_list('pk', flat=True))
        informe['grupos_sobre_cupo'] = []
        for grupo in m.Grupos.objects.filter(estado=1, cupo_maximo__isnull=False):
            if m.Inscripciones.objects.filter(id_grupo=grupo, estado=1).count() > grupo.cupo_maximo:
                informe['grupos_sobre_cupo'].append(grupo.pk)
        self.stdout.write(json.dumps(informe, ensure_ascii=False, indent=2, default=str))
