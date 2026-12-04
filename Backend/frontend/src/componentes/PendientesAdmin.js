import { useEffect, useState } from 'react';
import API from '../api/api';

export default function PendientesAdmin({ seleccionar }) {
    const [datos, setDatos] = useState(null);
    const [error, setError] = useState('');
    const [intento, setIntento] = useState(0);
    useEffect(() => {
        const controller = new AbortController();
        API.get('gestion/pendientes/', { signal: controller.signal, headers: { Authorization: `Bearer ${sessionStorage.getItem('token_panel')}` } })
            .then(({ data }) => { setDatos(data); setError(''); }).catch(() => { if (!controller.signal.aborted) setError('No se pudo revisar la información pendiente.'); });
        return () => controller.abort();
    }, [intento]);
    return <section className="card p-3 mb-4"><div className="d-flex flex-wrap justify-content-between"><h2 className="h5">Información pendiente de completar</h2><button className="btn btn-sm btn-outline-secondary" onClick={() => setIntento(i => i + 1)}>Actualizar revisión</button></div>
        {error && <p role="alert">{error}</p>}
        {datos && <><p>Asistencia mínima: {datos.asistencia_minima ?? 'Sin configurar'}%. Correo: {datos.correo_configurado ? 'Configurado; verificar entrega antes de publicar' : 'Falta activar SMTP'}.</p>
            <ul>{[['notas', 'calificaciones', 'Calificaciones fuera de escala'], ['contratos', 'contratos', 'Inscripciones sin condiciones de pago'], ['perfiles', 'alumnos', 'Perfiles incompletos'], ['periodos', 'periodos', 'Inscripciones posteriores al periodo']].map(([clave, tabla, texto]) => <li key={clave}>{texto}: <strong>{datos[clave].length}</strong>{datos[clave].length > 0 && <> · Identificadores: {datos[clave].join(', ')} <button className="btn btn-link btn-sm" onClick={() => seleccionar(tabla)}>Revisar</button></>}</li>)}</ul>
            <p className="small mb-0">Los contratos históricos requieren importes y fechas confirmados por la institución. Un dato desconocido no equivale a saldo cero.</p>
        </>}
    </section>;
}
