// Agrupa días con las mismas opciones sin convertirlas en una sola jornada.
export default function normalizarHorarios(horarios = []) {
    const porDias = new Map();
    for (const horario of horarios) {
        const dias = (horario.dias || '').trim().replace(/\s+/g, ' ');
        if (!dias || !horario.inicio || !horario.fin) continue;
        const clave = dias.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
        if (!porDias.has(clave)) porDias.set(clave, { dias, horarios: new Map() });
        const inicio = horario.inicio.slice(0, 5);
        const fin = horario.fin.slice(0, 5);
        porDias.get(clave).horarios.set(`${inicio}-${fin}`, { inicio, fin });
    }
    const opciones = new Map();
    for (const grupo of porDias.values()) {
        const horas = [...grupo.horarios.values()].sort((a, b) =>
            a.inicio.localeCompare(b.inicio) || a.fin.localeCompare(b.fin));
        const clave = JSON.stringify(horas);
        if (!opciones.has(clave)) opciones.set(clave, { dias: [], horarios: horas });
        opciones.get(clave).dias.push(grupo.dias);
    }
    return [...opciones.values()];
}
