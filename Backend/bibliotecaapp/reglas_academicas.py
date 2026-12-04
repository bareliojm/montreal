"""Reglas compartidas por las escrituras ORM de todos los paneles."""
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum


def guardar_inscripcion(obj, guardar):
    from .models import Alumnos, Grupos, Inscripciones
    with transaction.atomic():
        # Un alumno primero y luego sus grupos en orden: todos los paneles usan
        # los mismos candados para serializar cupos y altas del mismo alumno.
        alumno = Alumnos.objects.select_for_update().get(pk=obj.id_alumno_id)
        anterior = Inscripciones.objects.filter(pk=obj.pk).first() if obj.pk else None
        ids = {obj.id_grupo_id}
        if anterior:
            ids.add(anterior.id_grupo_id)
        grupos = {g.pk: g for g in Grupos.objects.select_for_update().filter(pk__in=ids).order_by('pk')}
        grupo = grupos[obj.id_grupo_id]
        if obj.estado == 1:
            if alumno.estado != 1 or any(x.estado != 1 for x in (grupo, grupo.id_curso, grupo.id_docente, grupo.id_periodo)):
                raise ValidationError('El alumno, grupo, curso, docente y periodo deben estar activos.')
            otras = Inscripciones.objects.filter(estado=1).exclude(pk=obj.pk)
            if otras.filter(id_alumno_id=alumno.pk, id_grupo__id_curso_id=grupo.id_curso_id).exists():
                raise ValidationError('El alumno ya tiene una inscripción activa en este curso.')
            if grupo.cupo_maximo is not None and otras.filter(id_grupo_id=grupo.pk).count() >= grupo.cupo_maximo:
                raise ValidationError('El grupo no tiene lugares disponibles.')
        if anterior and (anterior.id_grupo_id != obj.id_grupo_id or anterior.id_alumno_id != obj.id_alumno_id):
            from .models import Asistencias, Calificaciones, Pagos, Certificaciones
            if any(m.objects.filter(id_inscripcion_id=obj.pk).exists() for m in (Asistencias, Calificaciones, Pagos, Certificaciones)):
                raise ValidationError('Esta inscripción tiene historial. No se puede cambiar su alumno o grupo.')
        resultado = guardar()
        if anterior is None:
            from .models import SolicitudInscripcion, ContratoInscripcion
            solicitud = SolicitudInscripcion.objects.filter(alumno_id=alumno.pk, curso_id=grupo.id_curso_id, estado_solicitud='Pendiente').first()
            if solicitud and solicitud.costo_acordado is not None and solicitud.inscripcion_acordada is not None:
                inicio = max(obj.fecha_inscripcion, grupo.id_periodo.fecha_inicio)
                periodicidad = solicitud.periodicidad.lower().strip()
                if periodicidad == 'curso':
                    periodicidad = 'por curso'
                if inicio <= grupo.id_periodo.fecha_fin and periodicidad in ('mensual', 'semanal', 'por curso'):
                    ContratoInscripcion.objects.create(inscripcion=obj, colegiatura=solicitud.costo_acordado,
                        importe_inscripcion=solicitud.inscripcion_acordada, periodicidad=periodicidad,
                        inicio=inicio, fin=grupo.id_periodo.fecha_fin)
        return resultado


def guardar_evaluacion(obj, guardar):
    from .models import Grupos, Evaluaciones
    with transaction.atomic():
        Grupos.objects.select_for_update().get(pk=obj.id_grupo_id)
        if obj.estado == 1 and obj.porcentaje is not None:
            if not obj.porcentaje.is_finite() or not 0 <= obj.porcentaje <= 100:
                raise ValidationError('El porcentaje debe estar entre 0 y 100.')
            total = Evaluaciones.objects.filter(id_grupo_id=obj.id_grupo_id, estado=1).exclude(pk=obj.pk).aggregate(total=Sum('porcentaje'))['total'] or 0
            if total + obj.porcentaje > 100:
                raise ValidationError('Los porcentajes activos del grupo no pueden superar el 100%.')
        return guardar()


def guardar_calificacion(obj, guardar):
    from .models import Inscripciones, Calificaciones
    with transaction.atomic():
        inscripcion = Inscripciones.objects.select_for_update().get(pk=obj.id_inscripcion_id)
        if obj.id_evaluacion.id_grupo_id != inscripcion.id_grupo_id:
            raise ValidationError('La evaluación debe pertenecer al grupo del alumno.')
        anterior = Calificaciones.objects.filter(pk=obj.pk).first() if obj.pk else None
        # Se puede retirar un registro histórico sin convertir su escala.
        cambio = anterior is None or anterior.calificacion != obj.calificacion or obj.estado == 1
        if cambio and obj.calificacion is not None:
            valor = Decimal(str(obj.calificacion))
            if not valor.is_finite() or not 0 <= valor <= 10:
                raise ValidationError('La calificación debe estar entre 0 y 10. Los históricos requieren revisión, no conversión automática.')
        if obj.estado == 1 and Calificaciones.objects.filter(id_inscripcion_id=obj.id_inscripcion_id, id_evaluacion_id=obj.id_evaluacion_id, estado=1).exclude(pk=obj.pk).exists():
            raise ValidationError('Ya existe una calificación activa para esta evaluación y alumno.')
        return guardar()


