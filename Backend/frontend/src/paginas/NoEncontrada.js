import { Link } from 'react-router-dom';
import PiePagina from '../componentes/PiePagina';
export default function NoEncontrada() {
    return <><main className="container py-5"><h1>Página no encontrada</h1><p>La dirección no existe o cambió. Puedes volver al inicio para continuar.</p><Link className="btn btn-primary" to="/">Volver al inicio</Link></main><PiePagina /></>;
}
