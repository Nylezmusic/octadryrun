import axios from "axios";

// Empty REACT_APP_BACKEND_URL = same-origin deployment (nginx proxies /api to the backend)
export const API = `${process.env.REACT_APP_BACKEND_URL || ""}/api`;
export const api = axios.create({ baseURL: API });

api.interceptors.request.use((c) => {
  const t = localStorage.getItem("octa_token");
  if (t) c.headers.Authorization = `Bearer ${t}`;
  const d = localStorage.getItem("octa_device");
  if (d) c.headers["X-Octa-Device"] = d;
  return c;
});

export function errMsg(e) {
  const detail = e?.response?.data?.detail;
  if (detail == null) return e?.message || "Something went wrong";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((x) => x?.msg || JSON.stringify(x)).join(" ");
  return detail.msg || String(detail);
}

export async function download(path, filename) {
  const r = await api.get(path, { responseType: "blob" });
  const url = URL.createObjectURL(r.data);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

const absApi = () => (API.startsWith("http") ? API : `${window.location.origin}${API}`);
export const wsUrl = () => `${absApi().replace(/^http/, "ws")}/ws?token=${localStorage.getItem("octa_token")}`;
export const apiDocsUrl = () => `${absApi()}/docs`;

export function timeAgo(iso) {
  if (!iso) return "—";
  const s = (Date.now() - new Date(iso).getTime()) / 1000;
  if (s < 60) return `${Math.max(0, Math.floor(s))}s ago`;
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  return new Date(iso).toLocaleDateString();
}
