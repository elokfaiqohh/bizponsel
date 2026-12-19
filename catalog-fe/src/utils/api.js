const RAW_BASE = import.meta.env.VITE_API_BASE_URL || "/api";
const BASE_URL = RAW_BASE.replace(/\/$/, "");

const getToken = () => localStorage.getItem("token");

const api = async (endpoint, options = {}) => {
  const token = getToken();
  const isFormData = options.body instanceof FormData;
  const path = endpoint.startsWith("/") ? endpoint : `/${endpoint}`;
  const url = `${BASE_URL}${path}`;

  const res = await fetch(url, {
    ...options,
    headers: {
      Accept: "application/json",
      ...(token && { Authorization: `Bearer ${token}` }),
      ...(!isFormData && { "Content-Type": "application/json" }),
      ...(options.headers || {}),
    },
  });

  let data;
  try {
    data = await res.json();
  } catch (err) {
    if (!res.ok) throw new Error("Request gagal");
    return null;
  }

  if (res.status === 401) {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
  }

  if (!res.ok) {
    const err = new Error(data?.message || "API Error");
    err.status = res.status;
    err.data = data;
    throw err;
  }

  return data;
};

export default api;
