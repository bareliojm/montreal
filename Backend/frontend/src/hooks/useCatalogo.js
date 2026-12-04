import { useEffect, useState } from "react";
import API from "../api/api";

// El catálogo se consulta de nuevo en cada visita; no depende de una sesión
// ni de datos guardados temporalmente en el navegador.
export default function useCatalogo(intento = 0) {
    const [filas, setFilas] = useState([]);
    const [estado, setEstado] = useState("cargando");

    useEffect(() => {
        let activo = true;
        let controller;
        let temporizador;
        let fallos = 0;
        const cargar = async () => {
            clearTimeout(temporizador);
            controller?.abort();
            const actual = new AbortController();
            controller = actual;
            try {
                const { data } = await API.get("cursos-completos/", { signal: actual.signal });
                if (!activo || actual.signal.aborted) return;
                if (!Array.isArray(data) || data.some(c => !c || c.id_curso == null)) {
                    throw new Error("Respuesta de catálogo no válida");
                }
                setFilas(data);
                setEstado("listo");
                fallos = 0;
            } catch {
                if (!activo || actual.signal.aborted) return;
                setEstado("error");
                fallos += 1;
                temporizador = setTimeout(cargar, Math.min(10000 * fallos, 60000));
            }
        };
        const alVolver = () => {
            if (document.visibilityState === "visible") cargar();
        };
        setEstado("cargando");
        cargar();
        window.addEventListener("online", cargar);
        window.addEventListener("focus", cargar);
        document.addEventListener("visibilitychange", alVolver);
        return () => {
            activo = false;
            clearTimeout(temporizador);
            controller?.abort();
            window.removeEventListener("online", cargar);
            window.removeEventListener("focus", cargar);
            document.removeEventListener("visibilitychange", alVolver);
        };
    }, [intento]);

    return { filas, estado };
}
