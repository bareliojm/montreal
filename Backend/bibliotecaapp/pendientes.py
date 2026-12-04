import json
import re
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError
from django.db.models import F, Q
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods
from .acceso import requiere_rol
from .panel_alumno import alumno_autenticado
from . import models as m


@require_GET
@requiere_rol('Administrador')
def pendientes_admin(request):
    return JsonResponse({
        'notas': list(m.Calificaciones.objects.filter(Q(calificacion__gt=10) | Q(calificacion__lt=0)).values_list('pk', flat=True)),
        'contratos': list(m.Inscripciones.objects.filter(estado=1).exclude(pk__in=m.ContratoInscripcion.objects.values('inscripcion_id')).values_list('pk', flat=True)),
        'perfiles': list(m.Alumnos.objects.filter(Q(nombre='') | Q(apellido_paterno='') | Q(matricula='')).values_list('pk', flat=True)),
        'periodos': list(m.Inscripciones.objects.filter(fecha_inscripcion__gt=F('id_grupo__id_periodo__fecha_fin')).values_list('pk', flat=True)),
        'correo_configurado': settings.EMAIL_BACKEND == 'django.core.mail.backends.smtp.EmailBackend' and bool(settings.EMAIL_HOST_PASSWORD),
        'asistencia_minima': m.PoliticaAcademica.objects.values_list('asistencia_minima', flat=True).first(),
    })


@csrf_exempt
@require_http_methods(['GET', 'PUT'])
@alumno_autenticado
def mi_perfil(request):
    campos = ('nombre', 'apellido_paterno', 'apellido_materno', 'telefono')
    if request.method == 'GET':
        return JsonResponse({'perfil': {c: getattr(request.alumno, c) or '' for c in campos}})
    try:
        datos = json.loads(request.body)
        if not isinstance(datos, dict):
            raise ValueError()
        with transaction.atomic():
            alumno = m.Alumnos.objects.select_for_update().get(pk=request.alumno.pk)
            anterior = {c: getattr(alumno, c) for c in campos}
            for campo in campos:
                valor = datos.get(campo, '')
                if not isinstance(valor, str):
                    raise ValueError()
                valor = valor.strip()
                if campo in ('nombre', 'apellido_paterno') and not valor:
                    raise ValidationError('Escribe tu nombre y primer apellido por separado.')
                if campo == 'telefono' and valor and not re.fullmatch(r'[0-9]{10}', valor):
                    raise ValidationError('El teléfono debe contener exactamente diez dígitos.')
                if len(valor) > (10 if campo == 'telefono' else 100):
                    raise ValidationError('Uno de los campos supera la longitud permitida.')
                setattr(alumno, campo, valor)
            alumno.save(update_fields=campos)
            m.EventoAuditoria.objects.create(actor_id=alumno.id_usuario_id, accion='Completar perfil', tabla='alumnos', registro=str(alumno.pk),
                detalle={'campos_modificados': [c for c in campos if anterior[c] != getattr(alumno, c)]})
        return JsonResponse({'mensaje': 'Datos personales actualizados.'})
    except (ValueError, TypeError):
        return JsonResponse({'mensaje': 'Revisa el formato de los datos.'}, status=400)
    except (ValidationError, IntegrityError) as error:
        return JsonResponse({'mensaje': ' '.join(error.messages) if isinstance(error, ValidationError) else 'No se pudo guardar el perfil.'}, status=400)
