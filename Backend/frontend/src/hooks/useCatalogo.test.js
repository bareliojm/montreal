import { act, renderHook, waitFor } from '@testing-library/react';
import API from '../api/api';
import useCatalogo from './useCatalogo';

jest.mock('../api/api', () => ({ get: jest.fn() }));
beforeEach(() => API.get.mockReset());

test('consulta la API de nuevo al cerrar y volver a abrir el catálogo', async () => {
    API.get.mockResolvedValue({ data: [{ id_curso: 1 }] });
    const primera = renderHook(() => useCatalogo());
    await waitFor(() => expect(primera.result.current.estado).toBe('listo'));
    primera.unmount();
    API.get.mockResolvedValue({ data: [{ id_curso: 2 }] });
    const segunda = renderHook(() => useCatalogo());
    await waitFor(() => expect(segunda.result.current.filas).toEqual([{ id_curso: 2 }]));
    expect(API.get).toHaveBeenCalledTimes(2);
});

test('se recupera al volver la conexión sin recargar la página', async () => {
    API.get.mockRejectedValueOnce(new Error('Sin conexión'));
    const { result } = renderHook(() => useCatalogo());
    await waitFor(() => expect(result.current.estado).toBe('error'));
    API.get.mockResolvedValue({ data: [{ id_curso: 1 }] });
    act(() => window.dispatchEvent(new Event('online')));
    await waitFor(() => expect(result.current.estado).toBe('listo'));
});

test('distingue un catálogo vacío de una respuesta inválida', async () => {
    API.get.mockResolvedValueOnce({ data: [] });
    const { result } = renderHook(() => useCatalogo());
    await waitFor(() => expect(result.current.estado).toBe('listo'));
    API.get.mockResolvedValue({ data: '<html>Error de servidor</html>' });
    act(() => window.dispatchEvent(new Event('focus')));
    await waitFor(() => expect(result.current.estado).toBe('error'));
});
