import normalizarHorarios from '../utils/normalizarHorarios';

const moneda = valor => Number(valor).toLocaleString('es-MX', {
    style: 'currency', currency: 'MXN'
});

export default function OfertaCurso({ curso, detalle = false }) {
    const oferta = curso.oferta;
    if (!oferta) return null;
    const horarios = normalizarHorarios(oferta.horarios);
    return (
        <div className="mt-3">
            <p className="mb-1"><strong>{moneda(curso.costo)} MXN</strong> · Pago {oferta.periodicidad}</p>
            <p className="mb-1">Inscripción: {moneda(oferta.inscripcion)} MXN</p>
            <p className="mb-2">Dirigido a: {oferta.publico}</p>
            {detalle && horarios.length > 0 && (
                <div className="table-responsive">
                    <table className="table">
                        <caption>Opciones de horario. Consulta disponibilidad y asignación de grupo con la institución.</caption>
                        <thead><tr><th scope="col">Días disponibles</th><th scope="col">Opciones de horario</th></tr></thead>
                        <tbody>{horarios.map((grupo, indice) => (
                            <tr key={indice}>
                                <td>{grupo.dias.join(' o ')}</td>
                                <td><ul className="list-unstyled mb-0">{grupo.horarios.map(horario => (
                                    <li key={`${horario.inicio}-${horario.fin}`} className="text-nowrap">{horario.inicio}–{horario.fin}</li>
                                ))}</ul></td>
                            </tr>
                        ))}</tbody>
                    </table>
                </div>
            )}
            {oferta.notas && <p className="text-muted">{oferta.notas}</p>}
        </div>
    );
}
