import axios from "axios";

// Access token lives in the current browser tab, never in a URL.
export const SESSION_KEY = "dochealth_session";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000",
  timeout: 300000,
});

api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem(SESSION_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export function messageFromError(error) {
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((part) => part.msg).join("; ");
  return error?.message || "Request failed. Please try again.";
}

export default api;
