import axios from "axios";

const RAW_BASE = import.meta.env.VITE_API_BASE_URL || "/api";
const BASE_URL = RAW_BASE.replace(/\/$/, "");

const apiClient = axios.create({
  baseURL: BASE_URL,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  // Let browser set multipart boundary
  if (config.data instanceof FormData) {
    delete config.headers["Content-Type"];
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      // do not hard-redirect here; caller/routes handle UX
    }
    return Promise.reject(error);
  }
);

export default apiClient;
