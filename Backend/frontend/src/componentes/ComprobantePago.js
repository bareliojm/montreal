import { useState } from 'react';
import API from '../api/api';

export default function ComprobantePago({ id }) {
    const [ocupado, setOcupado] = useState(false);
    const [error, setError] = useState('');
    async function descargar() {
        setOcupado(true); setError('');
        try {
            const { data } = await API.get(`pagos/${id}/comprobante/`, { headers: { Authorization: `Bearer ${sessionStorage.getItem('token_panel')}` }, responseType: 'blob' });
            const url = URL.createObjectURL(data); const enlace = document.createElement('a');
            enlace.href = url; enlace.download = `comprobante-${id}.pdf`; enlace.click();
            setTimeout(() => URL.revokeObjectURL(url), 1000);
        } catch { setError('No se pudo descargar. Intenta nuevamente.'); }
        finally { setOcupado(false); }
    }
    return <><button type="button" className="btn btn-sm btn-outline-primary" disabled={ocupado} onClick={descargar}>{ocupado ? 'Descargando…' : 'Comprobante PDF'}</button>{error && <span role="alert">{error}</span>}</>;
}
