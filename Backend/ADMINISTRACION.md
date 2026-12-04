# Administración y asignaciones

## Sesión y permisos

Los encabezados públicos muestran **Cerrar sesión** mientras exista una cuenta autenticada. Volver a Inicio conserva la sesión. El estado y el rol se obtienen de `GET /api/sesion/`, no de un usuario guardado en localStorage. Los paneles de alumno, padre, docente y administrador comprueban el rol antes de mostrar su contenido; los permisos también se validan en cada operación del servidor.

**Cerrar sesión** llama a `POST /api/logout/`, revoca los tokens de esa sesión en `tokens_revocados`, limpia las credenciales de la pestaña y regresa a Inicio. Una pestaña que conserve una copia del token no puede usarlo después del cierre: el servidor rechaza sus solicitudes. Las pestañas revalidan al recuperar el foco y cada minuto. Un fallo de conexión al cerrar se informa y permite reintentar. Los tokens vencen a las ocho horas; una cuenta desactivada pierde acceso al servidor. Cada inicio nuevo recibe un identificador de sesión diferente.

Las rutas antiguas que consultan información global de alumnos, cuentas, pagos e inscripciones requieren rol Administrador. El catálogo público de cursos y los roles utilizados por el formulario de registro permanecen disponibles.

Aplicación: `venv/Scripts/python.exe Backend/manage.py migrate bibliotecaapp 0006`. Verificación aislada: `venv/Scripts/python.exe Backend/pruebas_sesiones.py`. Frontend: `npm.cmd test -- --watchAll=false --runInBand --runTestsByPath src/contexto/Sesion.test.js`.

Volver a iniciar sesión tras actualizar: el administrador, docente y padre utilizan un token firmado. La autorización de estos paneles se comprueba en el servidor.

## Flujo de asignación

### Registros desde la cuenta del alumno

Los alumnos pueden registrarse a cualquier curso activo aunque aún no exista un grupo abierto. Seleccionan un horario del plan (o queda por acordar cuando el curso no tiene horarios definidos). La tabla `solicitudes_inscripcion` conserva alumno, curso, preferencia de horario, fecha, costo, inscripción y periodicidad vigentes. No se registra ningún pago como realizado.

En **Solicitudes**, el administrador selecciona un grupo del curso y cambia **Estado solicitud** a **Confirmada**. Al guardar se valida disponibilidad y cupo, se crea la inscripción académica y queda visible en **Mis cursos** del alumno. Las solicitudes pendientes se muestran al alumno al volver a entrar a su cuenta. Las confirmadas se administran posteriormente desde **Inscripciones**.

Si ya existen grupos abiertos con cupo, continúa disponible la inscripción directa. Ambos flujos autentican al alumno en el servidor e impiden repetir el mismo registro.

Migración: `venv/Scripts/python.exe Backend/manage.py migrate bibliotecaapp 0005`. Prueba aislada: `venv/Scripts/python.exe Backend/pruebas_inscripcion_curso.py`.

1. **Usuarios**: crear la cuenta y elegir su rol. **Padres de familia** crea cuentas con rol Padre automáticamente.
2. **Alumnos / Docentes**: crear el perfil y seleccionar su cuenta de acceso. Solo se ofrecen cuentas del rol correspondiente y no vinculadas a otro perfil.
3. **Cursos** y **Periodos**: registrar la oferta y sus fechas.
4. **Grupos**: seleccionar curso, docente y periodo.
5. **Horarios**: seleccionar grupo, día y aula; elegir horas de inicio y fin.
6. **Inscripciones**: buscar alumno y grupo en los selectores y elegir fecha con el calendario del navegador.
7. **Evaluaciones**: seleccionar el grupo.
8. **Calificaciones**: seleccionar alumno, su inscripción y una evaluación del mismo grupo.
9. **Padres y alumnos**: vincular cada cuenta de padre con los alumnos que puede consultar.

No se añadió una columna redundante `id_alumno` a `calificaciones`: el alumno se obtiene de `id_inscripcion`. El formulario y la tabla muestran al alumno, y el serializador expone su ID derivado para consultas. Así no se pueden guardar dos alumnos contradictorios en una misma calificación.

Los IDs se conservan internamente y se muestran nombres en las relaciones. Las tablas permiten buscar y ordenar por encabezado. Los formularios también funcionan cuando la tabla está vacía. Las contraseñas no se incluyen en las respuestas del catálogo.

## Visibilidad

- Docentes: solo sus grupos activos, alumnos inscritos, horarios, evaluaciones, calificaciones y asistencias.
- Alumnos: sus inscripciones activas y sus datos académicos y pagos.
- Padres: únicamente los alumnos vinculados mediante relaciones activas en **Padres y alumnos**.
- Las pantallas vuelven a consultar cada 15 segundos y al recuperar el foco. No se envían notificaciones externas.
- Los registros inactivos conservan su historial. Las nuevas opciones de relaciones muestran activos y la selección histórica al editar.

## Base de datos

La migración `0002_padrealumno_padrealumno_padre_alumno_unico` agrega `padres_alumnos` y evita duplicar un vínculo. No modifica las tablas existentes de calificaciones e inscripciones.

Los materiales siguen administrándose desde el administrador de Django, como describe `PANEL_ALUMNO.md`.

## Pruebas

Desde la raíz:

```powershell
.\venv\Scripts\python.exe Backend/manage.py test bibliotecaapp
.\venv\Scripts\python.exe Backend/pruebas_gestion.py
```

La segunda prueba crea una base SQLite en memoria y verifica el flujo completo de asignación y la separación por roles, sin modificar la base real.

Desde `Backend/frontend`:

```powershell
npm.cmd test -- --watchAll=false --runInBand --runTestsByPath src/paginas/adminDatos.test.js
npm.cmd run build
```
