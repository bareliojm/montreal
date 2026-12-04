import { useNavigate } from 'react-router-dom';
import { useSesion } from '../contexto/Sesion';

export default function BotonSesion({ className = 'btn btn-outline-light', style }) {
    const { usuario, estado, cerrar } = useSesion();
    const navigate = useNavigate();
    return <button type="button" className={className} style={style} disabled={estado === 'comprobando'}
        onClick={usuario ? cerrar : () => navigate('/login')}>
        {estado === 'comprobando' ? 'Validando sesión…' : usuario ? 'Cerrar sesión' : 'Iniciar sesión'}
    </button>;
}
