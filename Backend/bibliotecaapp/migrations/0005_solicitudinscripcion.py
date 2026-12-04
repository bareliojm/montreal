from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [('bibliotecaapp', '0004_ofertacurso')]
    operations = [migrations.CreateModel(
        name='SolicitudInscripcion',
        fields=[
            ('id', models.BigAutoField(primary_key=True, serialize=False)),
            ('horario_preferido', models.CharField(blank=True, max_length=150)),
            ('costo_acordado', models.DecimalField(blank=True, null=True, decimal_places=2, max_digits=10)),
            ('inscripcion_acordada', models.DecimalField(blank=True, null=True, decimal_places=2, max_digits=10)),
            ('periodicidad', models.CharField(blank=True, max_length=30)),
            ('creado', models.DateTimeField(auto_now_add=True)),
            ('estado_solicitud', models.CharField(default='Pendiente', max_length=20)),
            ('alumno', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='bibliotecaapp.alumnos')),
            ('curso', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='bibliotecaapp.cursos')),
            ('grupo', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='bibliotecaapp.grupos')),
            ('inscripcion', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='bibliotecaapp.inscripciones')),
        ],
        options={'db_table': 'solicitudes_inscripcion'},
    ), migrations.AddConstraint(
        model_name='solicitudinscripcion',
        constraint=models.UniqueConstraint(fields=('alumno', 'curso'), name='solicitud_alumno_curso_unico'),
    )]
