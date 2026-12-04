import { render, screen, fireEvent } from '@testing-library/react';
import App from './App';

beforeEach(() => {
  sessionStorage.clear();
  window.history.replaceState({}, '', '/');
  global.IntersectionObserver = class {
    observe() {}
    disconnect() {}
  };
});

test('el inicio ofrece el registro con el texto y destino correctos', () => {
  render(<App />);
  const boton = screen.getByRole('button', { name: 'Registrarse' });
  expect(boton).toHaveAttribute('translate', 'no');
  expect(screen.queryByRole('combobox', { name: 'Color de la plataforma' })).not.toBeInTheDocument();
});

test('una dirección inexistente permite regresar al inicio', () => {
  window.history.replaceState({}, '', '/ruta-inexistente');
  render(<App />);
  expect(screen.getByRole('heading', { name: 'Página no encontrada' })).toBeInTheDocument();
  fireEvent.click(screen.getByRole('link', { name: 'Volver al inicio' }));
  expect(screen.getByRole('button', { name: 'Registrarse' })).toBeInTheDocument();
});
