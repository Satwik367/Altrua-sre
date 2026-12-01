// Single source of truth for the backend's base URL.
// Override by setting VITE_API_BASE in frontend/.env
export const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";
