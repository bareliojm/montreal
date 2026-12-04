from django.db import models
from django.core.validators import FileExtensionValidator


class PoliticaAcademica(models.Model):
    nombre = models.CharField(max_length=80, default='Montreal')
    asistencia_minima = models.PositiveSmallIntegerField(null=True, blank=True,
        help_text='Pendiente de decisión institucional. Cero permite emitir sin mínimo de asistencia.')

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.asistencia_minima is not None and self.asistencia_minima > 100:
            raise ValidationError('La asistencia debe estar entre 0 y 100.')


class ContratoInscripcion(models.Model):
    def save(self, *args, **kwargs):
        from .finanzas import guardar_contrato
        return guardar_contrato(self, lambda: super(ContratoInscripcion, self).save(*args, **kwargs))

    inscripcion = models.OneToOneField('Inscripciones', on_delete=models.PROTECT)
    colegiatura = models.DecimalField(max_digits=10, decimal_places=2)
    importe_inscripcion = models.DecimalField(max_digits=10, decimal_places=2)
    periodicidad = models.CharField(max_length=20, choices=[('semanal', 'Semanal'), ('mensual', 'Mensual'), ('por curso', 'Por curso')])
    inicio = models.DateField()
    fin = models.DateField()
    creado = models.DateTimeField(auto_now_add=True)


class CargoAcademico(models.Model):
    contrato = models.ForeignKey(ContratoInscripcion, on_delete=models.PROTECT)
    concepto = models.CharField(max_length=100)
    vencimiento = models.DateField()
    importe = models.DecimalField(max_digits=10, decimal_places=2)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['contrato', 'concepto', 'vencimiento'], name='cargo_contrato_concepto_fecha')]


class AjusteFinanciero(models.Model):
    def save(self, *args, **kwargs):
        from .finanzas import guardar_ajuste
        return guardar_ajuste(self, lambda: super(AjusteFinanciero, self).save(*args, **kwargs))

    cargo = models.ForeignKey(CargoAcademico, on_delete=models.PROTECT)
    tipo = models.CharField(max_length=20, choices=[('Descuento', 'Descuento'), ('Cancelacion', 'Cancelación'), ('Devolucion', 'Devolución')])
    importe = models.DecimalField(max_digits=10, decimal_places=2)
    motivo = models.CharField(max_length=255)
    creado = models.DateTimeField(auto_now_add=True)


class EventoAuditoria(models.Model):
    actor = models.ForeignKey('Usuarios', null=True, on_delete=models.PROTECT)
    accion = models.CharField(max_length=20)
    tabla = models.CharField(max_length=80)
    registro = models.CharField(max_length=40)
    detalle = models.JSONField(default=dict, blank=True)
    creado = models.DateTimeField(auto_now_add=True, db_index=True)


class IntentoAcceso(models.Model):
    clave = models.CharField(primary_key=True, max_length=64)
    intentos = models.PositiveIntegerField(default=0)
    desde = models.DateTimeField()


class SeguridadCuenta(models.Model):
    usuario = models.OneToOneField('Usuarios', on_delete=models.PROTECT)
    version = models.PositiveIntegerField(default=0)
    correo_verificado = models.CharField(max_length=100, blank=True)


class EnlaceCuenta(models.Model):
    huella = models.CharField(primary_key=True, max_length=64)
    usuario = models.ForeignKey('Usuarios', on_delete=models.PROTECT)
    proposito = models.CharField(max_length=20)
    correo = models.CharField(max_length=100)
    vence = models.DateTimeField()
    usado = models.BooleanField(default=False)


class TokenRevocado(models.Model):
    huella = models.CharField(primary_key=True, max_length=64)
    vence = models.DateTimeField()

    class Meta:
        db_table = 'tokens_revocados'


class ArchivoDocente(models.Model):
    id = models.AutoField(primary_key=True)
    docente = models.ForeignKey('Docentes', on_delete=models.PROTECT)
    archivo = models.FileField(upload_to='docentes/excel/%Y/%m/')
    nombre = models.CharField(max_length=255)
    seccion = models.CharField(max_length=100)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'archivos_docente'
        ordering = ['-creado', '-pk']


