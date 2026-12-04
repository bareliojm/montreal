import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import TemaPagina from "./componentes/TemaPagina";
import { ProveedorSesion, RutaPrivada, AccesoPublico } from "./contexto/Sesion";

import Login from "./paginas/Login";
import Cuenta from "./paginas/Cuenta";
import NoEncontrada from "./paginas/NoEncontrada";
import Alumno from "./paginas/Alumno";
import Inicio from "./paginas/Inicio";
import Registro from "./paginas/Registro";
import Admin from "./paginas/Admin";
import Docente from "./paginas/Docente";
import Cursos from "./paginas/Cursos";

import DetalleCurso from "./paginas/DetalleCurso";
import ConocerMontreal from "./paginas/ConocerMontreal";
import MisionVision from "./paginas/MisionVision";

function App() {

    return (

        <BrowserRouter>
            <ProveedorSesion>
            <TemaPagina />

            <Routes>
                <Route path="*" element={<NoEncontrada />} />
                <Route path="/cuenta" element={<Cuenta />} />

                <Route path="/" element={<Inicio />} />
                <Route path="/cursos" element={<Cursos />} />
                <Route path="/cursos/:idCurso" element={<DetalleCurso />} />
                <Route path="/conocer-montreal" element={<ConocerMontreal />} />
                <Route path="/mision-vision" element={<MisionVision />} />


                <Route path="/login" element={<AccesoPublico><Login /></AccesoPublico>} />

                <Route path="/cliente" element={<Navigate to="/alumno" replace />} />
                <Route path="/alumno" element={<RutaPrivada roles={['alumno', 'alumnos']}><Alumno /></RutaPrivada>} />
                <Route path="/alumno/cursos/:idCurso" element={<RutaPrivada roles={['alumno', 'alumnos']}><Alumno /></RutaPrivada>} />
                <Route path="/padre" element={<RutaPrivada roles={['padre']}><Alumno familia /></RutaPrivada>} />

                <Route path="/docente" element={<RutaPrivada roles={['docente']}><Docente /></RutaPrivada>} />

                <Route path="/admin" element={<RutaPrivada roles={['administrador']}><Admin /></RutaPrivada>} />
  
                <Route path="/registro" element={<AccesoPublico><Registro /></AccesoPublico>} />

            </Routes>
            </ProveedorSesion>

        </BrowserRouter>

    );
}

export default App;
