"""Regresiones académicas, financieras, cuenta y documentos en SQLite aislado."""
import runpy
from pathlib import Path
from decimal import Decimal
from datetime import timedelta
import hashlib
import json

contexto = runpy.run_path(str(Path(__file__).with_name('pruebas_inscripcion_curso.py')))
from django.core.exceptions import ValidationError
from django.test import RequestFactory, override_settings
from django.utils import timezone
from django.core import mail
from bibliotecaapp import models as m
from bibliotecaapp.reglas_academicas import resultado_academico, validar_constancia
from bibliotecaapp.finanzas import balance
from bibliotecaapp.seguridad_cuentas import solicitar_enlace, confirmar_enlace, permitir_intento
from bibliotecaapp.sesiones import revocado
from bibliotecaapp.documentos_panel import plantilla_asistencias, materiales_panel, comprobante_pago
from django.core import signing
from django.http import Http404


def rechaza(funcion):
    try:
        funcion()
    except ValidationError:
        return
    raise AssertionError('La operación debía rechazarse')


ins = m.Inscripciones.objects.filter(estado=1).first()
grupo = ins.id_grupo
e1 = m.Evaluaciones.objects.create(id_grupo=grupo, nombre_evaluacion='Examen', porcentaje=60, estado=1)
e2 = m.Evaluaciones.objects.create(id_grupo=grupo, nombre_evaluacion='Proyecto', porcentaje=40, estado=1)
rechaza(lambda: m.Evaluaciones.objects.create(id_grupo=grupo, nombre_evaluacion='Extra', porcentaje=1, estado=1))
rechaza(lambda: m.Calificaciones.objects.create(id_evaluacion=e1, id_inscripcion=ins, calificacion=80, estado=1, fecha_registro=timezone.now()))
n1 = m.Calificaciones.objects.create(id_evaluacion=e1, id_inscripcion=ins, calificacion=8, estado=1, fecha_registro=timezone.now())
assert resultado_academico(ins)['estado'] == 'Pendiente'
n2 = m.Calificaciones.objects.create(id_evaluacion=e2, id_inscripcion=ins, calificacion=8, estado=1, fecha_registro=timezone.now())
assert resultado_academico(ins)['estado'] == 'Aprobado'
rechaza(lambda: validar_constancia(ins))
politica = m.PoliticaAcademica.objects.create(asistencia_minima=80)
from datetime import time
dia = m.Dias.objects.create(nombre_dia=['Lunes','Martes','Miércoles','Jueves','Viernes','Sábado','Domingo'][timezone.localdate().weekday()], estado=1)
aula = m.Aulas.objects.create(nombre_aula='Prueba', estado=1)
m.Horarios.objects.create(id_grupo=grupo, id_dia=dia, id_aula=aula, hora_inicio=time(9), hora_fin=time(10), estado=1)
m.Asistencias.objects.create(id_inscripcion=ins, fecha=timezone.localdate(), estado='Presente')
assert validar_constancia(ins)['calificacion_final'] == '8.00'
n2.calificacion = Decimal('7.99'); n2.save()
assert resultado_academico(ins)['estado'] == 'No aprobado'
rechaza(lambda: validar_constancia(ins))
n2.calificacion = 9; n2.save()
rechaza(lambda: m.Calificaciones.objects.create(id_evaluacion=e2, id_inscripcion=ins, calificacion=9, estado=1, fecha_registro=timezone.now()))
contrato = m.ContratoInscripcion.objects.get(inscripcion=ins)
original = balance(ins)['costo']
m.Cursos.objects.filter(pk=grupo.id_curso_id).update(costo=9999)
assert balance(ins)['costo'] == original
rechaza(lambda: contrato.save())
cargo = m.CargoAcademico.objects.filter(contrato=contrato).first()
ajuste = m.AjusteFinanciero.objects.create(cargo=cargo, tipo='Descuento', importe=10, motivo='Beca autorizada')
rechaza(lambda: ajuste.save())
rechaza(lambda: m.AjusteFinanciero.objects.create(cargo=cargo, tipo='Cancelacion', importe=cargo.importe, motivo='Exceso'))
rechaza(lambda: m.AjusteFinanciero.objects.create(cargo=cargo, tipo='Devolucion', importe=1, motivo='Sin abonos'))
pago = m.Pagos.objects.create(id_inscripcion=ins, fecha_pago=timezone.localdate(), monto=original-10, moneda='MXN', estado=1)
assert balance(ins)['situacion'] == 'Completo'
m.AjusteFinanciero.objects.create(cargo=cargo, tipo='Devolucion', importe=20, motivo='Devolución autorizada')
assert balance(ins)['saldo'] == 20

factory = RequestFactory()
usuario = ins.id_alumno.id_usuario
def post(datos):
    return factory.post('/', data=json.dumps(datos), content_type='application/json')
with override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'):
    r = solicitar_enlace(post({'correo': usuario.email, 'proposito': 'recuperar'}))
    assert r.status_code == 200 and len(mail.outbox) == 1
    secreto = mail.outbox[0].body.split('token=')[1].split('&')[0]
    datos = {'token': secreto, 'password': 'ClaveSegura123!', 'confirmar': 'ClaveSegura123!'}
    assert confirmar_enlace(post({**datos, 'password': 'debil'})).status_code == 400
    assert confirmar_enlace(post(datos)).status_code == 200
    assert confirmar_enlace(post(datos)).status_code == 400
    assert revocado('token-antiguo', {'id_usuario': usuario.pk})
    assert not revocado('token-nuevo', {'id_usuario': usuario.pk, 'version': 1})
    solicitar_enlace(post({'correo': usuario.email, 'proposito': 'verificar'}))
    secreto = mail.outbox[-1].body.split('token=')[1].split('&')[0]
    assert confirmar_enlace(post({'token': secreto})).status_code == 200
    assert m.SeguridadCuenta.objects.get(usuario=usuario).correo_verificado == usuario.email
assert all(permitir_intento('prueba-limite', 3) for _ in range(3))
assert not permitir_intento('prueba-limite', 3)

def get(cuenta):
    return factory.get('/', HTTP_AUTHORIZATION='Bearer '+signing.dumps({'id_usuario': cuenta.pk, 'version': m.SeguridadCuenta.objects.filter(usuario=cuenta).values_list('version', flat=True).first() or 0}, salt='panel-roles'))
pdf = comprobante_pago(get(usuario), pago.pk)
assert b''.join(pdf.streaming_content).startswith(b'%PDF-'); pdf.close()
otro = contexto['otro']
try:
    comprobante_pago(get(otro), pago.pk)
except Http404:
    pass
else:
    raise AssertionError('Otro alumno pudo descargar el comprobante')
assert materiales_panel(get(usuario)).status_code == 403
print('OK: escala, ponderaciones, aprobación, constancias, contrato histórico, ajustes, devolución, enlaces de un uso, revocación, límite de intentos y privacidad del comprobante.')
