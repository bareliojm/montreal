import { useEffect, useState, useRef } from 'react';
import API from '../api/api';

export default function MaterialesPanel() {
    const [cursos, setCursos] = useState([]);
    const [mensaje, setMensaje] = useState('');
    const [ocupado, setOcupado] = useState(false);
    const [materiales, setMateriales] = useState([]);
    const [revision, setRevision] = useState(0);
    const [editando, setEditando] = useState(null);
    const formulario = useRef(null);
    const headers = () => ({ Authorization: `Bearer ${sessionStorage.getItem('token_panel')}` });
    useEffect(() => {
        const controller = new AbortController();
        API.get('panel/materiales/', { headers: { Authorization: `Bearer ${sessionStorage.getItem('token_panel')}` }, signal: controller.signal })
            .then(({ data }) => { setCursos(data.cursos); setMateriales(data.materiales); })
            .catch(() => { if (!controller.signal.aborted) setMensaje('No se pudieron cargar los cursos. Recarga para volver a intentarlo.'); });
        return () => controller.abort();
    }, [revision]);
    async function publicar(e) {
        e.preventDefault(); const form = e.currentTarget;
        setOcupado(true); setMensaje('');
        try {
            const { data } = await API.post('panel/materiales/', new FormData(form), { headers: headers() });
            setMensaje(data.mensaje); form.reset(); setEditando(null); setRevision(r => r + 1);
        } catch (error) { setMensaje(error.response?.data?.mensaje || 'No se pudo publicar. Intenta nuevamente.'); }
        finally { setOcupado(false); }
    }
    async function visibilidad(material) {
        setOcupado(true);
        try {
            const datos = new FormData(); datos.append('id', material.id); datos.append('accion', material.publicado ? 'retirar' : 'publicar');
            const { data } = await API.post('panel/materiales/', datos, { headers: headers() });
            setMensaje(data.mensaje); setRevision(r => r + 1);
        } catch (error) { setMensaje(error.response?.data?.mensaje || 'No se pudo actualizar el material.'); }
        finally { setOcupado(false); }
    }
    function editar(material) {
        setEditando(material.id);
        const form = formulario.current;
        form.elements.curso.value = material.curso_id;
        form.elements.titulo.value = material.titulo;
        form.elements.contenido.value = material.contenido;
        form.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
    return <section className="card p-4 my-4"><h2 className="h4">Materiales del curso</h2>
        <form ref={formulario} onSubmit={publicar}><fieldset disabled={ocupado}>
            {editando && <input type="hidden" name="id" value={editando} />}
            <label className="d-block">Curso<select name="curso" className="form-select mb-3" required defaultValue=""><option value="">Selecciona un curso</option>{cursos.map(c => <option key={c.id_curso} value={c.id_curso}>{c.nombre_curso}</option>)}</select></label>
            <label className="d-block">Título<input name="titulo" className="form-control mb-3" required maxLength={180} /></label>
            <label className="d-block">Contenido o instrucciones<textarea name="contenido" className="form-control mb-3" maxLength={20000} /></label>
            <label className="d-block">Archivo opcional (máximo 10 MB)<input name="archivo" className="form-control mb-3" type="file" accept=".pdf,.docx,.xlsx,.pptx,.txt,.png,.jpg,.jpeg" /></label>
            <button className="btn btn-primary" disabled={!cursos.length}>{ocupado ? 'Guardando…' : editando ? 'Guardar cambios' : 'Publicar para alumnos inscritos'}</button>
            {editando && <button type="button" className="btn btn-link" onClick={() => { setEditando(null); formulario.current.reset(); }}>Cancelar edición</button>}
        </fieldset><p role="status" aria-live="polite">{mensaje}</p></form>
        <ul className="list-group mt-3">{materiales.map(m => <li className="list-group-item d-flex flex-wrap gap-2 align-items-center" key={m.id}>
            <span>{m.titulo} · {m.publicado ? 'Publicado' : 'Retirado'}</span>
            <button type="button" className="btn btn-sm btn-outline-primary" disabled={ocupado} onClick={() => editar(m)}>Editar</button>
            <button type="button" className="btn btn-sm btn-outline-secondary" disabled={ocupado} onClick={() => visibilidad(m)}>{m.publicado ? 'Retirar' : 'Publicar'}</button>
        </li>)}</ul>
    </section>;
}
