
import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import API from "../api/api";
import PiePagina from "../componentes/PiePagina";
import BotonSesion from "../componentes/BotonSesion";
import "./Inicio.css";

export default function Cuenta() {
    const [params] = useSearchParams();

    const token = params.get("token");

    const [correo, setCorreo] = useState("");
    const [proposito, setProposito] = useState(
        params.get("proposito") || "recuperar"
    );

    const [password, setPassword] = useState("");
    const [confirmar, setConfirmar] = useState("");

    const [mensaje, setMensaje] = useState("");
    const [ocupado, setOcupado] = useState(false);
    const [terminado, setTerminado] = useState(false);

    useEffect(() => {
        window.scrollTo(0, 0);
    }, []);

    async function enviar(e) {
        e.preventDefault();

        setOcupado(true);
        setMensaje("");

        try {
            const { data } = await API.post(
                token ? "cuenta/confirmar/" : "cuenta/enlace/",
                token
                    ? {
                        token,
                        password,
                        confirmar
                    }
                    : {
                        correo,
                        proposito
                    }
            );

            setMensaje(
                data.mensaje || "La operación se realizó correctamente."
            );

            setTerminado(!!token);

        } catch (error) {
            setMensaje(
                error.response?.data?.mensaje ||
                "No se pudo conectar. Intenta nuevamente."
            );
        } finally {
            setOcupado(false);
        }
    }

    return (
        <div className="pagina-cuenta">

            {/* ENCABEZADO */}
            <header className="text-white py-4">
                <div className="container d-flex justify-content-between align-items-center flex-wrap gap-3">

                    <Link
                        to="/"
                        className="text-white text-decoration-none fs-4 fw-bold"
                    >
                        Institución Montreal
                    </Link>

                    <Link
                        to="/"
                        className="btn btn-outline-light rounded-pill"
                    >
                        ← Volver al inicio
                    </Link>

                    <BotonSesion />

                </div>
            </header>

            {/* CONTENIDO PRINCIPAL */}
            <main
                className="container montreal-contenido cuenta-contenido"
            >

                <section className="card cuenta-ficha shadow-sm border-0 p-3 p-md-4">

                    <div className="cuenta-intro text-center">

                        <img
                            src={`${process.env.PUBLIC_URL}/montreal.jpeg`}
                            alt="Logotipo de Institución Montreal"
                            width="110"
                            className="img-fluid mb-3 rounded-3"
                        />

                        <p className="text-uppercase fw-bold mb-2">
                            Seguridad y acceso
                        </p>

                        <h1 className="fw-bold">
                            Seguridad de tu cuenta
                        </h1>

                        <p className="text-muted">
                            Administra la recuperación de tu contraseña
                            y la verificación de tu correo electrónico.
                        </p>

                    </div>

                    <form onSubmit={enviar}>

                        {!token && (
                            <>
                                <label
                                    htmlFor="proposito"
                                    className="form-label fw-semibold"
                                >
                                    Operación
                                </label>

                                <select
                                    id="proposito"
                                    className="form-select mb-3"
                                    value={proposito}
                                    onChange={(e) =>
                                        setProposito(e.target.value)
                                    }
                                >
                                    <option value="recuperar">
                                        Recuperar contraseña
                                    </option>

                                    <option value="verificar">
                                        Verificar correo electrónico
                                    </option>
                                </select>

                                <label
                                    htmlFor="correo-cuenta"
                                    className="form-label fw-semibold"
                                >
                                    Correo electrónico
                                </label>

                                <input
                                    id="correo-cuenta"
                                    className="form-control mb-3"
                                    type="email"
                                    placeholder="ejemplo@correo.com"
                                    required
                                    autoComplete="email"
                                    value={correo}
                                    onChange={(e) =>
                                        setCorreo(e.target.value)
                                    }
                                />
                            </>
                        )}

                        {token && proposito === "recuperar" && (
                            <>
                                <p className="text-muted">
                                    La contraseña debe tener de 10 a 128
                                    caracteres, incluyendo mayúscula,
                                    minúscula, número y símbolo, sin espacios.
                                </p>

                                <label
                                    htmlFor="nueva"
                                    className="form-label fw-semibold"
                                >
                                    Nueva contraseña
                                </label>

                                <input
                                    id="nueva"
                                    className="form-control mb-3"
                                    type="password"
                                    autoComplete="new-password"
                                    required
                                    minLength={10}
                                    maxLength={128}
                                    value={password}
                                    onChange={(e) =>
                                        setPassword(e.target.value)
                                    }
                                />

                                <label
                                    htmlFor="confirmar"
                                    className="form-label fw-semibold"
                                >
                                    Confirma la contraseña
                                </label>

                                <input
                                    id="confirmar"
                                    className="form-control mb-3"
                                    type="password"
                                    autoComplete="new-password"
                                    required
                                    minLength={10}
                                    maxLength={128}
                                    value={confirmar}
                                    onChange={(e) =>
                                        setConfirmar(e.target.value)
                                    }
                                />
                            </>
                        )}

                        {token && proposito === "verificar" && (
                            <p className="text-muted">
                                Confirma la verificación de tu correo
                                electrónico para continuar.
                            </p>
                        )}

                        {mensaje && (
                            <div
                                className="alert alert-info mt-3"
                                role="status"
                                aria-live="polite"
                            >
                                {mensaje}
                            </div>
                        )}

                        <button
                            type="submit"
                            className="btn btn-success w-100 rounded-pill py-2 mt-3"
                            disabled={ocupado || terminado}
                        >
                            {ocupado
                                ? "Procesando..."
                                : terminado
                                    ? "Operación completada"
                                    : token
                                        ? "Confirmar cambio"
                                        : "Solicitar enlace"}
                        </button>

                    </form>

                    <div className="text-center mt-4">

                        <Link
                            className="text-decoration-none"
                            to="/login"
                        >
                            Volver a iniciar sesión
                        </Link>

                    </div>

                </section>

            </main>

            {/* PIE DE PAGINA */}
            <PiePagina />

        </div>
    );
}
