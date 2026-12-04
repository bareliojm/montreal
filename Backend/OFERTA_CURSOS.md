# Oferta de Montreal

Fuente: únicamente la fotografía del **plan de cursos** entregada el 5 de noviembre de 2026, por indicación del usuario. No se aplican las promociones ni los horarios del folleto.

Se registran ocho cursos/modalidades: Young Learners, inglés A1–C1, preparación Cambridge, computación mensual entre semana, computación semanal entre semana, computación sabatina, regularización y paquete de inglés y computación. Las tres modalidades de computación separan los importes y periodicidades que aparecen en el plan. Todas tienen inscripción de $500 MXN. La duración total no está especificada.

`bibliotecaapp/oferta_plan.py` contiene la transcripción. `ofertas_curso` guarda público, inscripción, periodicidad y opciones de horario. Estas opciones no crean grupos con docentes, aulas ni periodos inventados. Los grupos reales se asignan desde Administración. Al editar un curso, Administración muestra sus costos y horarios de oferta; el catálogo público los muestra en la ficha del curso.

## Aplicación en otra base

Desde la raíz del proyecto:

```powershell
venv/Scripts/python.exe Backend/manage.py migrate bibliotecaapp 0004
venv/Scripts/python.exe Backend/manage.py reemplazar_oferta
venv/Scripts/python.exe Backend/manage.py reemplazar_oferta --aplicar --respaldo Backend/respaldos
```

La vista previa no escribe. La aplicación crea un respaldo JSON de cursos y ofertas antes del reemplazo y realiza los cambios en una transacción. Elimina cursos anteriores sin dependencias y desactiva los vinculados a grupos o materiales para conservar historial. No modifica alumnos, inscripciones, pagos, calificaciones ni horarios históricos. Repetir el comando conserva los IDs de la oferta nueva; restablece sus datos al plan.

Los respaldos se conservan localmente en `Backend/respaldos`. Contienen los valores previos, incluidos los IDs; sirven para restauración controlada, no deben cargarse indiscriminadamente sobre un catálogo que haya recibido nuevas operaciones.

## Verificación aislada

```powershell
venv/Scripts/python.exe Backend/pruebas_oferta.py
```

Usa SQLite en memoria y verifica vista previa, respaldo, reversión ante fallo, conservación de materiales, repetición sin duplicados, periodicidad semanal y exclusión de cursos inactivos de la API pública.
