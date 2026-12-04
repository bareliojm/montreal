import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { ProveedorSesion, RutaPrivada } from './Sesion';
import BotonSesion from '../componentes/BotonSesion';
import API from '../api/api';

jest.mock('../api/api', () => ({
    get: jest.fn(), post: jest.fn(),
    interceptors: { response: { use: jest.fn(), eject: jest.fn() } },
}));

function montar(ruta = '/') {
    return render(<MemoryRouter initialEntries={[ruta]}><ProveedorSesion>
        <Routes>
            <Route path="/" element={<BotonSesion />} />
            <Route path="/login" element={<p>Página de acceso</p>} />
            <Route path="/alumno" element={<p>Panel del alumno</p>} />
            <Route path="/admin" element={<RutaPrivada roles={['administrador']}><p>Datos administrativos</p></RutaPrivada>} />
        </Routes>
    </ProveedorSesion></MemoryRouter>);
}

beforeEach(() => {
    sessionStorage.clear(); localStorage.clear(); jest.clearAllMocks();
    API.get.mockResolvedValue({ data: { usuario: { nombre_rol: 'Alumno', nombre_usuario: 'Ana' } } });
    API.post.mockResolvedValue({ data: {} });
});

test('al volver al inicio muestra cerrar sesión y revoca antes de limpiar las credenciales', async () => {
    sessionStorage.setItem('token_panel', 'panel');
    sessionStorage.setItem('token_alumno', 'alumno');
    montar();
    fireEvent.click(await screen.findByRole('button', { name: 'Cerrar sesión' }));
    await screen.findByRole('button', { name: 'Iniciar sesión' });
    expect(API.post).toHaveBeenCalledWith('logout/', { token_alumno: 'alumno' }, { headers: { Authorization: 'Bearer panel' } });
    expect(sessionStorage.getItem('token_panel')).toBeNull();
    expect(sessionStorage.getItem('token_alumno')).toBeNull();
});

test('una cuenta de alumno no puede abrir el panel administrativo', async () => {
    sessionStorage.setItem('token_panel', 'panel');
    montar('/admin');
    await screen.findByText('Panel del alumno');
    expect(screen.queryByText('Datos administrativos')).not.toBeInTheDocument();
});

test('una sesión rechazada no permite abrir páginas privadas', async () => {
    sessionStorage.setItem('token_panel', 'revocado');
    API.get.mockRejectedValue({ response: { status: 401 } });
    montar('/admin');
    await screen.findByText('Página de acceso');
    expect(sessionStorage.getItem('token_panel')).toBeNull();
});

test('un fallo de conexión no se presenta como cierre de sesión correcto', async () => {
    sessionStorage.setItem('token_panel', 'panel');
    API.post.mockRejectedValue(new Error('Sin conexión'));
    const alert = jest.spyOn(window, 'alert').mockImplementation(() => {});
    montar();
    fireEvent.click(await screen.findByRole('button', { name: 'Cerrar sesión' }));
    await waitFor(() => expect(alert).toHaveBeenCalled());
    expect(sessionStorage.getItem('token_panel')).toBe('panel');
    alert.mockRestore();
});
