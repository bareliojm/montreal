import { useEffect } from "react";
import { Link } from "react-router-dom";
import "./MisionVision.css";
import BotonSesion from "../componentes/BotonSesion";

export default function MisionVision() {
    useEffect(() => {
        window.scrollTo(0, 0);
    }, []);

    return (
        <div className="pagina-mision-vision">
            <header className="text-white py-4">
                <div className="container mision-navegacion">
                    <Link to="/" className="text-white text-decoration-none fs-4 fw-bold">Institución Montreal</Link>
                    <nav aria-label="Navegación principal" className="d-flex flex-wrap gap-2">
                        <Link to="/" className="btn btn-outline-light">← Inicio</Link>
                        <BotonSesion />
                    </nav>
                </div>
            </header>

            <main className="container montreal-contenido">
                <section className="mision-portada" aria-labelledby="titulo-mision-vision">
                    <div className="mision-portada-texto">
                        <h1 id="titulo-mision-vision">Misión y visión</h1>
                        <p className="lead mb-0">Educación, idiomas y capacitación para el desarrollo personal y profesional.</p>
                    </div>
                    <div className="mision-emblema">
                        <img src={`${process.env.PUBLIC_URL}/montreal.jpeg`} alt="" width="110" />
                    </div>
                </section>

                {/* Propuesta de redacción basada en las áreas de formación del proyecto. */}
                <div className="mision-principios">
                    <section className="card mision-principio" aria-labelledby="mision">
                        <h2 id="mision">Misión</h2>
                        <p className="mb-0">
                            Brindar educación de calidad en idiomas, tecnología y cultura, fomentando el desarrollo de habilidades prácticas y conocimientos pertinentes para el crecimiento personal y profesional de nuestros estudiantes.
                        </p>
                    </section>
                    <section className="card mision-principio" aria-labelledby="vision">
                        <h2 id="vision">Visión</h2>
                        <p className="mb-0">
                           Ser una institución líder en la enseñanza de idiomas y tecnología, que inspire a sus estudiantes a ser ciudadanos globales, críticos y creativos, capaces de afrontar retos y contribuir positivamente a la sociedad.
                        </p>
                    </section>
                </div>
                <div className="mision-enlaces">
                    <Link to="/cursos" className="btn btn-outline-dark">Explorar cursos</Link>
                    <Link to="/conocer-montreal" className="btn btn-dark">Conocer más sobre Montreal <span aria-hidden="true">→</span></Link>
                </div>
            </main>
            
            <footer className="text-center py-4">Institución Montreal · Educación y capacitación</footer>
        </div>
    );
}
