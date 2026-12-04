import { useLayoutEffect, useRef } from "react";
import { useLocation } from "react-router-dom";

const paletas = [
    ["#187343", "#153f31", "#edf4ee", "#dfeee3", "#abcbb6", "#185036"],
    ["#086b91", "#123e59", "#edf5fb", "#dbeef8", "#a7cadc", "#165978"],
    ["#d41428", "#920f20", "#fcf0f1", "#f5dfe2", "#dfb0b6", "#b51023"],
    ["#783e91", "#402951", "#f5eff9", "#eadcf2", "#cbb1d9", "#66377b"],
];
const variables = ["principal", "oscuro", "fondo", "suave", "borde", "titulo"];

export default function TemaPagina() {
    const { pathname } = useLocation();
    const visita = useRef(null);
    useLayoutEffect(() => {
        // Evita avanzar dos veces cuando React repite el efecto en desarrollo.
        if (visita.current?.ruta !== pathname) {
            let anterior = visita.current?.indice ?? -1;
            try {
                const guardado = sessionStorage.getItem("montreal-ultima-paleta");
                if (/^[0-4]$/.test(guardado || "")) anterior = Number(guardado);
            } catch { /* La navegación funciona también sin almacenamiento. */ }
            const indice = (anterior + 1) % paletas.length;
            visita.current = { ruta: pathname, indice };
            try {
                sessionStorage.setItem("montreal-ultima-paleta", String(indice));
            } catch { /* Conserva la paleta durante esta visita. */ }
        }
        document.documentElement.dataset.paginaMontreal = pathname.split("/")[1] || "inicio";
        const paleta = paletas[visita.current.indice];
        if (pathname === "/") {
            variables.forEach((v, i) => document.documentElement.style.setProperty(`--pagina-${v}`, paleta[i]));
        }
        return () => {
            delete document.documentElement.dataset.paginaMontreal;
            variables.forEach(v => document.documentElement.style.removeProperty(`--pagina-${v}`));
        };
    }, [pathname]);
    return null;
}