class MaterialCurso(models.Model):
    id = models.AutoField(primary_key=True)
    curso = models.ForeignKey('Cursos', on_delete=models.PROTECT, related_name='materiales')
    titulo = models.CharField(max_length=180)
    contenido = models.TextField(blank=True, help_text='Texto o instrucciones para el alumno.')
    archivo = models.FileField(
        upload_to='materiales/%Y/%m/', blank=True,
        validators=[FileExtensionValidator(['pdf', 'txt', 'png', 'jpg', 'jpeg', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'zip', 'mp4', 'mp3'])],
    )
    publicado = models.BooleanField(default=True)
    orden = models.PositiveIntegerField(default=0)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'materiales_curso'
        ordering = ['orden', 'id']
        verbose_name = 'material de curso'
        verbose_name_plural = 'materiales de cursos'

    def __str__(self):
        return self.titulo


class PadreAlumno(models.Model):
    id = models.AutoField(primary_key=True)
    padre = models.ForeignKey('Usuarios', on_delete=models.PROTECT)
    alumno = models.ForeignKey('Alumnos', on_delete=models.PROTECT)
    parentesco = models.CharField(max_length=30, default='Padre')
    estado = models.IntegerField(default=1)

    class Meta:
        db_table = 'padres_alumnos'
        constraints = [models.UniqueConstraint(fields=['padre', 'alumno'], name='padre_alumno_unico')]


