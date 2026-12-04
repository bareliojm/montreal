import PiePagina from "../componentes/PiePagina";

import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import useCatalogo from "../hooks/useCatalogo";
import imagenCurso from "../utils/imagenCurso";
import OfertaCurso from "../componentes/OfertaCurso";
import "../componentes/TarjetaCurso.css";
import BotonSesion from "../componentes/BotonSesion";

function Cursos() {
    const navigate = useNavigate();
    const [intento, setIntento] = useState(0);
    const { filas, estado } = useCatalogo(intento);
    const cursos = [...new Map(filas.map(curso => [curso.id_curso, curso])).values()];



    return (
        <div className="montreal-con-pie"
            style={{
                minHeight: "100vh",
                backgroundColor: "#e5eee5",
                color: "#294538"
            }}
        >
            <header
                style={{
                    backgroundColor: "#173b32",
                    color: "#ffffff",
                    padding: "20px 0"
                }}
            >
                <div className="container d-flex justify-content-between align-items-center flex-wrap gap-3">
                    <div className="d-flex align-items-center gap-3">
                        <img
                            src="/montreal.jpeg"
                            alt="Logo Institución Montreal"
                            style={{
                                width: "55px",
                                height: "55px",
                                objectFit: "contain",
                                backgroundColor: "#ffffff",
                                borderRadius: "10px",
                                padding: "4px"
                            }}
                        />

                        <div>
                            <h1 className="h4 fw-bold mb-1">
                                Catálogo de cursos
                            </h1>
                            <p className="mb-0" style={{ color: "#dcebdc" }}>
                                Institución Montreal
                            </p>
                        </div>
                    </div>

                    <button
                        className="btn rounded-pill px-4"
                        style={{
                            backgroundColor: "#d9ead7",
                            color: "#244c37"
                        }}
                        onClick={() => navigate("/")}
                    >
                        ← Volver al inicio
                    </button>
                    <BotonSesion />
                </div>
            </header>

            <section className="container montreal-contenido">
                <div className="mb-4">
                    <h2 className="fw-bold">Nuestros cursos</h2>
                    <p style={{ color: "#60796a" }}>
                        Explora las opciones de formación disponibles
                        en Institución Montreal.
                    </p>
                </div>

                {estado === "cargando" && (
                    <p role="status">Cargando cursos...</p>
                )}

                {estado === "error" && (
                    <div role="alert" className="card p-4">
                        <p>No se pudo conectar con el servicio de cursos. Comprueba la conexión y que el servidor de Montreal esté encendido. Se reintentará automáticamente.</p>
                        <button
                            className="btn btn-success"
                            onClick={() => setIntento(valor => valor + 1)}
                        >
                            Reintentar
                        </button>
                    </div>
                )}

                {estado === "listo" && cursos.length === 0 && (
                    <div className="card p-4">
                        <h3 className="h5">Todavía no hay cursos disponibles</h3>
                        <p className="mb-0">
                            Los cursos aparecerán aquí cuando estén
                            disponibles en el sistema.
                        </p>
                    </div>
                )}

                {estado === "listo" && cursos.length > 0 && (
                    <div className="cursos-cuadricula catalogo-horizontal">
                        {cursos.map(curso => (
                            <div
                                className="col-12 col-md-6 col-lg-4"
                                key={curso.id_curso}
                            >
                                <article
                                    className="card tarjeta-curso h-100 shadow-sm"
                                    style={{
                                        borderRadius: "18px",
                                        overflow: "hidden",
                                        backgroundColor: "#f0f5e9",
                                        border: "1px solid #cbdccb"
                                    }}
                                >
                                    <img
                                        src={imagenCurso(curso.nombre_curso)}
                                        alt={`Ilustración del curso ${curso.nombre_curso}`}
                                        className="tarjeta-curso-imagen"
                                        loading="lazy"
                                    />

                                    <div className="card-body p-4">
                                        {curso.nivel && (
                                            <span
                                                className="badge mb-2"
                                                style={{
                                                    backgroundColor: "#d9ead7",
                                                    color: "#244c37"
                                                }}
                                            >
                                                {curso.nivel}
                                            </span>
                                        )}

                                        <h3 className="h5 fw-bold">
                                            {curso.nombre_curso}
                                        </h3>

                                        <p style={{ color: "#60796a" }}>
                                            {curso.descripcion ||
                                                "Consulta la información de este curso."}
                                        </p>

                                        <OfertaCurso curso={curso} />
                                        <Link
                                            className="btn btn-dark rounded-pill"
                                            style={{
                                                backgroundColor: "#236b49",
                                                color: "#ffffff"
                                            }}
                                            to={`/cursos/${curso.id_curso}`}
                                        >
                                            Ver curso →
                                        </Link>
                                    </div>
                                </article>
                            </div>
                        ))}
                    </div>
                )}
            </section>
            <PiePagina />
        </div>
    );
}

export default Cursos;
