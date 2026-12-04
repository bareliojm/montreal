from django.db import migrations


INDICES = [
    ('inscripciones', 'mtl_ins_grupo_estado', ['id_grupo', 'estado']),
    ('inscripciones', 'mtl_ins_alumno_estado', ['id_alumno', 'estado']),
    ('calificaciones', 'mtl_nota_ins_eval', ['id_inscripcion', 'id_evaluacion', 'estado']),
    ('asistencias', 'mtl_asis_ins_fecha', ['id_inscripcion', 'fecha']),
    ('horarios', 'mtl_hor_dia_estado', ['id_dia', 'estado']),
    ('pagos', 'mtl_pago_ins_estado', ['id_inscripcion', 'estado']),
]


def agregar(apps, schema_editor):
    conexion = schema_editor.connection
    q = conexion.ops.quote_name
    with conexion.cursor() as cursor:
        for tabla, nombre, campos in INDICES:
            existentes = conexion.introspection.get_constraints(cursor, tabla)
            if nombre not in existentes:
                schema_editor.execute(f'CREATE INDEX {q(nombre)} ON {q(tabla)} ({", ".join(q(c) for c in campos)})')


class Migration(migrations.Migration):
    atomic = False
    dependencies = [('bibliotecaapp', '0007_intentoacceso_politicaacademica_alter_ofertacurso_id_and_more')]
    operations = [migrations.RunPython(agregar, migrations.RunPython.noop, atomic=False)]