class Alumnos(models.Model):
    id_alumno = models.AutoField(primary_key=True)
    id_usuario = models.OneToOneField('Usuarios', models.DO_NOTHING, db_column='id_usuario', blank=True, null=True)
    matricula = models.CharField(unique=True, max_length=30)
    nombre = models.CharField(max_length=100)
    apellido_paterno = models.CharField(max_length=100)
    apellido_materno = models.CharField(max_length=100, blank=True, null=True)
    fecha_nacimiento = models.DateField(blank=True, null=True)
    sexo = models.CharField(max_length=20, blank=True, null=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    correo = models.CharField(unique=True, max_length=100, blank=True, null=True)
    direccion = models.TextField(blank=True, null=True)
    fecha_registro = models.DateTimeField()
    estado = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'alumnos'


class Asistencias(models.Model):
    id_asistencia = models.AutoField(primary_key=True)
    id_inscripcion = models.ForeignKey('Inscripciones', models.DO_NOTHING, db_column='id_inscripcion')
    fecha = models.DateField()
    estado = models.CharField(max_length=20, blank=True, null=True)
    observaciones = models.TextField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'asistencias'


class Aulas(models.Model):
    id_aula = models.AutoField(primary_key=True)
    nombre_aula = models.CharField(max_length=100)
    capacidad = models.IntegerField(blank=True, null=True)
    ubicacion = models.CharField(max_length=255, blank=True, null=True)
    descripcion = models.TextField(blank=True, null=True)
    estado = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'aulas'


class Calificaciones(models.Model):
    def save(self, *args, **kwargs):
        from .reglas_academicas import guardar_calificacion
        return guardar_calificacion(self, lambda: super(Calificaciones, self).save(*args, **kwargs))

    id_calificacion = models.AutoField(primary_key=True)
    id_evaluacion = models.ForeignKey('Evaluaciones', models.DO_NOTHING, db_column='id_evaluacion')
    id_inscripcion = models.ForeignKey('Inscripciones', models.DO_NOTHING, db_column='id_inscripcion')
    calificacion = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    observaciones = models.TextField(blank=True, null=True)
    fecha_registro = models.DateTimeField()
    estado = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'calificaciones'


class Certificaciones(models.Model):
    def save(self, *args, **kwargs):
        from .reglas_academicas import validar_constancia
        anterior = Certificaciones.objects.filter(pk=self.pk).first() if self.pk else None
        publicando = self.estado == 1 and self.url_certificado and (anterior is None or anterior.estado != 1 or anterior.url_certificado != self.url_certificado)
        if publicando:
            from uuid import uuid4
            resultado = validar_constancia(self.id_inscripcion)
            self.calificacion_final = resultado['calificacion_final']
            if not self.folio_certificado:
                self.folio_certificado = 'MTL-' + uuid4().hex.upper()
            if kwargs.get('update_fields'):
                kwargs['update_fields'] = set(kwargs['update_fields']) | {'calificacion_final', 'folio_certificado'}
        return super().save(*args, **kwargs)

    id_certificacion = models.AutoField(primary_key=True)
    id_inscripcion = models.ForeignKey('Inscripciones', models.DO_NOTHING, db_column='id_inscripcion')
    id_entidad = models.ForeignKey('EntidadesCertificadoras', models.DO_NOTHING, db_column='id_entidad')
    fecha_certificacion = models.DateField(blank=True, null=True)
    fecha_vencimiento = models.DateField(blank=True, null=True)
    calificacion_final = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    folio_certificado = models.CharField(unique=True, max_length=100, blank=True, null=True)
    url_certificado = models.CharField(max_length=255, blank=True, null=True)
    observaciones = models.TextField(blank=True, null=True)
    estado = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'certificaciones'


class Cursos(models.Model):
    id_curso = models.AutoField(primary_key=True)
    nombre_curso = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    duracion_horas = models.IntegerField(blank=True, null=True)
    costo = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    nivel = models.CharField(max_length=50, blank=True, null=True)
    estado = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'cursos'


class OfertaCurso(models.Model):
    id = models.BigAutoField(primary_key=True)
    curso = models.OneToOneField(Cursos, on_delete=models.CASCADE, related_name='oferta')
    clave = models.SlugField(unique=True)
    inscripcion = models.DecimalField(max_digits=10, decimal_places=2, default=500)
    periodicidad = models.CharField(max_length=30, default='mensual')
    publico = models.CharField(max_length=150)
    horarios = models.JSONField(default=list)
    notas = models.TextField(blank=True)

    class Meta:
        db_table = 'ofertas_curso'


class SolicitudInscripcion(models.Model):
    id = models.BigAutoField(primary_key=True)
    alumno = models.ForeignKey(Alumnos, on_delete=models.PROTECT)
    curso = models.ForeignKey(Cursos, on_delete=models.PROTECT)
    horario_preferido = models.CharField(max_length=150, blank=True)
    costo_acordado = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    inscripcion_acordada = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    periodicidad = models.CharField(max_length=30, blank=True)
    creado = models.DateTimeField(auto_now_add=True)
    grupo = models.ForeignKey('Grupos', on_delete=models.PROTECT, null=True, blank=True)
    inscripcion = models.ForeignKey('Inscripciones', on_delete=models.PROTECT, null=True, blank=True)
    estado_solicitud = models.CharField(max_length=20, default='Pendiente')

    class Meta:
        db_table = 'solicitudes_inscripcion'
        constraints = [models.UniqueConstraint(fields=['alumno', 'curso'], name='solicitud_alumno_curso_unico')]


class Dias(models.Model):
    id_dia = models.AutoField(primary_key=True)
    nombre_dia = models.CharField(max_length=20)
    estado = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'dias'


class Docentes(models.Model):
    id_docente = models.AutoField(primary_key=True)
    id_usuario = models.OneToOneField('Usuarios', models.DO_NOTHING, db_column='id_usuario', blank=True, null=True)
    nombre = models.CharField(max_length=100)
    apellido_paterno = models.CharField(max_length=100)
    apellido_materno = models.CharField(max_length=100, blank=True, null=True)
    especialidad = models.CharField(max_length=100, blank=True, null=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    correo = models.CharField(unique=True, max_length=100, blank=True, null=True)
    fecha_contratacion = models.DateField(blank=True, null=True)
    estado = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'docentes'


class EntidadesCertificadoras(models.Model):
    id_entidad = models.AutoField(primary_key=True)
    nombre_entidad = models.CharField(unique=True, max_length=150)
    descripcion = models.TextField(blank=True, null=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    correo = models.CharField(max_length=100, blank=True, null=True)
    sitio_web = models.CharField(max_length=255, blank=True, null=True)
    estado = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'entidades_certificadoras'


class Evaluaciones(models.Model):
    def save(self, *args, **kwargs):
        from .reglas_academicas import guardar_evaluacion
        if self.porcentaje is not None:
            from decimal import Decimal
            self.porcentaje = Decimal(str(self.porcentaje))
        return guardar_evaluacion(self, lambda: super(Evaluaciones, self).save(*args, **kwargs))

    id_evaluacion = models.AutoField(primary_key=True)
    id_grupo = models.ForeignKey('Grupos', models.DO_NOTHING, db_column='id_grupo')
    nombre_evaluacion = models.CharField(max_length=100)
    tipo_evaluacion = models.CharField(max_length=50, blank=True, null=True)
    porcentaje = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    fecha = models.DateField(blank=True, null=True)
    estado = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'evaluaciones'


class Grupos(models.Model):
    id_grupo = models.AutoField(primary_key=True)
    id_curso = models.ForeignKey(Cursos, models.DO_NOTHING, db_column='id_curso')
    id_docente = models.ForeignKey(Docentes, models.DO_NOTHING, db_column='id_docente')
    id_periodo = models.ForeignKey('Periodos', models.DO_NOTHING, db_column='id_periodo')
    nombre_grupo = models.CharField(max_length=100)
    cupo_maximo = models.IntegerField(blank=True, null=True)
    estado = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'grupos'


class Horarios(models.Model):
    id_horario = models.AutoField(primary_key=True)
    id_grupo = models.ForeignKey(Grupos, models.DO_NOTHING, db_column='id_grupo')
    id_dia = models.ForeignKey(Dias, models.DO_NOTHING, db_column='id_dia')
    id_aula = models.ForeignKey(Aulas, models.DO_NOTHING, db_column='id_aula')
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    estado = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'horarios'


class Inscripciones(models.Model):
    def save(self, *args, **kwargs):
        from .reglas_academicas import guardar_inscripcion
        return guardar_inscripcion(self, lambda: super(Inscripciones, self).save(*args, **kwargs))

    id_inscripcion = models.AutoField(primary_key=True)
    id_alumno = models.ForeignKey(Alumnos, models.DO_NOTHING, db_column='id_alumno')
    id_grupo = models.ForeignKey(Grupos, models.DO_NOTHING, db_column='id_grupo')
    fecha_inscripcion = models.DateField()
    estado = models.IntegerField(blank=True, null=True)
    observaciones = models.TextField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'inscripciones'


class Pagos(models.Model):
    id_pago = models.AutoField(primary_key=True)
    id_inscripcion = models.ForeignKey(Inscripciones, models.DO_NOTHING, db_column='id_inscripcion')
    fecha_pago = models.DateField()
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    metodo_pago = models.CharField(max_length=50, blank=True, null=True)
    concepto = models.CharField(max_length=100, blank=True, null=True)
    folio = models.CharField(unique=True, max_length=50, blank=True, null=True)
    moneda = models.CharField(max_length=10, blank=True, null=True)
    estado = models.IntegerField(blank=True, null=True)
    observaciones = models.TextField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'pagos'


class Periodos(models.Model):
    id_periodo = models.AutoField(primary_key=True)
    nombre_periodo = models.CharField(max_length=100)
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    estado = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'periodos'


class Roles(models.Model):
    id_rol = models.AutoField(primary_key=True)
    nombre_rol = models.CharField(max_length=50)
    descripcion = models.CharField(max_length=255, blank=True, null=True)
    estado = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'roles'


class Usuarios(models.Model):
    id_usuario = models.AutoField(primary_key=True)
    id_rol = models.ForeignKey(Roles, models.DO_NOTHING, db_column='id_rol')
    nombre_usuario = models.CharField(max_length=100)
    email = models.CharField(unique=True, max_length=100)
    password_hash = models.CharField(max_length=255)
    estado = models.IntegerField(blank=True, null=True)
    fecha_creacion = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'usuarios'
 
