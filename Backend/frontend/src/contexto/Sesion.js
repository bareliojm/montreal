import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import API from '../api/api';

const Contexto = createContext(null);
const rutaRol = rol => ({ administrador: '/admin', docente: '/docente', alumno: '/alumno', alumnos: '/alumno', padre: '/padre' }[rol?.trim().toLowerCase()] || '/');

export function ProveedorSesion({ children }) {
    const [usuario, setUsuario] = useState(null);
    const [estado, setEstado] = useState('comprobando');
    const navigate = useNavigate();
    const location = useLocation();
    const version = useRef(0);
    const tokenValidado = useRef(null);
    const limpiar = useCallback(() => {
        version.current += 1;
        tokenValidado.current = null;
        sessionStorage.removeItem('token_panel');
        sessionStorage.removeItem('token_alumno');
        localStorage.removeItem('usuario');
        setUsuario(null);
        setEstado('listo');
    }, []);
    const actualizar = useCallback(async () => {
        const token = sessionStorage.getItem('token_panel');
        const actual = ++version.current;
        if (!token) { limpiar(); return; }
        if (tokenValidado.current !== token) setEstado('comprobando');
        try {
            const { data } = await API.get('sesion/', { headers: { Authorization: `Bearer ${token}` } });
            if (actual !== version.current || token !== sessionStorage.getItem('token_panel')) return;
            setUsuario(data.usuario);
            tokenValidado.current = token;
            setEstado('listo');
        } catch (error) {
            if (actual !== version.current) return;
            if ([401, 403].includes(error.response?.status)) limpiar();
            else setEstado('error');
        }
    }, [limpiar]);
    const cerrar = useCallback(async () => {
        const token = sessionStorage.getItem('token_panel');
        if (token) {
            try {
                await API.post('logout/', { token_alumno: sessionStorage.getItem('token_alumno') },
                    { headers: { Authorization: `Bearer ${token}` } });
            } catch (error) {
                if (error.response?.status !== 401) {
                    window.alert('No se pudo cerrar la sesión en el servidor. Revisa tu conexión e intenta nuevamente.');
                    return;
                }
            }
        }
        limpiar();
        navigate('/', { replace: true });
    }, [limpiar, navigate]);
    useEffect(() => { actualizar(); }, [actualizar, location.pathname]);
    useEffect(() => {
        const foco = () => actualizar();
        const intervalo = setInterval(actualizar, 60000);
        window.addEventListener('focus', foco);
        window.addEventListener('pageshow', foco);
        return () => { clearInterval(intervalo); window.removeEventListener('focus', foco); window.removeEventListener('pageshow', foco); };
    }, [actualizar]);
    useEffect(() => {
        const id = API.interceptors.response.use(r => r, error => {
            const token = error.config?.headers?.Authorization?.replace('Bearer ', '');
            if (error.response?.status === 401 && token && [sessionStorage.getItem('token_panel'), sessionStorage.getItem('token_alumno')].includes(token)) limpiar();
            return Promise.reject(error);
        });
        return () => API.interceptors.response.eject(id);
    }, [limpiar]);
    return <Contexto.Provider value={{ usuario, estado, actualizar, cerrar, panel: rutaRol(usuario?.nombre_rol) }}>{children}</Contexto.Provider>;
}

export const useSesion = () => useContext(Contexto);

export function RutaPrivada({ roles, children }) {
    const { usuario, estado, actualizar, panel } = useSesion();
    if (estado === 'comprobando') return <p role="status" className="container py-5">Validando sesión…</p>;
    if (estado === 'error') return <div className="container py-5" role="alert">No se pudo validar la sesión. <button className="btn btn-dark" onClick={actualizar}>Reintentar</button></div>;
    if (!usuario) return <Navigate to="/login" replace />;
    if (!roles.includes(usuario.nombre_rol.trim().toLowerCase())) return <Navigate to={panel} replace />;
    return children;
}

export function AccesoPublico({ children }) {
    const { usuario, estado, panel } = useSesion();
    if (estado === 'comprobando') return <p role="status" className="container py-5">Validando sesión…</p>;
    return usuario ? <Navigate to={panel} replace /> : children;
}
