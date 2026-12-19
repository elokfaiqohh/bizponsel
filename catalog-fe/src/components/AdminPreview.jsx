import { Package, Tag, Building2, TrendingUp } from "lucide-react";

const stats = [
  { label: "Total Produk", value: "128", icon: Package },
  { label: "Promo Aktif", value: "12", icon: Tag },
  { label: "Total Cabang", value: "8", icon: Building2 },
  { label: "Kunjungan (Demo)", value: "2.4K", icon: TrendingUp },
];
const rows = [
  { name: "iPhone 15 Pro Max", cat: "Smartphone", stock: 12, price: "Rp 21.999.000" },
  { name: "Samsung S24 Ultra", cat: "Smartphone", stock: 8, price: "Rp 19.999.000" },
  { name: "ASUS ROG Strix", cat: "Laptop", stock: 5, price: "Rp 24.500.000" },
];

export default function AdminPreview() {
  return (
    <div style={{ width: "100%", marginTop: 28 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 12 }}>
        <div style={{ height: 1, background: "#e5e7eb", flex: 1 }} />
        <span style={{ fontSize: 12, color: "#6b7280", fontWeight: 700, letterSpacing: ".04em", textTransform: "uppercase" }}>
          Admin Preview (Ilustrasi)
        </span>
        <div style={{ height: 1, background: "#e5e7eb", flex: 1 }} />
      </div>

      <div
        aria-hidden="true"
        style={{
          position: "relative",
          border: "1px solid #e5e7eb",
          borderRadius: 16,
          overflow: "hidden",
          background: "#f8fafc",
          boxShadow: "0 8px 24px rgba(7,43,80,.08)",
        }}
      >
        {/* Non-interactive shield */}
        <div
          style={{ position: "absolute", inset: 0, zIndex: 20, cursor: "not-allowed", background: "transparent" }}
          onClick={(e) => { e.preventDefault(); e.stopPropagation(); }}
          onMouseDown={(e) => { e.preventDefault(); e.stopPropagation(); }}
          onKeyDown={(e) => { e.preventDefault(); e.stopPropagation(); }}
        />
        <div style={{ pointerEvents: "none", userSelect: "none" }}>
          <div style={{ background: "#072B50", color: "#fff", padding: "10px 14px", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <div style={{ width: 8, height: 8, borderRadius: 99, background: "#4ade80" }} />
              <span style={{ fontSize: 12, fontWeight: 700 }}>BizPonsel Admin Dashboard</span>
            </div>
            <span style={{ fontSize: 10, background: "rgba(255,255,255,.14)", padding: "4px 8px", borderRadius: 999 }}>Preview saja ? tidak bisa diklik</span>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "120px 1fr", minHeight: 260 }}>
            <div style={{ background: "#fff", borderRight: "1px solid #e5e7eb", padding: "12px 10px" }}>
              {["Dashboard","Produk","Promo","Cabang","Pengaturan"].map((item, i) => (
                <div key={item} style={{
                  fontSize: 11, padding: "8px 10px", borderRadius: 8, marginBottom: 4,
                  background: i===0 ? "#072B50" : "transparent", color: i===0 ? "#fff" : "#475569", fontWeight: i===0 ? 700 : 500
                }}>{item}</div>
              ))}
            </div>

            <div style={{ padding: 14 }}>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(4, minmax(0,1fr))", gap: 8, marginBottom: 12 }}>
                {stats.map((s) => {
                  const Icon = s.icon;
                  return (
                    <div key={s.label} style={{ background: "#fff", border: "1px solid #e5e7eb", borderRadius: 10, padding: "10px 10px" }}>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                        <span style={{ fontSize: 9, color: "#64748b", fontWeight: 700, textTransform: "uppercase" }}>{s.label}</span>
                        <Icon size={12} color="#072B50" />
                      </div>
                      <div style={{ fontSize: 18, fontWeight: 800, color: "#0f172a" }}>{s.value}</div>
                    </div>
                  );
                })}
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1.4fr 1fr", gap: 10 }}>
                <div style={{ background: "#fff", border: "1px solid #e5e7eb", borderRadius: 10, padding: 10 }}>
                  <div style={{ fontSize: 11, fontWeight: 700, color: "#0f172a", marginBottom: 8 }}>Produk Terbaru (Demo)</div>
                  <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 10 }}>
                    <thead>
                      <tr style={{ color: "#64748b", textAlign: "left" }}>
                        <th style={{ padding: "6px 4px", borderBottom: "1px solid #e5e7eb" }}>Produk</th>
                        <th style={{ padding: "6px 4px", borderBottom: "1px solid #e5e7eb" }}>Stok</th>
                        <th style={{ padding: "6px 4px", borderBottom: "1px solid #e5e7eb" }}>Harga</th>
                      </tr>
                    </thead>
                    <tbody>
                      {rows.map((r) => (
                        <tr key={r.name}>
                          <td style={{ padding: "7px 4px", borderBottom: "1px solid #f1f5f9", color: "#0f172a", fontWeight: 600 }}>{r.name}<div style={{color:"#64748b",fontWeight:500}}>{r.cat}</div></td>
                          <td style={{ padding: "7px 4px", borderBottom: "1px solid #f1f5f9", color: "#334155" }}>{r.stock}</td>
                          <td style={{ padding: "7px 4px", borderBottom: "1px solid #f1f5f9", color: "#334155" }}>{r.price}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div style={{ background: "#fff", border: "1px solid #e5e7eb", borderRadius: 10, padding: 10 }}>
                  <div style={{ fontSize: 11, fontWeight: 700, color: "#0f172a", marginBottom: 8 }}>Ringkasan Penjualan (Demo)</div>
                  <div style={{ display: "flex", alignItems: "flex-end", gap: 6, height: 120, padding: "8px 4px" }}>
                    {[35,55,45,80,62,40,70].map((h,i)=>(
                      <div key={i} style={{ flex:1, background: i===3?"#072B50":"#cbd5e1", height:`${h}%`, borderRadius: 6 }} />
                    ))}
                  </div>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 9, color: "#64748b", marginTop: 4 }}>
                    <span>Sen</span><span>Min</span>
                  </div>
                  <div style={{ marginTop: 8, fontSize: 9, color: "#64748b" }}>* Grafik ilustrasi, bukan data real-time.</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
