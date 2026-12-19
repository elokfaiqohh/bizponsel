import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, Package, Tag } from "lucide-react";
import logo from "../assets/logo.png";
import productService from "../utils/services/productService";
import { getPublicPromos } from "../utils/services/promoService";
import kategoriService from "../utils/services/kategoriService";
import { getImageUrl } from "../utils/imageHelper";

const rupiah = (n) => "Rp " + Number(n || 0).toLocaleString("id-ID");

export default function Preview() {
  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [promos, setPromos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        setLoading(true);
        const [catRes, prodRes, promoRes] = await Promise.allSettled([
          kategoriService.getCategories(),
          productService.getProducts({ page: 1, per_page: 8, sort: "latest" }),
          getPublicPromos(),
        ]);
        if (!alive) return;
        if (catRes.status === "fulfilled") setCategories((catRes.value?.data || []).slice(0, 6));
        if (prodRes.status === "fulfilled") setProducts(prodRes.value?.data?.data || []);
        if (promoRes.status === "fulfilled") setPromos((promoRes.value || []).slice(0, 4));
        if ([catRes, prodRes, promoRes].every((r) => r.status === "rejected")) {
          setError("Data katalog belum bisa dimuat. Coba lagi saat backend tersedia.");
        }
      } finally {
        if (alive) setLoading(false);
      }
    })();
    return () => { alive = false; };
  }, []);

  return (
    <div style={{ minHeight: "100vh", background: "#f6f8fb", color: "#0f172a", fontFamily: "Inter, system-ui, sans-serif" }}>
      <header style={{ position: "sticky", top: 0, zIndex: 20, background: "rgba(255,255,255,.92)", backdropFilter: "blur(8px)", borderBottom: "1px solid #e5e7eb" }}>
        <div style={{ maxWidth: 1200, margin: "0 auto", padding: "14px 20px", display: "flex", alignItems: "center", justifyContent: "space-between", gap: 16, flexWrap: "wrap" }}>
          <Link to="/" style={{ display: "flex", alignItems: "center", gap: 10, textDecoration: "none", color: "#072B50", fontWeight: 800 }}>
            <img src={logo} alt="BizPonsel" style={{ height: 36, width: "auto" }} />
            <span>BizPonsel</span>
          </Link>
          <nav style={{ display: "flex", gap: 16, alignItems: "center", flexWrap: "wrap", fontSize: 14, fontWeight: 600 }}>
            <Link to="/product" style={{ color: "#334155", textDecoration: "none" }}>Katalog</Link>
            <Link to="/promo" style={{ color: "#334155", textDecoration: "none" }}>Promo</Link>
            <Link to="/contact" style={{ color: "#334155", textDecoration: "none" }}>Kontak</Link>
            <Link to="/login" style={{ display: "inline-flex", alignItems: "center", gap: 8, background: "#072B50", color: "#fff", padding: "10px 14px", borderRadius: 10, textDecoration: "none" }}>
              <ArrowLeft size={16} /> Kembali ke Login
            </Link>
          </nav>
        </div>
      </header>

      <main style={{ maxWidth: 1200, margin: "0 auto", padding: "28px 20px 48px" }}>
        <section style={{ background: "linear-gradient(135deg,#061e38 0%,#0a2d52 55%,#12406f 100%)", color: "#fff", borderRadius: 24, padding: "36px 28px", marginBottom: 24 }}>
          <p style={{ margin: 0, fontSize: 12, letterSpacing: ".08em", textTransform: "uppercase", color: "rgba(255,255,255,.72)", fontWeight: 700 }}>Preview Katalog</p>
          <h1 style={{ margin: "10px 0 10px", fontSize: "clamp(28px,4vw,44px)", lineHeight: 1.1, maxWidth: 760 }}>Lihat tampilan katalog BizPonsel sebelum masuk.</h1>
          <p style={{ margin: 0, maxWidth: 700, color: "rgba(255,255,255,.82)", lineHeight: 1.7 }}>
            Halaman ini menampilkan data katalog yang tersedia dari sistem. Jika data belum siap, bagian terkait akan menampilkan informasi kosong.
          </p>
          <div style={{ display: "flex", gap: 12, marginTop: 22, flexWrap: "wrap" }}>
            <Link to="/product" style={{ background: "#fff", color: "#072B50", padding: "11px 16px", borderRadius: 10, textDecoration: "none", fontWeight: 700 }}>Buka Katalog</Link>
            <Link to="/promo" style={{ border: "1px solid rgba(255,255,255,.35)", color: "#fff", padding: "11px 16px", borderRadius: 10, textDecoration: "none", fontWeight: 700 }}>Lihat Promo</Link>
          </div>
        </section>

        {error && <div style={{ background: "#fff", border: "1px solid #fecaca", color: "#991b1b", padding: 14, borderRadius: 12, marginBottom: 20 }}>{error}</div>}

        <section style={{ marginBottom: 28 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 14 }}>
            <Package size={18} color="#072B50" /><h2 style={{ margin: 0, fontSize: 22, color: "#072B50" }}>Kategori</h2>
          </div>
          {loading ? <p style={{ color: "#64748b" }}>Memuat kategori...</p> : categories.length === 0 ? (
            <div style={{ background: "#fff", border: "1px solid #e5e7eb", borderRadius: 14, padding: 20, color: "#64748b" }}>Kategori belum tersedia.</div>
          ) : (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(150px,1fr))", gap: 12 }}>
              {categories.map((c) => (
                <div key={c.id || c.slug || c.nama} style={{ background: "#fff", border: "1px solid #e5e7eb", borderRadius: 14, padding: 16 }}>
                  <div style={{ fontWeight: 700, color: "#0f172a" }}>{c.nama}</div>
                  <div style={{ fontSize: 12, color: "#64748b", marginTop: 4 }}>{c.jumlah_produk ?? 0} produk</div>
                </div>
              ))}
            </div>
          )}
        </section>

        <section style={{ marginBottom: 28 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, marginBottom: 14, flexWrap: "wrap" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}><Package size={18} color="#072B50" /><h2 style={{ margin: 0, fontSize: 22, color: "#072B50" }}>Produk</h2></div>
            <Link to="/product" style={{ color: "#072B50", fontWeight: 700, textDecoration: "none", fontSize: 14 }}>Lihat semua</Link>
          </div>
          {loading ? <p style={{ color: "#64748b" }}>Memuat produk...</p> : products.length === 0 ? (
            <div style={{ background: "#fff", border: "1px solid #e5e7eb", borderRadius: 14, padding: 20, color: "#64748b" }}>Produk belum tersedia untuk ditampilkan.</div>
          ) : (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(220px,1fr))", gap: 16 }}>
              {products.map((p) => {
                const img = getImageUrl(p.gambar?.[0]?.url_gambar || p.images?.[0] || p.gambar_utama || p.gambar) || "/fallback-category.jpg";
                return (
                  <Link key={p.id || p.slug} to={p.slug ? `/product/${p.slug}` : "/product"} style={{ textDecoration: "none", color: "inherit", background: "#fff", border: "1px solid #e5e7eb", borderRadius: 16, overflow: "hidden" }}>
                    <div style={{ background: "#f8fafc", aspectRatio: "4 / 3", display: "flex", alignItems: "center", justifyContent: "center" }}>
                      <img src={img} alt={p.nama || "Produk"} style={{ width: "100%", height: "100%", objectFit: "cover" }} onError={(e) => { e.currentTarget.onerror = null; e.currentTarget.src = "/fallback-category.jpg"; }} />
                    </div>
                    <div style={{ padding: 14 }}>
                      <div style={{ fontSize: 12, color: "#64748b", marginBottom: 6 }}>{p.kategori?.nama || "Produk"}</div>
                      <div style={{ fontWeight: 700, color: "#0f172a", marginBottom: 8, lineHeight: 1.35 }}>{p.nama}</div>
                      <div style={{ fontWeight: 800, color: "#b91c1c" }}>{rupiah(p.harga)}</div>
                    </div>
                  </Link>
                );
              })}
            </div>
          )}
        </section>

        <section>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, marginBottom: 14, flexWrap: "wrap" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}><Tag size={18} color="#072B50" /><h2 style={{ margin: 0, fontSize: 22, color: "#072B50" }}>Promo</h2></div>
            <Link to="/promo" style={{ color: "#072B50", fontWeight: 700, textDecoration: "none", fontSize: 14 }}>Lihat semua</Link>
          </div>
          {loading ? <p style={{ color: "#64748b" }}>Memuat promo...</p> : promos.length === 0 ? (
            <div style={{ background: "#fff", border: "1px solid #e5e7eb", borderRadius: 14, padding: 20, color: "#64748b" }}>Promo belum tersedia.</div>
          ) : (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(260px,1fr))", gap: 16 }}>
              {promos.map((p) => (
                <Link key={p.id} to={`/promo/${p.id}`} style={{ textDecoration: "none", color: "inherit", background: "#fff", border: "1px solid #e5e7eb", borderRadius: 16, overflow: "hidden" }}>
                  <div style={{ background: "#f8fafc", aspectRatio: "16 / 9" }}>
                    <img src={getImageUrl(p.banner_url || p.banner) || "/fallback-category.jpg"} alt={p.name || "Promo"} style={{ width: "100%", height: "100%", objectFit: "cover" }} onError={(e) => { e.currentTarget.onerror = null; e.currentTarget.src = "/fallback-category.jpg"; }} />
                  </div>
                  <div style={{ padding: 14 }}>
                    <div style={{ display: "inline-block", padding: "4px 10px", borderRadius: 999, background: "#eef5ff", color: "#072B50", fontSize: 11, fontWeight: 700, marginBottom: 8, textTransform: "uppercase" }}>{p.status || "promo"}</div>
                    <div style={{ fontWeight: 700, color: "#0f172a", lineHeight: 1.35 }}>{p.name}</div>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
