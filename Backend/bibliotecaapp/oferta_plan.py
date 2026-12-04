"""Transcripción del plan de cursos proporcionado el 5 de noviembre de 2026.

No incluye promociones ni horarios del folleto publicitario.
Los horarios son opciones de oferta, no asignaciones de docente/aula/periodo.
"""


def horario(dias, inicio, fin):
    return {'dias': dias, 'inicio': inicio, 'fin': fin}


ENTRE_SEMANA = [
    horario(dias, inicio, fin)
    for dias in ['Lunes y miércoles', 'Martes y jueves']
    for inicio, fin in [('09:00', '11:00'), ('11:00', '13:00'),
                        ('13:00', '15:00'), ('16:00', '18:00'), ('18:00', '20:00')]
]
PUBLICO = 'Niños, adolescentes y adultos'
CURSOS = [
    dict(clave='young-learners', nombre='Young Learners', nivel='Infantil', costo='1200.00',
         publico='Niños de 3 a 8 años', descripcion='Inglés para niños de 3 a 8 años.',
         horarios=[horario('Martes y jueves', '16:00', '17:30')]),
    dict(clave='ingles-a1-c1', nombre='Inglés A1, A2, B1, B2 y C1', nivel='A1, A2, B1, B2, C1', costo='1200.00',
         publico=PUBLICO, descripcion='Cursos de inglés en los niveles A1, A2, B1, B2 y C1.',
         horarios=ENTRE_SEMANA + [horario('Sábados', '10:00', '13:00')]),
    dict(clave='cambridge', nombre='Preparación para certificaciones Cambridge', nivel='Preparación para certificación',
         costo='1800.00', publico=PUBLICO, descripcion='Preparación para certificaciones Cambridge.',
         horarios=[], notas='Horarios diversos. Se abren grupos bajo demanda.'),
    dict(clave='computacion-mensual', nombre='Computación entre semana — mensual', nivel='General',
         costo='1500.00', publico=PUBLICO, descripcion='Computación en modalidad de pago mensual entre semana.',
         horarios=ENTRE_SEMANA),
    dict(clave='computacion-semanal', nombre='Computación entre semana — semanal', nivel='General',
         costo='1200.00', periodicidad='semanal', publico=PUBLICO,
         descripcion='Computación en modalidad de pago semanal, según el plan de cursos.',
         horarios=ENTRE_SEMANA,
         notas='El plan indica $1,200 semanales. Consultar con la institución la modalidad aplicable.'),
    dict(clave='computacion-sabatina', nombre='Computación sabatina', nivel='General', costo='1200.00',
         publico=PUBLICO, descripcion='Clases de computación los sábados, con pago mensual.',
         horarios=[horario('Sábados', '09:00', '12:00'), horario('Sábados', '12:00', '15:00')]),
    dict(clave='regularizacion', nombre='Clases de regularización de cualquier materia', nivel='General',
         costo='1200.00', publico=PUBLICO, descripcion='Clases de regularización de cualquier materia.',
         horarios=[], notas='Horarios a definir.'),
    dict(clave='paquete-ingles-computacion', nombre='Paquete de inglés y computación', nivel='General',
         costo='1800.00', publico=PUBLICO, descripcion='Paquete de clases de inglés y computación.',
         horarios=[], notas='Horarios a definir.'),
]
