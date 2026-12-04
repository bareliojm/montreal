export default function imagenCurso(nombre = "") {
    const tema = (nombre || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
    if (/regularizacion/.test(tema)) return `${process.env.PUBLIC_URL}/imagenes/cursos/regularizacion.jpeg`;
    const portadas = [
        ["paquete-ingles-computacion", /paquete.*ingles.*computacion/],
        ["young-learners", /young learners|jovenes aprendices/],
        ["cambridge", /cambridge/],
        ["ingles-niveles", /ingles.*\ba1\b/],
        ["computacion-sabatina", /computacion.*sabat/],
        ["computacion-semanal", /computacion.*semanal/],
        ["computacion-mensual", /computacion/],
        ["ingles-general", /ingles/],
    ];
    const portada = portadas.find(([, patron]) => patron.test(tema))?.[0];
    if (portada) return `${process.env.PUBLIC_URL}/imagenes/cursos/${portada}.png`;
    const categorias = [
        ["idiomas", /ingles|young learners|cambridge|frances|aleman|italiano|idioma|japones|chino|portugues|espanol/],
        ["tecnologia", /tecnolog|programacion|informatica|computacion|excel|office|software|robotica|digital|web/],
        ["arte", /arte|dibujo|pintura|musica|danza|diseno|fotografia|cultura/],
        ["profesional", /profesional|capacitacion|administracion|negocio|contabilidad|liderazgo|marketing|emprendimiento/],
    ];
    const categoria = categorias.find(([, patron]) => patron.test(tema))?.[0] || "general";
    return `${process.env.PUBLIC_URL}/imagenes/cursos/${categoria}.svg`;
}

