import hashlib
import json
import re
import secrets
from datetime import timedelta
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.mail import send_mail
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from .models import IntentoAcceso, Usuarios, SeguridadCuenta, EnlaceCuenta


def permitir_intento(clave, limite=10):
    huella = hashlib.sha256(clave.encode()).hexdigest()
    # Completar el alta antes de pedir el bloqueo exclusivo evita convertir
    # simultáneamente bloqueos de inserción en diez conexiones nuevas.
    IntentoAcceso.objects.get_or_create(clave=huella, defaults={'desde': timezone.now()})
    with transaction.atomic():
        intento = IntentoAcceso.objects.select_for_update().get(pk=huella)
        if intento.desde < timezone.now() - timedelta(minutes=15):
            intento.intentos = 0
            intento.desde = timezone.now()
        if intento.intentos >= limite:
            return False
        intento.intentos += 1
        intento.save()
    return True


def password_seguro(valor):
    return isinstance(valor, str) and 10 <= len(valor) <= 128 and all(re.search(p, valor) for p in (r'[A-Z]', r'[a-z]', r'[0-9]', r'[^a-zA-Z0-9\s]')) and not re.search(r'\s', valor)


@csrf_exempt
@require_POST
def solicitar_enlace(request):
    try:
        datos = json.loads(request.body)
        correo = datos.get('correo', '').strip().lower()
        proposito = datos.get('proposito', 'recuperar')
        if proposito not in ('recuperar', 'verificar') or not correo:
            raise ValueError()
    except (ValueError, AttributeError, TypeError):
        return JsonResponse({'mensaje': 'Escribe un correo válido.'}, status=400)
    if not permitir_intento('enlace-ip:' + request.META.get('REMOTE_ADDR', ''), 20) or not permitir_intento('enlace-correo:' + correo, 3):
        return JsonResponse({'mensaje': 'Espera 15 minutos antes de solicitar otro enlace.'}, status=429)
    usuario = Usuarios.objects.filter(email__iexact=correo, estado=1).first()
    if usuario:
        secreto = secrets.token_urlsafe(32)
        enlace = EnlaceCuenta.objects.create(huella=hashlib.sha256(secreto.encode()).hexdigest(), usuario=usuario,
            proposito=proposito, correo=usuario.email, vence=timezone.now() + timedelta(minutes=30))
        url = settings.FRONTEND_URL.rstrip('/') + '/cuenta?token=' + secreto + '&proposito=' + proposito
        try:
            send_mail('Montreal: enlace de seguridad', 'Utiliza este enlace en los próximos 30 minutos:\n' + url + '\nSi no lo solicitaste, ignora este mensaje.', settings.DEFAULT_FROM_EMAIL, [usuario.email])
        except Exception:
            enlace.delete()
            import logging
            logging.getLogger(__name__).exception('No se pudo entregar el enlace de cuenta')
            # Respuesta uniforme: no revela si el correo existe.
    return JsonResponse({'mensaje': 'Si la cuenta está activa, recibirá un enlace temporal. Revisa también la carpeta de correo no deseado.'})


@csrf_exempt
@require_POST
def confirmar_enlace(request):
    try:
        datos = json.loads(request.body)
        secreto = datos['token']
        if not isinstance(secreto, str) or len(secreto) > 200:
            raise ValueError()
    except (ValueError, TypeError, KeyError):
        return JsonResponse({'mensaje': 'Enlace inválido.'}, status=400)
    with transaction.atomic():
        enlace = EnlaceCuenta.objects.select_for_update().filter(pk=hashlib.sha256(secreto.encode()).hexdigest(), usado=False, vence__gt=timezone.now()).first()
        if enlace is None:
            return JsonResponse({'mensaje': 'El enlace venció o ya fue utilizado. Solicita uno nuevo.'}, status=400)
        usuario = Usuarios.objects.select_for_update().get(pk=enlace.usuario_id)
        if usuario.estado != 1 or usuario.email != enlace.correo:
            return JsonResponse({'mensaje': 'El enlace ya no corresponde a una cuenta activa.'}, status=400)
        seguridad, _ = SeguridadCuenta.objects.get_or_create(usuario=usuario)
        if enlace.proposito == 'recuperar':
            password = datos.get('password')
            if not password_seguro(password) or password != datos.get('confirmar'):
                return JsonResponse({'mensaje': 'Las contraseñas deben coincidir: 10 a 128 caracteres, mayúscula, minúscula, número y símbolo, sin espacios.'}, status=400)
            usuario.password_hash = make_password(password)
            usuario.save(update_fields=['password_hash'])
            seguridad.version += 1
        else:
            seguridad.correo_verificado = usuario.email
        seguridad.save()
        EnlaceCuenta.objects.filter(usuario=usuario, proposito=enlace.proposito).update(usado=True)
    return JsonResponse({'mensaje': 'Cambio confirmado. Ya puedes iniciar sesión.'})
