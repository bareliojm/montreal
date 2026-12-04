from io import BytesIO
from pathlib import Path
from uuid import uuid4
from django.http import FileResponse, JsonResponse
from django.core.files.storage import default_storage
from django.views.decorators.http import require_GET, require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404
from .acceso import requiere_rol
from .models import Cursos, Grupos, MaterialCurso, Pagos, Certificaciones


@require_GET
@requiere_rol('Docente')
def plantilla_asistencias(request):
    from openpyxl import Workbook
    from openpyxl.worksheet.datavalidation import DataValidation
    libro = Workbook()
    hoja = libro.active
    hoja.title = 'Asistencias'
    hoja.append(['matricula', 'grupo', 'fecha', 'estado', 'observaciones'])
    for columna in 'ABCDE':
        hoja.column_dimensions[columna].width = 25 if columna != 'E' else 50
    hoja.freeze_panes = 'A2'
    estados = DataValidation(type='list', formula1='"Presente,Ausente,Justificada,Retardo"')
    hoja.add_data_validation(estados)
    estados.add('D2:D501')
    for fila in range(2, 502):
        hoja.cell(fila, 1).number_format = '@'
        hoja.cell(fila, 3).number_format = 'yyyy-mm-dd'
    salida = BytesIO()
    libro.save(salida)
    salida.seek(0)
    return FileResponse(salida, as_attachment=True, filename='plantilla-asistencias.xlsx', content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


def cursos_permitidos(usuario):
    cursos = Cursos.objects.filter(estado=1)
    if usuario.id_rol.nombre_rol.strip().lower() == 'docente':
        cursos = cursos.filter(pk__in=Grupos.objects.filter(estado=1, id_docente__estado=1, id_docente__id_usuario=usuario).values('id_curso_id'))
    return cursos


@csrf_exempt
@require_http_methods(['GET', 'POST'])
@requiere_rol('Administrador', 'Docente')
def materiales_panel(request):
    cursos = cursos_permitidos(request.usuario_panel)
    if request.method == 'GET':
        return JsonResponse({'cursos': list(cursos.values('id_curso', 'nombre_curso')),
            'materiales': list(MaterialCurso.objects.filter(curso__in=cursos).values('id', 'curso_id', 'titulo', 'contenido', 'publicado'))})
    material = get_object_or_404(MaterialCurso, pk=request.POST['id'], curso__in=cursos) if request.POST.get('id') else None
    accion = request.POST.get('accion', 'guardar')
    if accion in ('retirar', 'publicar') and material:
        material.publicado = accion == 'publicar'
        material.save(update_fields=['publicado'])
        return JsonResponse({'mensaje': 'Material publicado.' if material.publicado else 'Material retirado. Su historial se conserva.'})
    if accion != 'guardar':
        return JsonResponse({'mensaje': 'Selecciona una operación válida.'}, status=400)
    curso = get_object_or_404(cursos, pk=request.POST.get('curso'))
    titulo = request.POST.get('titulo', '').strip()
    contenido = request.POST.get('contenido', '').strip()
    archivo = request.FILES.get('archivo')
    if not titulo or len(titulo) > 180 or len(contenido) > 20000:
        return JsonResponse({'mensaje': 'Escribe un título de hasta 180 caracteres y contenido de hasta 20 000.'}, status=400)
    ruta = ''
    if archivo:
        extension = Path(archivo.name).suffix.lower()
        if extension not in ('.pdf', '.docx', '.xlsx', '.pptx', '.txt', '.png', '.jpg', '.jpeg') or archivo.size > 10 * 1024 * 1024:
            return JsonResponse({'mensaje': 'Usa PDF, DOCX, XLSX, PPTX, TXT o imágenes de hasta 10 MB.'}, status=400)
        cabecera = archivo.read(8)
        archivo.seek(0)
        firma = {'.pdf': b'%PDF-', '.docx': b'PK', '.xlsx': b'PK', '.pptx': b'PK', '.png': b'\x89PNG', '.jpg': b'\xff\xd8', '.jpeg': b'\xff\xd8'}
        if extension in firma and not cabecera.startswith(firma[extension]):
            return JsonResponse({'mensaje': 'El contenido del archivo no corresponde a su extensión.'}, status=400)
        ruta = default_storage.save(f'materiales/{uuid4().hex}{extension}', archivo)
    try:
        if material:
            material.titulo = titulo
            material.contenido = contenido
            material.curso = curso
            if ruta:
                material.archivo = ruta
            material.save()
        else:
            material = MaterialCurso.objects.create(curso=curso, titulo=titulo, contenido=contenido, archivo=ruta, publicado=True)
    except Exception:
        if ruta:
            default_storage.delete(ruta)
        raise
    return JsonResponse({'mensaje': 'Material publicado para los alumnos inscritos.', 'id': material.pk}, status=201)


@require_GET
@requiere_rol('Administrador', 'Alumno', 'Padre')
def comprobante_pago(request, pago_id):
    from reportlab.pdfgen.canvas import Canvas
    from .models import PadreAlumno
    pagos = Pagos.objects.select_related('id_inscripcion__id_alumno', 'id_inscripcion__id_grupo__id_curso')
    rol = request.usuario_panel.id_rol.nombre_rol.strip().lower()
    if rol in ('alumno', 'alumnos'):
        pagos = pagos.filter(id_inscripcion__id_alumno__id_usuario=request.usuario_panel)
    elif rol == 'padre':
        pagos = pagos.filter(id_inscripcion__id_alumno_id__in=PadreAlumno.objects.filter(padre=request.usuario_panel, estado=1).values('alumno_id'))
    pago = get_object_or_404(pagos, pk=pago_id)
    salida = BytesIO()
    pdf = Canvas(salida)
    pdf.setTitle('Comprobante de pago Montreal')
    alumno = pago.id_inscripcion.id_alumno
    lineas = ['Institución Montreal', 'Comprobante interno de pago (no es factura fiscal)',
        f'Folio: {pago.folio or "MTL-P-" + str(pago.pk)}', f'Fecha: {pago.fecha_pago}',
        f'Alumno: {alumno.nombre} {alumno.apellido_paterno}', f'Matrícula: {alumno.matricula}',
        f'Curso: {pago.id_inscripcion.id_grupo.id_curso.nombre_curso}',
        f'Concepto: {pago.concepto or "Abono"}', f'Importe: {pago.monto} {pago.moneda}',
        f'Método: {pago.metodo_pago or "No indicado"}', f'Estado: {"Activo" if pago.estado == 1 else "Inactivo"}']
    for indice, linea in enumerate(lineas):
        pdf.drawString(45, 790 - indice * 25, linea[:110])
    pdf.save()
    salida.seek(0)
    return FileResponse(salida, as_attachment=True, filename=f'pago-{pago.pk}.pdf', content_type='application/pdf')


@require_GET
def verificar_constancia(request, folio):
    from django.utils import timezone
    certificado = Certificaciones.objects.filter(folio_certificado=folio, estado=1).first()
    vigente = bool(certificado and certificado.url_certificado and
        (not certificado.fecha_vencimiento or certificado.fecha_vencimiento >= timezone.localdate()))
    return JsonResponse({'vigente': vigente, 'folio': folio,
        'curso': certificado.id_inscripcion.id_grupo.id_curso.nombre_curso if certificado else None})
