export function getImageUrl(path) {
  if (!path) return null;
  let cleanPath = String(path);

  if (cleanPath.startsWith("http")) {
    try {
      const url = new URL(cleanPath);
      if (url.hostname === "localhost" || url.hostname === "127.0.0.1") {
        cleanPath = url.pathname;
      } else {
        return cleanPath;
      }
    } catch (e) {
      cleanPath = cleanPath.replace(/https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?/gi, "");
    }
  }

  cleanPath = cleanPath.replace(/^\/+/, "");
  if (cleanPath.startsWith("storage/")) cleanPath = cleanPath.substring(8);

  const apiBase = import.meta.env.VITE_API_BASE_URL || "/api";
  let origin = "";
  try {
    // absolute base URL
    origin = new URL(apiBase).origin;
  } catch (e) {
    // relative base (e.g. /api) -> use current window origin in browser
    origin = (typeof window !== "undefined" && window.location?.origin) ? window.location.origin : "";
  }
  if (!origin) origin = "http://127.0.0.1:8000";
  return `${origin}/storage/${cleanPath}`;
}
