"""Recorrido real con Edge sin usar el perfil del usuario ni la base Montreal."""
import os
import sys
import json
import re
import threading
import subprocess
import time
import urllib.request
import urllib.error
from tempfile import TemporaryDirectory
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from datetime import date, time as hora

BASE = Path(__file__).resolve().parent
FRONT = BASE / 'frontend' / 'build'
SALIDA = BASE.parent / 'reportes' / 'pruebas-navegador'
SALIDA.mkdir(parents=True, exist_ok=True)
temporal = TemporaryDirectory(prefix='montreal-browser-')
os.environ['DJANGO_SETTINGS_MODULE'] = 'Backend.settings_pruebas'
os.environ['MONTREAL_TEST_DATABASE'] = str(Path(temporal.name) / 'prueba.sqlite3')
os.environ['MONTREAL_TEST_MEDIA'] = str(Path(temporal.name) / 'materiales')
import django
django.setup()
from django.apps import apps
from django.db import connection, connections
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from bibliotecaapp import models as m
with connection.schema_editor() as editor:
    for modelo in apps.get_app_config('bibliotecaapp').get_models():
        editor.create_model(modelo)
clave = 'PruebaMontreal123!'
cuentas = {}
for rol in ['Administrador', 'Docente', 'Alumno', 'Padre']:
    tipo = m.Roles.objects.create(nombre_rol=rol, estado=1)
    cuentas[rol] = m.Usuarios.objects.create(id_rol=tipo, nombre_usuario='Prueba ' + rol, email=rol.lower()+'@example.test', password_hash=make_password(clave), estado=1, fecha_creacion=timezone.now())
alumno = m.Alumnos.objects.create(id_usuario=cuentas['Alumno'], nombre='Ana', apellido_paterno='Prueba', matricula='WEB-001', estado=1, fecha_registro=timezone.now())
docente = m.Docentes.objects.create(id_usuario=cuentas['Docente'], nombre='Luis', apellido_paterno='Prueba', estado=1)
m.PadreAlumno.objects.create(padre=cuentas['Padre'], alumno=alumno)
curso = m.Cursos.objects.create(nombre_curso='Curso navegador', descripcion='Curso para comprobar el recorrido completo.', costo=100, estado=1)
periodo = m.Periodos.objects.create(nombre_periodo='Periodo de prueba', fecha_inicio=date.today(), fecha_fin=date.today(), estado=1)
grupo = m.Grupos.objects.create(id_curso=curso, id_docente=docente, id_periodo=periodo, nombre_grupo='Grupo WEB', cupo_maximo=10, estado=1)
dia = m.Dias.objects.create(nombre_dia=['Lunes','Martes','Miércoles','Jueves','Viernes','Sábado','Domingo'][date.today().weekday()], estado=1)
aula = m.Aulas.objects.create(nombre_aula='Aula WEB', estado=1)
m.Horarios.objects.create(id_grupo=grupo, id_dia=dia, id_aula=aula, hora_inicio=hora(9), hora_fin=hora(10), estado=1)
m.PoliticaAcademica.objects.create(asistencia_minima=80)
entidad = m.EntidadesCertificadoras.objects.create(nombre_entidad='Montreal prueba', estado=1)

