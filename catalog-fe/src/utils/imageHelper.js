export function getImageUrl(path) {
  if (path === null || path === undefined) return null;
  let cleanPath = String(path).trim();
  if (!cleanPath) return null;

  // Already-absolute non-local URL (object storage/CDN/etc.)
  if (cleanPath.startsWith("http://") || cleanPath.startsWith("https://")) {
    try {
      const url = new URL(cleanPath);
      if (url.hostname === "localhost" || url.hostname === "127.0.0.1") {
        cleanPath = url.pathname || "";
      } else {
        return cleanPath;
      }
    } catch (e) {
      cleanPath = cleanPath.replace(/https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?/gi, "");
    }
  }

  // Frontend public fallback assets should remain local to the web app.
  if (cleanPath.startsWith("/fallback")) return cleanPath;

  cleanPath = cleanPath.replace(/^\/+/, "");
  if (cleanPath.startsWith("storage/")) cleanPath = cleanPath.substring(8);
  if (!cleanPath) return null;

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
export function extractImageUrls(source) {
  const out = [];
  const push = (v) => {
    if (v === null || v === undefined) return;
    if (typeof v === "string") {
      const s = v.trim();
      if (s) out.push(s);
      return;
    }
    if (Array.isArray(v)) {
      v.forEach(push);
      return;
    }
    if (typeof v === "object") {
      // Common API shapes
      push(v.url_gambar);
      push(v.url);
      push(v.path);
      push(v.src);
      push(v.gambar);
      // Some serializers may nest image objects
      if (Array.isArray(v.images)) push(v.images);
      if (Array.isArray(v.gambar)) push(v.gambar);
    }
  };
  push(source);
  // de-dupe while preserving order
  return [...new Set(out)];
}

export function normalizeProductImages(product, getImageUrlFn) {
  const resolve = typeof getImageUrlFn === "function" ? getImageUrlFn : (x) => x;
  const candidates = [
    product?.images,
    product?.gambar, // may be array of objects/string OR scalar legacy string
    product?.gambar_utama,
  ];
  const urls = candidates
    .flatMap((c) => extractImageUrls(c))
    .map((u) => resolve(u))
    .filter(Boolean);
  return [...new Set(urls)];
}
