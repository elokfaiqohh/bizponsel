import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import logo from "../assets/logo.png";
import Hero from "../components/Hero.jsx";
import CategorySection from "../components/CategorySection.jsx";
import PromoSection from "../components/PromoSection.jsx";
import HeroHighlight from "../components/HeroHighlight.jsx";
import NewProduct from "../components/NewProduct.jsx";
import TopProduct from "../components/TopProduct.jsx";
import BrandTersedia from "../components/BrandTersedia.jsx";
import PromoHariIni from "../components/PromoHariIni.jsx";

export default function Preview() {
  return (
    <div style={{ minHeight: "100vh", background: "#f6f8fb", fontFamily: "Inter, system-ui, sans-serif" }}>
      <header style={{ position: "sticky", top: 0, zIndex: 30, background: "rgba(255,255,255,.94)", backdropFilter: "blur(8px)", borderBottom: "1px solid #e5e7eb" }}>
        <div style={{ maxWidth: 1400, margin: "0 auto", padding: "14px 20px", display: "flex", alignItems: "center", justifyContent: "space-between", gap: 16, flexWrap: "wrap" }}>
          <Link to="/" style={{ display: "flex", alignItems: "center", gap: 10, textDecoration: "none", color: "#072B50", fontWeight: 800 }}>
            <img src={logo} alt="BizPonsel" style={{ height: 36, width: "auto" }} />
            <span>BizPonsel</span>
          </Link>
          <div style={{ display: "flex", gap: 12, alignItems: "center", flexWrap: "wrap" }}>
            <span style={{ fontSize: 12, color: "#64748b", fontWeight: 600 }}>Preview katalog (read-only)</span>
            <Link to="/product" style={{ color: "#334155", textDecoration: "none", fontSize: 14, fontWeight: 600 }}>Katalog</Link>
            <Link to="/login" style={{ display: "inline-flex", alignItems: "center", gap: 8, background: "#072B50", color: "#fff", padding: "10px 14px", borderRadius: 10, textDecoration: "none", fontSize: 13, fontWeight: 700 }}>
              <ArrowLeft size={16} /> Kembali ke Login
            </Link>
          </div>
        </div>
      </header>

      {/* Same storefront sections/components as public home */}
      <main>
        <Hero />
        <HeroHighlight />
        <CategorySection />
        <PromoHariIni />
        <PromoSection />
        <NewProduct />
        <TopProduct />
        <BrandTersedia />
      </main>
    </div>
  );
}
