"""Cargos pactados y ajustes; nunca recalcula deuda con el catálogo actual."""
import calendar
from datetime import timedelta
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum


def importe_valido(valor):
    valor = Decimal(str(valor))
    if not valor.is_finite() or valor < 0:
        raise ValidationError('El importe debe ser un número positivo o cero.')
    return valor


def crear_cargos(contrato):
    from .models import CargoAcademico
    CargoAcademico.objects.get_or_create(contrato=contrato, concepto='Inscripción', vencimiento=contrato.inicio,
        defaults={'importe': contrato.importe_inscripcion})
    fecha = contrato.inicio
    numero = 0
    while fecha <= contrato.fin:
        CargoAcademico.objects.get_or_create(contrato=contrato, concepto=f'Colegiatura {numero + 1}', vencimiento=fecha,
            defaults={'importe': contrato.colegiatura})
        numero += 1
        if contrato.periodicidad == 'por curso':
            break
        if contrato.periodicidad == 'semanal':
            fecha += timedelta(days=7)
        else:
            mes = contrato.inicio.month - 1 + numero
            anio, mes = contrato.inicio.year + mes // 12, mes % 12 + 1
            fecha = contrato.inicio.replace(year=anio, month=mes, day=min(contrato.inicio.day, calendar.monthrange(anio, mes)[1]))


def guardar_contrato(obj, guardar):
    from .models import ContratoInscripcion, Inscripciones
    with transaction.atomic():
        Inscripciones.objects.select_for_update().get(pk=obj.inscripcion_id)
        if obj.pk and ContratoInscripcion.objects.filter(pk=obj.pk).exists():
            raise ValidationError('El precio pactado es histórico. Registra un ajuste en lugar de modificarlo.')
        importe_valido(obj.colegiatura)
        importe_valido(obj.importe_inscripcion)
        if obj.periodicidad not in ('mensual', 'semanal', 'por curso'):
            raise ValidationError('Selecciona periodicidad semanal, mensual o por curso.')
        if obj.fin < obj.inicio or (obj.fin - obj.inicio).days > 3660:
            raise ValidationError('El periodo del contrato debe ser válido y no superar diez años.')
        resultado = guardar()
        crear_cargos(obj)
        return resultado


def guardar_ajuste(obj, guardar):
    from .models import CargoAcademico, AjusteFinanciero, Inscripciones
    with transaction.atomic():
        cargo = CargoAcademico.objects.get(pk=obj.cargo_id)
        Inscripciones.objects.select_for_update().get(pk=cargo.contrato.inscripcion_id)
        if obj.pk:
            raise ValidationError('Los ajustes son históricos y no se pueden sobrescribir.')
        valor = importe_valido(obj.importe)
        if not valor or not obj.motivo.strip():
            raise ValidationError('Indica un importe mayor a cero y el motivo.')
        if obj.tipo in ('Descuento', 'Cancelacion'):
            previo = AjusteFinanciero.objects.filter(cargo=cargo, tipo__in=['Descuento', 'Cancelacion']).aggregate(s=Sum('importe'))['s'] or 0
            if previo + valor > cargo.importe:
                raise ValidationError('El descuento o cancelación supera el cargo pendiente de ajustar.')
        elif obj.tipo == 'Devolucion':
            estado = balance(cargo.contrato.inscripcion)
            if estado['pagado'] is None or valor > estado['pagado']:
                raise ValidationError('La devolución no puede superar el total recibido menos devoluciones.')
        else:
            raise ValidationError('Tipo de ajuste no válido.')
        return guardar()


def balance(inscripcion):
    from django.utils import timezone
    from .models import ContratoInscripcion, CargoAcademico, AjusteFinanciero, Pagos
    contrato = ContratoInscripcion.objects.filter(inscripcion=inscripcion).first()
    pagos = list(Pagos.objects.filter(id_inscripcion=inscripcion, estado=1).order_by('fecha_pago', 'pk'))
    if not contrato or any(p.moneda != 'MXN' or p.monto < 0 for p in pagos):
        return {'costo': None, 'pagado': None, 'saldo': None, 'situacion': 'Por revisar'}
    cargos = CargoAcademico.objects.filter(contrato=contrato).order_by('vencimiento', 'pk')
    bruto = cargos.aggregate(s=Sum('importe'))['s'] or Decimal('0')
    ajustes = AjusteFinanciero.objects.filter(cargo__contrato=contrato)
    descuentos = ajustes.filter(tipo__in=['Descuento', 'Cancelacion']).aggregate(s=Sum('importe'))['s'] or 0
    devoluciones = ajustes.filter(tipo='Devolucion').aggregate(s=Sum('importe'))['s'] or 0
    neto = bruto - descuentos
    pagado = sum((p.monto for p in pagos), Decimal('0')) - devoluciones
    saldo = max(neto - pagado, Decimal('0'))
    # Conciliación FIFO: abonos por fecha a los cargos más antiguos.
    # Las devoluciones reducen primero los abonos más recientes.
    disponibles = [{'pago': p.pk, 'importe': p.monto} for p in pagos]
    pendiente_devolver = devoluciones
    for abono in reversed(disponibles):
        restar = min(abono['importe'], pendiente_devolver)
        abono['importe'] -= restar
        pendiente_devolver -= restar
    detalle = []
    vencido = Decimal('0')
    for cargo in cargos:
        descuento = ajustes.filter(cargo=cargo, tipo__in=['Descuento', 'Cancelacion']).aggregate(s=Sum('importe'))['s'] or 0
        restante = cargo.importe - descuento
        aplicaciones = []
        for abono in disponibles:
            aplicado = min(restante, abono['importe'])
            if aplicado > 0:
                aplicaciones.append({'id_pago': abono['pago'], 'importe': aplicado})
                restante -= aplicado
                abono['importe'] -= aplicado
        es_vencido = restante > 0 and cargo.vencimiento < timezone.localdate()
        if es_vencido:
            vencido += restante
        detalle.append({'id': cargo.pk, 'concepto': cargo.concepto, 'vencimiento': cargo.vencimiento,
                        'importe': cargo.importe, 'descuento': descuento, 'saldo': restante,
                        'estado': 'Completo' if restante == 0 else 'Vencido' if es_vencido else 'Pendiente',
                        'aplicaciones': aplicaciones})
    return {'costo': neto, 'pagado': pagado, 'saldo': saldo, 'a_favor': max(pagado-neto, Decimal('0')),
            'saldo_vencido': vencido, 'saldo_por_vencer': saldo-vencido, 'cargos': detalle,
            'situacion': 'Completo' if saldo == 0 else 'Incompleto'}
