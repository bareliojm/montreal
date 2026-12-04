from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [('bibliotecaapp', '0003_archivodocente')]

    operations = [migrations.CreateModel(
        name='OfertaCurso',
        fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('clave', models.SlugField(unique=True)),
            ('inscripcion', models.DecimalField(decimal_places=2, default=500, max_digits=10)),
            ('periodicidad', models.CharField(default='mensual', max_length=30)),
            ('publico', models.CharField(max_length=150)),
            ('horarios', models.JSONField(default=list)),
            ('notas', models.TextField(blank=True)),
            ('curso', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='oferta', to='bibliotecaapp.cursos')),
        ],
        options={'db_table': 'ofertas_curso'},
    )]
