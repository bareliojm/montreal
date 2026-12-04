from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('bibliotecaapp', '0005_solicitudinscripcion')]
    operations = [migrations.CreateModel(name='TokenRevocado', fields=[
        ('huella', models.CharField(primary_key=True, serialize=False, max_length=64)),
        ('vence', models.DateTimeField()),
    ], options={'db_table': 'tokens_revocados'})]
