import { useState } from "react";
import { Link } from "react-router-dom";
import {
  LayoutDashboard, Package, Tag, Building2, Settings, Users, LogOut,
  Search, TrendingUp, ArrowUpRight, Sparkles, ArrowRight, Info, Shield
} from "lucide-react";
import logoImg from "../assets/logo.png";

const MENUS = [
  { key: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { key: "users", label: "User", icon: Users },
  { key: "produk", label: "Produk", icon: Package },
  { key: "promo", label: "Promo", icon: Tag },
  { key: "cabang", label: "Cabang", icon: Building2 },
  { key: "pengaturan", label: "Pengaturan", icon: Settings },
];

const STATS = [
  { label: "Total Produk", value: "128", badge: "Contoh data", badgeColor: "text-slate-500 bg-slate-100", icon: Package },
  { label: "Promo Aktif", value: "5", badge: "Contoh data", badgeColor: "text-emerald-600 bg-emerald-50", icon: Tag },
  { label: "Total Cabang", value: "8", badge: "Contoh data", badgeColor: "text-amber-600 bg-amber-50", icon: Building2 },
];

const chartData = [
  { day: "Sen", v: 40 }, { day: "Sel", v: 55 }, { day: "Rab", v: 65 }, { day: "Kam", v: 90 },
  { day: "Jum", v: 75 }, { day: "Sab", v: 45 }, { day: "Min", v: 30 },
];
const maxV = Math.max(...chartData.map((d) => d.v));

const topProducts = [
  { rank: "01", name: "Contoh Produk A", sold: 42, change: "+12%", up: true },
  { rank: "02", name: "Contoh Produk B", sold: 38, change: "+5%", up: true },
  { rank: "03", name: "Contoh Produk C", sold: 25, change: "-2%", up: false },
];

const prediksiData = [
  { label: "6 mgg lalu", actual: 310, predicted: null },
  { label: "5 mgg lalu", actual: 340, predicted: null },
  { label: "4 mgg lalu", actual: 295, predicted: null },
  { label: "3 mgg lalu", actual: 380, predicted: null },
  { label: "2 mgg lalu", actual: 420, predicted: null },
  { label: "Minggu lalu", actual: 390, predicted: null },
  { label: "Minggu ini", actual: 445, predicted: 445 },
  { label: "+1 minggu", actual: null, predicted: 480 },
  { label: "+2 minggu", actual: null, predicted: 510 },
  { label: "+3 minggu", actual: null, predicted: 495 },
  { label: "+4 minggu", actual: null, predicted: 540 },
];
const allValues = prediksiData.flatMap((d) => [d.actual, d.predicted].filter(Boolean));
const maxPred = Math.max(...allValues);
const minPred = Math.min(...allValues);
const range = maxPred - minPred || 1;
const pct = (v) => Math.round(((v - minPred) / range) * 80 + 10);

const recentRows = [
  { nama: "Contoh Produk A", kategori: "Smartphone", harga: "Rp3.500.000", status: "Tersedia" },
  { nama: "Contoh Produk B", kategori: "Aksesoris", harga: "Rp250.000", status: "Tersedia" },
  { nama: "Contoh Produk C", kategori: "Laptop", harga: "Rp8.900.000", status: "Stok rendah" },
  { nama: "Contoh Produk D", kategori: "Audio", harga: "Rp750.000", status: "Tersedia" },
];

function DemoBadge() {
  return (
    <div className="mb-4 flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-amber-800">
      <Shield size={16} className="shrink-0" />
      <p className="text-xs font-semibold">
        Admin Dashboard Preview (Demo) ? tampilan demonstrasi dengan data contoh. Tidak terhubung ke login/admin asli dan tidak menjalankan operasi data.
      </p>
    </div>
  );
}

function DashboardPreview() {
  const [hovered, setHovered] = useState(null);
  const [predHovered, setPredHovered] = useState(null);
  return (
    <div className="font-sans">
      <DemoBadge />
      <div className="flex items-end justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold leading-tight text-slate-900">Ringkasan Dashboard</h1>
          <p className="mt-1 text-sm text-slate-400">Contoh tampilan ringkasan dashboard admin BizPonsel.</p>
        </div>
        <div className="flex items-center gap-2 border border-emerald-200 px-4 py-1.5 rounded-full bg-emerald-50/60">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
          <span className="text-xs font-semibold text-emerald-600">Mode Demo</span>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-4 mb-6">
        {STATS.map((s, i) => {
          const Icon = s.icon;
          return (
            <div key={i} className="p-5 bg-white border shadow-sm rounded-2xl border-slate-100">
              <div className="flex items-start justify-between mb-5">
                <div className="w-10 h-10 rounded-xl bg-blue-50 flex items-center justify-center">
                  <Icon size={17} className="text-[#1e3a5f]" />
                </div>
                <ArrowUpRight size={14} className="text-slate-200" />
              </div>
              <p className="text-[11px] font-bold text-slate-400 uppercase tracking-widest mb-1">{s.label}</p>
              <h2 className="mb-4 text-4xl font-bold text-slate-900 tabular-nums">{s.value}</h2>
              <span className={`text-[11px] font-semibold px-2.5 py-1 rounded-full ${s.badgeColor}`}>{s.badge}</span>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-2 gap-4 mb-6">
        <div className="p-6 bg-white border shadow-sm rounded-2xl border-slate-100">
          <div className="flex items-start justify-between mb-5">
            <div className="min-h-13">
              <div className="flex items-center gap-2 mb-0.5">
                <Sparkles size={13} className="text-violet-400" />
                <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">AI Forecasting</p>
              </div>
              <h2 className="text-sm font-bold text-slate-800">Prediksi Penjualan</h2>
              <p className="text-xs text-slate-400 mt-0.5">Proyeksi contoh (demo statis)</p>
            </div>
            <div className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-slate-100 text-slate-500 text-xs font-semibold">
              Demo <ArrowRight size={11} />
            </div>
          </div>
          <div className="relative px-3 pt-3 bg-slate-50 rounded-xl">
            <div className="relative flex items-end gap-1 h-36">
              {[33, 66].map((y) => <div key={y} className="absolute left-0 right-0 border-t border-slate-200/70" style={{ top: `${y}%` }} />)}
              {prediksiData.map((d, i) => {
                const isPred = d.actual === null;
                const val = d.actual ?? d.predicted;
                const barPct = pct(val);
                const isHov = predHovered === i;
                return (
                  <div key={i} className="relative flex flex-col items-center justify-end flex-1 h-full" onMouseEnter={() => setPredHovered(i)} onMouseLeave={() => setPredHovered(null)}>
                    {isHov && <div className="absolute bottom-full mb-1.5 z-10 pointer-events-none"><div className="bg-slate-900 text-white text-[10px] font-semibold px-2 py-1 rounded-lg whitespace-nowrap">{val} unit{isPred ? " ?pred" : ""}</div></div>}
                    <div className={`w-full rounded-sm ${isHov ? "opacity-80" : "opacity-100"} ${isPred ? "bg-blue-300/70 border border-dashed border-blue-400" : "bg-[#072B50]"}`} style={{ height: `${barPct}%` }} />
                  </div>
                );
              })}
            </div>
            <div className="flex gap-1 pb-2 mt-1">{prediksiData.map((d, i) => <div key={i} className="flex-1 text-center"><span className={`text-[8px] font-semibold ${d.actual === null ? "text-blue-400" : "text-slate-300"}`}>{i === 6 ? "Skrg" : i < 6 ? "" : `+${i - 6}W`}</span></div>)}</div>
          </div>
          <div className="flex items-center justify-between mt-3">
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-1.5"><div className="w-6 h-2 bg-[#072B50] rounded-sm" /><span className="text-[11px] text-slate-400">Aktual</span></div>
              <div className="flex items-center gap-1.5"><div className="w-6 h-2 border border-blue-400 border-dashed rounded-sm bg-blue-300/70" /><span className="text-[11px] text-slate-400">Prediksi</span></div>
            </div>
            <div className="flex items-center gap-1.5"><TrendingUp size={12} className="text-emerald-500" /><span className="text-[11px] font-semibold text-emerald-600">Contoh tren</span></div>
          </div>
        </div>

        <div className="p-6 bg-white border shadow-sm rounded-2xl border-slate-100">
          <div className="flex items-center justify-between mb-5">
            <div className="min-h-13">
              <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-0.5">Performa</p>
              <div className="flex items-center gap-2"><TrendingUp size={14} className="text-violet-400" /><span className="text-[11px] font-bold text-slate-800 uppercase tracking-widest">Analitik Katalog</span></div>
            </div>
            <div className="flex items-center gap-1.5 bg-slate-100 border border-slate-200 rounded-lg px-3 py-1.5"><span className="text-xs font-semibold text-slate-600">7 Hari Terakhir</span></div>
          </div>
          <div className="relative px-3 pt-3 bg-slate-50 rounded-xl">
            <div className="relative h-36 flex items-end gap-2.5">
              {[33, 66].map((y) => <div key={y} className="absolute left-0 right-0 border-t border-slate-200/70" style={{ top: `${y}%` }} />)}
              {chartData.map((bar, i) => {
                const active = bar.v === maxV || hovered === i;
                const barPct = Math.round((bar.v / maxV) * 100);
                return (
                  <div key={i} className="relative flex flex-col items-center justify-end flex-1 h-full" onMouseEnter={() => setHovered(i)} onMouseLeave={() => setHovered(null)}>
                    {active && <div className="absolute bottom-full mb-1.5 z-10 pointer-events-none"><div className="bg-slate-900 text-white text-[10px] font-semibold px-2 py-1 rounded-lg whitespace-nowrap">{bar.v} views</div></div>}
                    <div className={`w-full rounded-sm ${active ? "opacity-80" : "opacity-100"} bg-[#072B50]`} style={{ height: `${barPct}%` }} />
                  </div>
                );
              })}
            </div>
            <div className="flex gap-2.5 mt-1 pb-2">{chartData.map((bar, i) => <div key={i} className="flex-1 text-center"><span className={`text-[8px] font-semibold ${(bar.v === maxV || hovered === i) ? "text-slate-700" : "text-slate-300"}`}>{bar.day}</span></div>)}</div>
          </div>
          <div className="flex items-center justify-between mt-3">
            <div className="flex items-center gap-1.5"><div className="w-6 h-2 bg-[#072B50] rounded-sm" /><span className="text-[11px] text-slate-400">Views katalog</span></div>
            <div className="flex items-center gap-1.5"><TrendingUp size={12} className="text-emerald-500" /><span className="text-[11px] font-semibold text-emerald-600">Puncak: Kamis</span></div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 mb-6">
        <div className="bg-[#072B50] rounded-2xl p-6">
          <div className="mb-5">
            <p className="text-[10px] font-bold text-white/40 uppercase tracking-widest mb-0.5">Ranking</p>
            <div className="flex items-center gap-2"><TrendingUp size={14} className="text-blue-300" /><span className="text-[11px] font-bold text-white/80 uppercase tracking-widest">Produk Terlaris</span></div>
          </div>
          <div className="flex flex-col gap-2.5">
            {topProducts.map((p, i) => (
              <div key={i} className={`flex items-center gap-3 px-4 py-3.5 rounded-xl ${i === 0 ? "bg-white/13" : "bg-white/6"}`}>
                <span className={`text-xs font-bold w-5 shrink-0 tabular-nums ${i === 0 ? "text-white" : "text-white/30"}`}>{p.rank}</span>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-semibold text-white truncate">{p.name}</p>
                  <p className="text-xs text-white/40 mt-0.5">{p.sold} Terjual</p>
                </div>
                <span className={`text-[11px] font-bold px-2 py-1 rounded-lg shrink-0 ${p.up ? "bg-emerald-500/20 text-emerald-400" : "bg-red-500/20 text-red-400"}`}>{p.change}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white border shadow-sm rounded-2xl border-slate-100 p-6">
          <div className="mb-4">
            <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-0.5">Preview Tabel</p>
            <h2 className="text-sm font-bold text-slate-800">Contoh Data Produk</h2>
            <p className="text-xs text-slate-400 mt-0.5">Data dummy untuk demonstrasi tampilan admin.</p>
          </div>
          <div className="overflow-hidden border rounded-xl border-slate-100">
            <table className="w-full">
              <thead>
                <tr className="border-b bg-slate-50 border-slate-100">
                  {["Produk","Kategori","Harga","Status"].map((h)=> <th key={h} className="px-3 py-2.5 text-left text-[10px] font-bold text-slate-400 uppercase tracking-widest">{h}</th>)}
                </tr>
              </thead>
              <tbody>
                {recentRows.map((r, i) => (
                  <tr key={i} className="border-t border-slate-100">
                    <td className="px-3 py-3 text-sm font-semibold text-slate-700">{r.nama}</td>
                    <td className="px-3 py-3 text-xs text-slate-500">{r.kategori}</td>
                    <td className="px-3 py-3 text-xs font-semibold text-slate-700">{r.harga}</td>
                    <td className="px-3 py-3"><span className={`text-[10px] font-semibold px-2 py-1 rounded-full ${r.status === "Tersedia" ? "bg-emerald-50 text-emerald-600" : "bg-amber-50 text-amber-600"}`}>{r.status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="mt-3 flex items-start gap-2 text-xs text-slate-400">
            <Info size={13} className="mt-0.5 shrink-0" />
            <span>Tombol CRUD/aksi admin sengaja dinonaktifkan pada preview ini.</span>
          </div>
        </div>
      </div>
    </div>
  );
}

function PlaceholderPanel({ title }) {
  return (
    <div className="font-sans">
      <DemoBadge />
      <div className="bg-white border shadow-sm rounded-2xl border-slate-100 p-8">
        <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-2">Demo Preview</p>
        <h1 className="text-2xl font-bold text-slate-900 mb-2">{title}</h1>
        <p className="text-sm text-slate-500 max-w-2xl">Ini adalah tampilan demonstrasi menu admin. Data asli, autentikasi, dan aksi CRUD tidak diaktifkan di halaman preview.</p>
      </div>
    </div>
  );
}

export default function Preview() {
  const [active, setActive] = useState("dashboard");
  const activeLabel = MENUS.find((m) => m.key === active)?.label || "Dashboard";

  return (
    <div className="min-h-screen bg-gray-50 font-sans">
      {/* Sidebar (visual demo, no real admin navigation/actions) */}
      <div className="fixed top-0 left-0 z-50 flex flex-col h-screen bg-white border-r w-50 border-slate-100">
        <div className="px-4 pt-5 pb-4 border-b border-slate-100">
          <div className="flex items-center gap-3">
            <div className="flex items-center justify-center bg-white w-9 h-9 rounded-xl shrink-0">
              <img src={logoImg} alt="Logo" className="object-contain w-5 h-5" />
            </div>
            <div>
              <h1 className="text-[13.5px] font-extrabold text-slate-900 m-0 leading-tight">Bizponsel</h1>
              <p className="text-[11px] text-slate-400 m-0">Admin Panel</p>
            </div>
          </div>
        </div>
        <div className="flex-1 px-2.5 py-3 flex flex-col gap-0.5 overflow-y-auto">
          {MENUS.map((menu) => {
            const Icon = menu.icon;
            const isActive = active === menu.key;
            return (
              <button
                key={menu.key}
                type="button"
                onClick={() => setActive(menu.key)}
                className={`group w-full flex items-center gap-2.5 px-3 py-2.5 rounded-[10px] text-[13px] font-semibold transition-all duration-150 text-left border-none cursor-pointer ${isActive ? "text-white" : "text-slate-500 hover:text-white"}`}
                style={{ backgroundColor: isActive ? "#0e3d6e" : "transparent" }}
                onMouseEnter={(e) => { if (!isActive) e.currentTarget.style.backgroundColor = "#0e3d6e"; }}
                onMouseLeave={(e) => { if (!isActive) e.currentTarget.style.backgroundColor = "transparent"; }}
              >
                <span className={`flex items-center shrink-0 ${isActive ? "text-white" : "text-slate-400 group-hover:text-white"}`}><Icon size={16} /></span>
                {menu.label}
              </button>
            );
          })}
        </div>
        <div className="px-2.5 pb-5 pt-2.5 border-t border-slate-100">
          <button type="button" disabled className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-[10px] text-[13px] font-semibold text-red-400 bg-transparent border-none text-left cursor-not-allowed opacity-70" title="Dinonaktifkan pada demo preview">
            <LogOut size={16} />
            Log Out (Demo)
          </button>
        </div>
      </div>

      {/* Navbar (visual demo) */}
      <div className="fixed top-0 left-[200px] right-0 h-16 bg-white border-b border-slate-100 flex items-center justify-between px-8 z-40">
        <div className="flex items-center gap-1.5">
          <span className="text-[14px] text-slate-400 font-medium">Admin</span>
          <span className="text-[14px] text-slate-400">/</span>
          <span className="text-[14px] font-bold text-indigo-700">{activeLabel}</span>
          <span className="ml-2 text-[10px] font-bold px-2 py-1 rounded-full bg-amber-100 text-amber-700 uppercase tracking-wide">Demo Preview</span>
        </div>
        <div className="relative flex-1 max-w-[420px] mx-8">
          <Search size={15} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none" />
          <input type="text" value="" readOnly placeholder="Pencarian dinonaktifkan (demo)" className="w-full pl-9 pr-4 py-2.5 rounded-xl border border-slate-200 bg-slate-50 text-[13px] text-slate-600 placeholder:text-slate-400 outline-none" />
        </div>
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2.5">
            <div className="text-right">
              <p className="text-[13px] font-semibold text-slate-800 leading-tight">Admin Demo</p>
              <Link to="/" className="text-[11px] text-blue-600 hover:underline">Kembali ke Landing</Link>
            </div>
            <div className="w-9 h-9 rounded-full bg-slate-200 flex items-center justify-center shrink-0">
              <span className="text-[13px] font-bold text-slate-500">AD</span>
            </div>
          </div>
        </div>
      </div>

      <main className="p-8 pt-16 ml-50">
        <div className="pt-4">
          {active === "dashboard" ? <DashboardPreview /> : <PlaceholderPanel title={activeLabel} />}
        </div>
      </main>
    </div>
  );
}
