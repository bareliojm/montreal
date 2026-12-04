import hashlib
import json
from datetime import timedelta
from django.core import signing
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST
from .models import TokenRevocado
from .acceso import requiere_rol


def revocado(token, identidad=None):
    if identidad:
        from .models import SeguridadCuenta
        seguridad = SeguridadCuenta.objects.filter(usuario_id=identidad.get('id_usuario')).first()
        if seguridad and identidad.get('version', 0) != seguridad.version:
            return True
    huellas = [hashlib.sha256(token.encode()).hexdigest()]
    if identidad and identidad.get('sesion'):
        huellas.append(hashlib.sha256(('sesion:' + identidad['sesion']).encode()).hexdigest())
    return TokenRevocado.objects.filter(huella__in=huellas).exists()


@require_GET
@requiere_rol('Administrador', 'Docente', 'Alumno', 'Padre')
def sesion_actual(request):
    usuario = request.usuario_panel
    respuesta = JsonResponse({'usuario': {'id_usuario': usuario.pk,
        'nombre_usuario': usuario.nombre_usuario, 'nombre_rol': usuario.id_rol.nombre_rol}})
    respuesta['Cache-Control'] = 'private, no-store'
    return respuesta


@csrf_exempt
@require_POST
def cerrar_sesion(request):
    try:
        datos = json.loads(request.body or '{}')
        principal = request.headers.get('Authorization', '').removeprefix('Bearer ')
        identidad = signing.loads(principal, salt='panel-roles', max_age=28800)
        tokens = [principal]
        alumno = datos.get('token_alumno')
        if alumno:
            try:
                identidad_alumno = signing.loads(alumno, salt='panel-alumno', max_age=28800)
                if identidad_alumno['id_usuario'] == identidad['id_usuario']:
                    tokens.append(alumno)
            except (signing.BadSignature, TypeError, KeyError):
                pass
        if identidad.get('sesion'):
            tokens.append('sesion:' + identidad['sesion'])
        for token in tokens:
            TokenRevocado.objects.get_or_create(huella=hashlib.sha256(token.encode()).hexdigest(),
                defaults={'vence': timezone.now() + timedelta(hours=8)})
        respuesta = JsonResponse({'mensaje': 'Sesión cerrada correctamente.'})
        respuesta['Cache-Control'] = 'private, no-store'
        return respuesta
    except (signing.BadSignature, ValueError, TypeError, KeyError, AttributeError):
        return JsonResponse({'mensaje': 'La sesión ya no es válida.'}, status=401)
