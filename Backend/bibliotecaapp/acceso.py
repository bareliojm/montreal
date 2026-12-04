from functools import wraps
from django.core import signing
from django.http import JsonResponse
from .models import Usuarios


def _normalizar_rol(nombre):
    rol = nombre.strip().casefold()
    return 'alumno' if rol in {'alumno', 'alumnos'} else rol


def requiere_rol(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            authorization = request.headers.get('Authorization', '')
            try:
                if not authorization.startswith('Bearer '):
                    raise signing.BadSignature()
                datos = signing.loads(authorization[7:], salt='panel-roles', max_age=28800)
                from .sesiones import revocado
                if revocado(authorization[7:], datos):
                    raise signing.BadSignature()
                usuario = Usuarios.objects.select_related('id_rol').filter(pk=datos['id_usuario'], estado=1).first()
            except (signing.BadSignature, KeyError, TypeError):
                return JsonResponse({'mensaje': 'Inicia sesión nuevamente.'}, status=401)
            if not usuario or _normalizar_rol(usuario.id_rol.nombre_rol) not in {
                _normalizar_rol(rol) for rol in roles
            }:
                return JsonResponse({'mensaje': 'No tienes permiso para consultar esta información.'}, status=403)
            request.usuario_panel = usuario
            if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
                from django.db import transaction
                from .models import EventoAuditoria
                with transaction.atomic():
                    response = view(request, *args, **kwargs)
                    if response.status_code < 400:
                        EventoAuditoria.objects.create(actor=usuario, accion=request.method,
                            tabla=str(kwargs.get('tabla') or kwargs.get('seccion') or view.__name__)[:80],
                            registro=str(kwargs.get('registro_id') or kwargs.get('constancia_id') or '')[:40])
            else:
                response = view(request, *args, **kwargs)
            response['Cache-Control'] = 'private, no-store'
            return response
        return wrapped
    return decorator
