import { useEffect, useState } from 'react';
import API from '../api/api';

export default function MiPerfil() {
    const [perfil, setPerfil] = useState(null);
    const [mensaje, setMensaje] = useState('');
    const [ocupado, setOcupado] = useState(false);
    const headers = () => ({ Authorization: `Bearer ${sessionStorage.getItem('token_alumno')}` });
    useEffect(() => {
        const controller = new AbortController();
        API.get('alumno/perfil/', { signal: controller.signal, headers: { Authorization: `Bearer ${sessionStorage.getItem('token_alumno')}` } })
            .then(({ data }) => setPerfil(data.perfil)).catch(() => { if (!controller.signal.aborted) setMensaje('No se pudo cargar tu perfil. Recarga la página para intentarlo nuevamente.'); });
        return () => controller.abort();
    }, []);
    async function guardar(e) {
        e.preventDefault(); setOcupado(true);
        try { const { data } = await API.put('alumno/perfil/', perfil, { headers: headers() }); setMensaje(data.mensaje); }
        catch (error) { setMensaje(error.response?.data?.mensaje || 'No se pudo guardar. Intenta nuevamente.'); }
        finally { setOcupado(false); }
    }
    if (!perfil) return <p role="status">{mensaje || 'Cargando perfil…'}</p>;
    return <details className="card p-3 mb-4" open={!perfil.nombre || !perfil.apellido_paterno}><summary>Mis datos personales</summary>
        <p>Escribe tu nombre y apellidos por separado para que aparezcan correctamente en los documentos.</p>
        <form onSubmit={guardar}><fieldset disabled={ocupado} className="row g-3">
            {Object.entries({ nombre: 'Nombre(s)', apellido_paterno: 'Primer apellido', apellido_materno: 'Segundo apellido (opcional)', telefono: 'Teléfono (opcional)' }).map(([campo, etiqueta]) => <label key={campo} className="col-md-6">{etiqueta}<input className="form-control" required={['nombre', 'apellido_paterno'].includes(campo)} maxLength={campo === 'telefono' ? 10 : 100} inputMode={campo === 'telefono' ? 'numeric' : 'text'} pattern={campo === 'telefono' ? '[0-9]{10}' : undefined} value={perfil[campo]} onChange={e => setPerfil({ ...perfil, [campo]: e.target.value })} /></label>)}
            <div><button className="btn btn-primary">{ocupado ? 'Guardando…' : 'Guardar mis datos'}</button></div>
        </fieldset><p role="status">{mensaje}</p></form>
    </details>;
}
