export default function CargosCurso({ cuenta }) {
    if (!cuenta?.cargos) return null;
    return <details className="my-3"><summary>Consultar cargos y abonos aplicados</summary>
        <p>Vencido: ${cuenta.saldo_vencido} MXN · Por vencer: ${cuenta.saldo_por_vencer} MXN · A favor: ${cuenta.a_favor} MXN.</p>
        <p className="small">Los abonos se aplican por fecha a los cargos más antiguos. Los descuentos y devoluciones se incluyen en el cálculo.</p>
        <div className="table-responsive"><table className="table"><caption>Detalle de cargos del contrato</caption><thead><tr>{['Concepto', 'Vencimiento', 'Importe', 'Descuento', 'Saldo', 'Estado', 'Abonos aplicados'].map(t => <th scope="col" key={t}>{t}</th>)}</tr></thead>
            <tbody>{cuenta.cargos.map(c => <tr key={c.id}><th scope="row">{c.concepto}</th><td>{c.vencimiento}</td><td>${c.importe}</td><td>${c.descuento}</td><td>${c.saldo}</td><td>{c.estado}</td><td>{c.aplicaciones.map(a => `Pago ${a.id_pago}: $${a.importe}`).join(' · ') || 'Sin abonos'}</td></tr>)}</tbody>
        </table></div>
    </details>;
}
