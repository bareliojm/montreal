import axios from "axios";
// Mismo puerto que manage.py runserver e iniciar_backend.ps1.
export const API_URL = process.env.REACT_APP_API_URL || (process.env.NODE_ENV === 'production' ? '/api/' : `http://${window.location.hostname}:8000/api/`);
const API = axios.create({ baseURL: API_URL, timeout: 30000 });
export default API;