class ServidorFrontend(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass
    def proxy(self):
        cuerpo = self.rfile.read(int(self.headers.get('Content-Length', '0'))) or None
        headers = {k: v for k, v in self.headers.items() if k.lower() not in ('host', 'connection', 'content-length')}
        req = urllib.request.Request('http://127.0.0.1:8101' + self.path, data=cuerpo, headers=headers, method=self.command)
        try:
            response = urllib.request.urlopen(req, timeout=20)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            contenido = response.read()
            self.send_response(response.status)
            for k, v in response.headers.items():
                if k.lower() not in ('connection', 'transfer-encoding', 'content-length'):
                    self.send_header(k, v)
            self.send_header('Content-Length', str(len(contenido)))
            self.end_headers()
            self.wfile.write(contenido)
    def do_GET(self):
        if self.path.startswith('/api/'):
            return self.proxy()
        if not Path(self.translate_path(self.path)).is_file():
            self.path = '/index.html'
        return super().do_GET()
    do_POST = proxy
    do_PUT = proxy
    do_DELETE = proxy

servidor = ThreadingHTTPServer(('127.0.0.1', 3101), partial(ServidorFrontend, directory=str(FRONT)))
threading.Thread(target=servidor.serve_forever, daemon=True).start()
log = (Path(temporal.name) / 'servidor.log').open('w', encoding='utf-8')
backend = subprocess.Popen([sys.executable, str(BASE/'manage.py'), 'runserver', '127.0.0.1:8101', '--noreload', '--settings=Backend.settings_pruebas'], env=os.environ.copy(), stdout=log, stderr=log, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
try:
    for intento in range(50):
        try:
            urllib.request.urlopen('http://127.0.0.1:8101/api/cursos/', timeout=1).close()
            break
        except (OSError, urllib.error.URLError):
            time.sleep(.2)
    from playwright.sync_api import sync_playwright, expect
    with sync_playwright() as p:
        navegador = p.chromium.launch(channel='msedge', headless=True)
        contexto = navegador.new_context(viewport={'width': 1440, 'height': 1000}, accept_downloads=True)
        pagina = contexto.new_page()
        errores = []
        pagina.on('pageerror', lambda e: errores.append(str(e)))
        def entrar(rol, ruta):
            pagina.goto('http://127.0.0.1:3101/login')
            pagina.get_by_placeholder('ejemplo@correo.com').fill(cuentas[rol].email)
            pagina.get_by_placeholder('Ingresa tu contraseña').fill(clave)
            pagina.get_by_role('button', name=re.compile('Entrar a mi cuenta')).click()
            pagina.wait_for_url('**/' + ruta)
        def salir():
            pagina.get_by_role('button', name='Cerrar sesión', exact=True).first.click()
            pagina.wait_for_url('http://127.0.0.1:3101/')
        def api(ruta, datos):
            token = pagina.evaluate("sessionStorage.getItem('token_panel')")
            r = contexto.request.post('http://127.0.0.1:3101/api/' + ruta, data=datos, headers={'Authorization':'Bearer '+token})
            assert r.ok, (ruta, r.status, r.text())
            return r.json()
        pagina.goto('http://127.0.0.1:3101/')
        expect(pagina.get_by_role('button', name='Registrarse', exact=True)).to_be_visible()
        pagina.get_by_role('button', name=re.compile('Ver cursos')).first.click()
        expect(pagina.get_by_text('Curso navegador', exact=True)).to_be_visible()
        entrar('Alumno', 'alumno')
        pagina.goto(f'http://127.0.0.1:3101/alumno/cursos/{curso.pk}')
        pagina.get_by_role('button', name='Inscribirme', exact=True).click()
        expect(pagina.get_by_text('Inscripción exitosa.', exact=True)).to_be_visible()
        salir()
        entrar('Administrador', 'admin')
        inscripcion = m.Inscripciones.objects.get(id_alumno=alumno)
        api('gestion/contratos/', {'inscripcion': inscripcion.pk, 'colegiatura':'100', 'importe_inscripcion':'0', 'periodicidad':'por curso','inicio':str(date.today()), 'fin':str(date.today())})
        api('gestion/pagos/', {'id_inscripcion':inscripcion.pk,'fecha_pago':str(date.today()),'monto':'100','moneda':'MXN','metodo_pago':'Efectivo','concepto':'Curso de prueba','estado':1})
        evaluacion = api('gestion/evaluaciones/', {'id_grupo':grupo.pk,'nombre_evaluacion':'Final WEB','porcentaje':'100','estado':1})['id']
        pagina.reload()
        expect(pagina.get_by_role('heading', name='Información pendiente de completar')).to_be_visible()
        pagina.screenshot(path=str(SALIDA/'administrador.png'), full_page=True)
        salir()
        entrar('Docente', 'docente')
        api('docente/crud/calificaciones/', {'id_inscripcion':inscripcion.pk,'id_evaluacion':evaluacion,'calificacion':'9','observaciones':'Prueba completa'})
        api('docente/crud/asistencias/', {'id_inscripcion':inscripcion.pk,'fecha':str(date.today()),'estado':'Presente'})
        pagina.get_by_role('button', name='Descargar plantilla de asistencias').scroll_into_view_if_needed()
        with pagina.expect_download() as descarga:
            pagina.get_by_role('button', name='Descargar plantilla de asistencias').click()
        assert descarga.value.suggested_filename.endswith('.xlsx')
        pagina.screenshot(path=str(SALIDA/'docente.png'), full_page=True)
        salir()
        entrar('Administrador', 'admin')
        certificado = api('gestion/certificaciones/', {'id_inscripcion':inscripcion.pk, 'id_entidad':entidad.pk, 'fecha_certificacion':str(date.today()),'estado':1})['id']
        token = pagina.evaluate("sessionStorage.getItem('token_panel')")
        from io import BytesIO
        from reportlab.pdfgen.canvas import Canvas
        pdf = BytesIO(); canvas = Canvas(pdf); canvas.drawString(50,750,'Constancia de prueba Montreal'); canvas.save()
        r = contexto.request.post(f'http://127.0.0.1:3101/api/gestion/constancias/{certificado}/archivo/', headers={'Authorization':'Bearer '+token}, multipart={'archivo': {'name':'prueba.pdf', 'mimeType':'application/pdf', 'buffer':pdf.getvalue()}})
        assert r.ok, r.text()
        salir()
        entrar('Alumno', 'alumno')
        expect(pagina.get_by_text(re.compile('Resultado final.*9.00.*Aprobado'))).to_be_visible()
        with pagina.expect_download() as descarga:
            pagina.get_by_role('button', name='Descargar PDF', exact=True).click()
        assert descarga.value.suggested_filename.endswith('.pdf')
        for ancho in (390, 768, 1440):
            pagina.set_viewport_size({'width':ancho,'height':900})
            pagina.screenshot(path=str(SALIDA/f'alumno-{ancho}.png'), full_page=True)
            assert pagina.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'), f'Desbordamiento del panel alumno: {ancho}'
        salir()
        entrar('Padre', 'padre')
        expect(pagina.get_by_text('Panel de padres de familia', exact=True)).to_be_visible()
        expect(pagina.get_by_role('heading', name='Curso navegador', exact=True)).to_be_visible()
        pagina.goto('http://127.0.0.1:3101/admin')
        pagina.wait_for_url('**/padre')
        salir()
        pagina.goto('http://127.0.0.1:3101/alumno')
        pagina.wait_for_url('**/login')
        pagina.get_by_role('button', name='Recuperar contraseña', exact=True).click()
        pagina.wait_for_url('**/cuenta')
        expect(pagina.get_by_role('heading', name='Seguridad de tu cuenta')).to_be_visible()
        assert not errores, errores
        navegador.close()
    (SALIDA/'resultado.json').write_text(json.dumps({'estado':'OK','roles':['Administrador','Docente','Alumno','Padre'],'anchos_alumno':[390,768,1440],'errores_javascript':errores}, indent=2), encoding='utf-8')
    print('OK: navegador, cuatro roles, inscripción, pago, calificación, asistencia, constancia, descargas y permisos.')
finally:
    backend.terminate(); backend.wait(timeout=15)
    servidor.shutdown(); servidor.server_close()
    log.close(); connections.close_all(); temporal.cleanup()