def resultado_academico(inscripcion):
    from .models import Evaluaciones, Calificaciones
    evaluaciones = list(Evaluaciones.objects.filter(id_grupo_id=inscripcion.id_grupo_id, estado=1))
    notas = list(Calificaciones.objects.filter(id_inscripcion=inscripcion, estado=1, id_evaluacion__estado=1))
    if not evaluaciones or any(e.porcentaje is None for e in evaluaciones) or sum(e.porcentaje for e in evaluaciones) != 100:
        return {'estado': 'Pendiente', 'calificacion_final': None, 'motivo': 'Las evaluaciones deben sumar exactamente 100%.'}
    if len(notas) != len(evaluaciones) or len({n.id_evaluacion_id for n in notas}) != len(evaluaciones):
        return {'estado': 'Pendiente', 'calificacion_final': None, 'motivo': 'Faltan calificaciones o existen duplicados.'}
    if any(n.calificacion is None or not 0 <= n.calificacion <= 10 for n in notas):
        return {'estado': 'Por revisar', 'calificacion_final': None, 'motivo': 'Hay calificaciones sin capturar o fuera de la escala 0 a 10.'}
    pesos = {e.pk: e.porcentaje for e in evaluaciones}
    valor = sum(n.calificacion * pesos[n.id_evaluacion_id] / 100 for n in notas)
    return {'estado': 'Aprobado' if valor >= 8 else 'No aprobado', 'calificacion_final': str(valor.quantize(Decimal('0.01'))), 'motivo': ''}


def resultado_asistencia(inscripcion):
    from datetime import timedelta
    import unicodedata
    from .models import Horarios, Asistencias
    dias = {'lunes': 0, 'martes': 1, 'miercoles': 2, 'jueves': 3, 'viernes': 4, 'sabado': 5, 'domingo': 6}
    nombres = Horarios.objects.filter(id_grupo_id=inscripcion.id_grupo_id, estado=1).values_list('id_dia__nombre_dia', flat=True)
    dias_semana = set()
    for nombre in nombres:
        limpio = ''.join(c for c in unicodedata.normalize('NFD', nombre.lower().strip()) if not unicodedata.combining(c))
        if limpio not in dias:
            raise ValidationError('Revisa el nombre de los días del horario antes de emitir la constancia.')
        dias_semana.add(dias[limpio])
    periodo = inscripcion.id_grupo.id_periodo
    inicio = max(periodo.fecha_inicio, inscripcion.fecha_inscripcion)
    if not dias_semana or inicio > periodo.fecha_fin:
        raise ValidationError('No existe un calendario válido de clases para esta inscripción.')
    esperadas = {inicio + timedelta(days=n) for n in range((periodo.fecha_fin-inicio).days + 1)
                 if (inicio + timedelta(days=n)).weekday() in dias_semana}
    filas = list(Asistencias.objects.filter(id_inscripcion=inscripcion, fecha__in=esperadas).values('fecha', 'estado'))
    capturadas = {f['fecha'] for f in filas}
    if len(filas) != len(capturadas):
        raise ValidationError('Existen asistencias duplicadas; revisa la captura.')
    presentes = sum(f['estado'] == 'Presente' for f in filas)
    return {'clases_programadas': len(esperadas), 'clases_sin_capturar': len(esperadas-capturadas),
            'presentes': presentes, 'porcentaje': Decimal(presentes * 100) / len(esperadas) if esperadas else Decimal('0')}


def validar_constancia(inscripcion):
    from django.utils import timezone
    from .models import PoliticaAcademica, Asistencias
    resultado = resultado_academico(inscripcion)
    if resultado['estado'] != 'Aprobado':
        raise ValidationError('No corresponde emitir la constancia: se requiere promedio final mínimo de 8 y todas las evaluaciones completas.')
    if inscripcion.id_grupo.id_periodo.fecha_fin > timezone.localdate():
        raise ValidationError('El periodo del curso aún no termina.')
    politica = PoliticaAcademica.objects.first()
    if politica is None or politica.asistencia_minima is None:
        raise ValidationError('Configura primero el mínimo institucional de asistencia en Política académica.')
    if politica.asistencia_minima:
        asistencia = resultado_asistencia(inscripcion)
        if asistencia['clases_sin_capturar']:
            raise ValidationError(f"Falta capturar asistencia de {asistencia['clases_sin_capturar']} días de clase. Completa el calendario antes de emitir.")
        if not asistencia['clases_programadas'] or asistencia['porcentaje'] < politica.asistencia_minima:
            raise ValidationError('El alumno no alcanza el mínimo de asistencia. El cálculo considera únicamente asistencias marcadas Presente.')
    return resultado
