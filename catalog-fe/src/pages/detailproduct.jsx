import { useState, useRef, useCallback, useEffect } from "react";
import { Swiper, SwiperSlide } from "swiper/react";
import { ArrowLeft, Star } from "lucide-react";
import { useNavigate, useParams } from "react-router-dom";
import { FiBox, FiUsers, FiTag, FiShield } from "react-icons/fi";
import "swiper/css";


import ProductCard from "../components/ProductCard";
import { getProdukBySlug, getProdukTerkait } from "../utils/services/produkService";
import { getImageUrl, normalizeProductImages } from "../utils/imageHelper";

/* Style inject */
if (typeof document !== "undefined" && !document.querySelector("[data-detail-style]")) {
  const s = document.createElement("style");
  s.setAttribute("data-detail-style", "true");
  s.textContent = `
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');
    .detail-root, .detail-root * { font-family:'Inter',sans-serif !important; box-sizing:border-box; }
    @keyframes scaleIn { from{opacity:0;transform:scale(.97)} to{opacity:1;transform:scale(1)} }
    @keyframes fadeUp  { from{opacity:0;transform:translateY(10px)} to{opacity:1;transform:translateY(0)} }
    .thumb-item { transition: border-color .15s, transform .15s, box-shadow .15s; }
    .thumb-item:hover { transform:scale(1.06); }
    .tab-btn   { transition: color .15s, border-color .15s; }
    .spec-row  { transition: background .13s; }
    .spec-row:hover { background:#f0f4f9 !important; }
    .arrow-btn { transition: background .15s, color .15s, transform .15s; }
    .arrow-btn:hover { background:#072B50 !important; color:#fff !important; transform:scale(1.07); }
    .wa-btn { transition: background .15s, transform .15s, box-shadow .15s; }
    .wa-btn:hover { background:#1ab954 !important; transform:translateY(-2px); box-shadow:0 8px 24px rgba(37,211,102,.32); }
    .badge-g { transition: box-shadow .18s, transform .18s; }
    .badge-g:hover { box-shadow:0 4px 16px rgba(7,43,80,.1); transform:translateY(-1px); }
    .img-zoom-wrap { position:relative; overflow:hidden; cursor:crosshair; }
    .zoom-lens { position:absolute; pointer-events:none; z-index:10; border:2px solid rgba(7,43,80,0.55); border-radius:8px; background:rgba(7,43,80,0.07); display:none; }
    .zoom-active .zoom-lens { display:block; }
    .zoom-preview { position:absolute; inset:0; z-index:9; pointer-events:none; overflow:hidden; border-radius:inherit; display:none; background:#fff; }
    .zoom-active .zoom-preview { display:block; }
    .zoom-preview img { position:absolute; max-width:none !important; transform-origin:top left; }
    .zoom-hint { transition:opacity .2s; }
    .zoom-active .zoom-hint { opacity:0 !important; }
  `;
  document.head.appendChild(s);
}

const GUARANTEES = [
  { icon: <FiBox size={17}/>,    label: "Stok Terupdate",     sub: "Selalu diperbarui"       },
  { icon: <FiUsers size={17}/>,  label: "Layanan Terbaik",    sub: "Cepat dan responsif"     },
  { icon: <FiTag size={17}/>,    label: "Harga Kompetitif",   sub: "Bersaing dan transparan" },
  { icon: <FiShield size={17}/>, label: "Produk Berkualitas", sub: "Terjamin dan terpercaya" },
];

const NAVY = "#072B50";
const LENS_SIZE = 100; // px
const ZOOM_SCALE = 2.6;

function useZoom() {
  const wrapRef    = useRef(null);
  const lensRef    = useRef(null);
  const previewRef = useRef(null);
  const [on, setOn] = useState(false);

  const move = useCallback((e) => {
    const wrap    = wrapRef.current;
    const lens    = lensRef.current;
    const preview = previewRef.current;
    if (!wrap || !lens || !preview) return;
    const rect = wrap.getBoundingClientRect();
    const cx = e.clientX - rect.left;
    const cy = e.clientY - rect.top;
    const lx = Math.max(0, Math.min(cx - LENS_SIZE/2, rect.width  - LENS_SIZE));
    const ly = Math.max(0, Math.min(cy - LENS_SIZE/2, rect.height - LENS_SIZE));
    lens.style.left   = lx + "px";
    lens.style.top    = ly + "px";
    lens.style.width  = LENS_SIZE + "px";
    lens.style.height = LENS_SIZE + "px";
    const imgW = rect.width  * ZOOM_SCALE;
    const imgH = rect.height * ZOOM_SCALE;
    preview.style.width  = imgW + "px";
    preview.style.height = imgH + "px";
    preview.style.transform = `translate(${-lx * ZOOM_SCALE}px, ${-ly * ZOOM_SCALE}px)`;
  }, []);

  return { wrapRef, lensRef, previewRef, on, setOn, move };
}

function normalizeDetailProduct(data) {
  if (!data || typeof data !== "object") return null;
  const images = normalizeProductImages(data, getImageUrl);
  const safeImages = images.length ? images : ["/fallback-category.jpg"];
  return {
    id: data.id,
    slug: data.slug,
    name: data.nama || "-",
    price: Number(data.harga || 0),
    stock: Number(data.stok || 0),
    rating: Number(data.rating || 4.5),
    reviews: Number(data.reviews || 0),
    category: data.kategori?.nama || "Produk",
    brand: data.brand?.nama || "-",
    images: safeImages,
    colors: Array.isArray(data.colors) ? data.colors : [],
    colorLabels: Array.isArray(data.color_labels) ? data.color_labels : [],
    spec: data.deskripsi || "",
    description: data.deskripsi || "",
    detailDescription: data.deskripsi_detail || "",
    specs: Array.isArray(data.spesifikasi) && data.spesifikasi.length
      ? data.spesifikasi.map((item) => ({ attribute: item?.atribut ?? "-", detail: item?.detail ?? "-" }))
      : [
          { attribute: "Nama", detail: data.nama || "-" },
          { attribute: "Stok", detail: `${Number(data.stok || 0)} unit` },
        ],
    kategori_id: data.kategori_id,
  };
}

export default function DetailProduct() {
  const navigate = useNavigate();
  const swiperRef = useRef(null);
  const [activeImage, setActiveImage]     = useState(0);
  const [activeTab,   setActiveTab]       = useState("spesifikasi");
  const [selectedColor, setSelectedColor] = useState(0);
  const [quantity, setQuantity]           = useState(1);
  const [saved, setSaved] = useState([]);
  const [relatedProducts, setRelatedProducts] = useState([]);
  const zoom = useZoom();
  const [product, setProduct] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fmt = (p) => "Rp " + Number(p || 0).toLocaleString("id-ID").replace(/,/g,".");
  const { slug } = useParams();

  useEffect(() => { window.scrollTo(0, 0); }, [slug]);

  useEffect(() => {
    let alive = true;
    const fetchProduct = async () => {
      setLoading(true);
      setError("");
      setProduct(null);
      setActiveImage(0);
      try {
        const response = await getProdukBySlug(slug);
        const data = response?.data || response;
        const mapped = normalizeDetailProduct(data);
        if (!mapped) throw new Error("Produk tidak ditemukan.");
        if (!alive) return;
        setProduct(mapped);

        if (data?.kategori_id) {
          const related = await getProdukTerkait(data.kategori_id, data.id);
          if (!alive) return;
          const items = Array.isArray(related) ? related : [];
          setRelatedProducts(items.map((p) => {
            const imgs = normalizeProductImages(p, getImageUrl);
            return {
              id: p.id,
              slug: p.slug,
              name: p.nama,
              category: p.kategori?.nama || "",
              brand: p.brand?.nama || "-",
              price: fmt(p.harga),
              rating: p.rating || 4.5,
              image: imgs[0] || "/fallback-category.jpg",
            };
          }));
        } else {
          setRelatedProducts([]);
        }
      } catch (err) {
        console.error("Gagal ambil produk:", err);
        if (alive) setError(err?.message || "Gagal memuat detail produk.");
      } finally {
        if (alive) setLoading(false);
      }
    };
    if (slug) fetchProduct();
    else { setLoading(false); setError("Slug produk tidak valid."); }
    return () => { alive = false; };
  }, [slug]);
  
  if (loading) {
    return (
      <div className="detail-root bg-[#f5f7fa] min-h-screen">
        <div className="px-5 py-10 mx-auto max-w-300 text-sm text-gray-500">Memuat detail produk...</div>
      </div>
    );
  }

  if (error || !product) {
    return (
      <div className="detail-root bg-[#f5f7fa] min-h-screen">
        <div className="px-5 py-10 mx-auto max-w-300">
          <button onClick={() => navigate(-1)} className="flex items-center gap-1.5 bg-white border border-[#e5e7eb] cursor-pointer text-[13px] text-gray-600 mb-4 px-3 py-2 rounded-lg">
            <ArrowLeft size={14}/> Kembali
          </button>
          <div className="bg-white border border-[#e8edf4] rounded-2xl p-8 text-center">
            <p className="text-[#072B50] font-bold mb-2">Detail produk tidak dapat ditampilkan</p>
            <p className="text-sm text-gray-500">{error || "Produk tidak ditemukan."}</p>
          </div>
        </div>
      </div>
    );
  }
  const images = Array.isArray(product.images) && product.images.length ? product.images : ["/fallback-category.jpg"];
  const safeActiveImage = Math.min(activeImage, images.length - 1);
  const activeSrc = images[safeActiveImage] || images[0] || "/fallback-category.jpg";

  return (
    <div className="detail-root bg-[#f5f7fa] min-h-screen">
      <div className="px-3 py-5 mx-auto max-w-300 sm:px-5">
        <button
          onClick={() => navigate(-1)}
          className="flex items-center gap-1.5 bg-transparent border-none cursor-pointer text-[13px] text-gray-500 mb-4 px-3 py-1.5 rounded-lg hover:bg-white hover:text-[#072B50] transition-all font-medium"
        >
          <ArrowLeft size={14}/> Kembali
        </button>

        <div className="bg-white rounded-2xl shadow-sm border border-[#e8edf4] mb-4 overflow-visible">
          <div className="grid grid-cols-1 gap-0 md:grid-cols-2">
            <div className="flex flex-col border-b md:border-b-0 md:border-r border-[#f0f4f9]">
              <div className="relative flex-1 flex items-center justify-center bg-[#fafbfc] rounded-tl-2xl rounded-tr-2xl md:rounded-tr-none min-h-75 sm:min-h-90 p-5">
                <div
                  ref={zoom.wrapRef}
                  className={`img-zoom-wrap relative w-full h-full flex items-center justify-center rounded-xl ${zoom.on ? "zoom-active" : ""}`}
                  style={{ minHeight: 260 }}
                  onMouseEnter={() => zoom.setOn(true)}
                  onMouseLeave={() => zoom.setOn(false)}
                  onMouseMove={zoom.move}
                >
                  <img
                    key={activeSrc}
                    src={activeSrc}
                    onError={(e) => { e.currentTarget.onerror = null; e.currentTarget.src = "/fallback-category.jpg"; }}
                    alt={product.name}
                    className="relative z-0 object-contain w-full max-h-75"
                    style={{ animation:"scaleIn .28s ease both" }}
                  />
                  <div ref={zoom.lensRef} className="zoom-lens" />
                  <div className="zoom-preview rounded-xl" style={{ border:"1.5px solid #dde6f0", boxShadow:"inset 0 0 0 1px rgba(7,43,80,0.06)" }}>
                    <img
                      ref={zoom.previewRef}
                      src={activeSrc}
                      onError={(e) => { e.currentTarget.onerror = null; e.currentTarget.src = "/fallback-category.jpg"; }}
                      alt="zoom"
                    />
                  </div>
                  <div className="zoom-hint absolute bottom-3 right-3 z-20 flex items-center gap-1.5 bg-[#072B50]/75 text-white text-[10px] font-semibold px-2.5 py-1 rounded-full backdrop-blur-sm pointer-events-none"
                    style={{ opacity: zoom.on ? 0 : 1, transition:"opacity .2s" }}>
                    Hover untuk zoom
                  </div>
                </div>
                <button onClick={() => setActiveImage(p => Math.max(0, p-1))}
                  className="arrow-btn absolute left-3 top-1/2 -translate-y-1/2 w-8 h-8 rounded-full bg-white border border-[#e8edf4] shadow-sm cursor-pointer flex items-center justify-center text-base text-gray-500 z-20">‹</button>
                <button onClick={() => setActiveImage(p => Math.min(images.length-1, p+1))}
                  className="arrow-btn absolute right-3 top-1/2 -translate-y-1/2 w-8 h-8 rounded-full bg-white border border-[#e8edf4] shadow-sm cursor-pointer flex items-center justify-center text-base text-gray-500 z-20">›</button>
              </div>
              <div className="flex flex-row gap-2 px-4 py-3 overflow-x-auto border-t border-[#f0f4f9] justify-center">
                {images.map((img, i) => (
                  <div key={i} onClick={() => setActiveImage(i)}
                    className={`thumb-item shrink-0 w-14.5 h-14.5 rounded-xl overflow-hidden cursor-pointer bg-[#f8fafc] flex items-center justify-center border-2 ${safeActiveImage === i ? "border-[#072B50] shadow-md" : "border-[#e8edf4] hover:border-[#a8b8cc]"}`}>
                    <img src={img} alt="" className="w-full h-full object-contain p-1.5" onError={(e) => { e.currentTarget.onerror = null; e.currentTarget.src = "/fallback-category.jpg"; }} />
                  </div>
                ))}
              </div>
            </div>

            <div className="flex flex-col gap-5 p-7 sm:p-8">
              <div>
                <p className="text-[11px] text-[#072B50] font-bold tracking-widest uppercase mb-2">{product.category}</p>
                <h1 className="text-2xl font-black text-slate-900 leading-snug tracking-tight mb-2.5">{product.name}</h1>
                <div className="flex items-center gap-2.5">
                  <div className="flex items-center gap-1">
                    {Array.from({ length: 5 }).map((_, i) => (
                      <Star key={i} size={12} fill={i < Math.floor(product.rating || 0) ? "#f59e0b" : "none"} color="#f59e0b" />
                    ))}
                  </div>
                  <span className="text-[12px] text-gray-500 font-semibold">{product.rating || 0} ({product.reviews || 0} reviews)</span>
                </div>
              </div>

              <p className="text-[13px] text-slate-500 leading-relaxed font-normal">{product.description || "Deskripsi produk belum tersedia."}</p>
              <div className="h-px bg-[#f0f4f9]" />

              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="text-[10px] font-bold text-gray-400 tracking-widest uppercase mb-1">Harga</p>
                  <p className="text-[26px] font-black text-slate-900 tracking-tight">{fmt(product.price)}</p>
                </div>
                <div className="bg-[#072B50] text-white px-6 py-2.5 rounded-xl text-[13px] font-bold whitespace-nowrap shrink-0">Stok: {product.stock}</div>
              </div>
              <div className="h-px bg-[#f0f4f9]" />
              <p className="text-[11px] text-slate-400 leading-relaxed">
                Harga tidak mengikat dan dapat berubah sewaktu-waktu tanpa pemberitahuan sebelumnya. Harga dapat berbeda di setiap cabang.
              </p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-2xl shadow-sm border border-[#e8edf4] mb-4 overflow-hidden">
          <div className="flex border-b border-[#f0f4f9] px-6">
            {["spesifikasi","deskripsi","garansi"].map(tab => (
              <button key={tab} onClick={() => setActiveTab(tab)}
                className={`tab-btn py-4 px-5 text-[12px] font-bold tracking-wider uppercase bg-transparent border-b-2 cursor-pointer ${activeTab===tab ? "text-[#072B50] border-[#072B50]" : "text-gray-400 border-transparent hover:text-gray-600"}`}>
                {tab}
              </button>
            ))}
          </div>
          <div className="px-6 py-6">
            {activeTab === "spesifikasi" && (
              <div>
                <p className="text-[11px] font-bold text-gray-400 tracking-widest uppercase mb-4">Detail Spesifikasi</p>
                <div className="overflow-hidden border border-[#f0f4f9] rounded-xl">
                  <div className="grid grid-cols-[160px_1fr] sm:grid-cols-[200px_1fr] bg-[#072B50] px-5 py-3">
                    <span className="text-[10px] font-bold text-white/90 tracking-widest uppercase">Atribut</span>
                    <span className="text-[10px] font-bold text-white/90 tracking-widest uppercase">Detail</span>
                  </div>
                  {product.specs.map((row, i) => (
                    <div key={i} className={`spec-row grid grid-cols-[160px_1fr] sm:grid-cols-[200px_1fr] px-5 py-3.5 items-start border-b border-[#f0f4f9] last:border-b-0 ${i%2===0?"bg-white":"bg-[#f8fafc]"}`}>
                      <span className="text-[13px] text-gray-400 font-medium">{row.attribute}</span>
                      <span className="text-[13px] text-slate-800 font-semibold leading-relaxed">{row.detail}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {activeTab === "deskripsi" && (
              <p className="text-[14px] text-slate-600 leading-[1.9] max-w-175">{product.detailDescription || product.description || "Deskripsi detail belum tersedia."}</p>
            )}
            {activeTab === "garansi" && (
              <div className="max-w-175">
                <h3 className="text-base font-bold text-slate-900 mb-2">Garansi Resmi 1 Tahun</h3>
                <p className="text-[14px] text-slate-600 leading-[1.9]">Produk ini dilengkapi garansi resmi dari produsen selama 1 tahun sejak tanggal pembelian. Simpan bukti pembelian untuk proses klaim garansi.</p>
              </div>
            )}
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 mb-6 sm:grid-cols-4">
          {GUARANTEES.map((g,i) => (
            <div key={i} className="badge-g bg-white rounded-xl border border-[#e8edf4] p-4 flex items-center gap-3 cursor-default shadow-sm">
              <div className="w-10 h-10 rounded-xl bg-[#072B50] flex items-center justify-center text-white shrink-0">{g.icon}</div>
              <div>
                <p className="text-[12px] font-bold text-slate-900 leading-tight mb-0.5">{g.label}</p>
                <p className="text-[10px] text-gray-400 leading-tight">{g.sub}</p>
              </div>
            </div>
          ))}
        </div>

        <div className="bg-white rounded-2xl shadow-sm border border-[#e8edf4] p-6 mb-10">
          <div className="flex items-center justify-between mb-5">
            <div className="flex items-center gap-2.5">
              <div className="w-1 h-5.5 bg-[#072B50] rounded-full"/>
              <h2 className="text-[18px] font-black text-slate-900 tracking-tight">Produk Terkait</h2>
            </div>
            <div className="flex gap-2">
              <button onClick={()=>swiperRef.current?.slidePrev()} className="arrow-btn w-8.5 h-8.5 rounded-lg border border-[#e8edf4] bg-white cursor-pointer text-gray-500 text-base flex items-center justify-center shadow-sm">‹</button>
              <button onClick={()=>swiperRef.current?.slideNext()} className="arrow-btn w-8.5 h-8.5 rounded-lg border border-[#e8edf4] bg-white cursor-pointer text-gray-500 text-base flex items-center justify-center shadow-sm">›</button>
            </div>
          </div>
          <Swiper onSwiper={s=>swiperRef.current=s} slidesPerView={4} spaceBetween={16} grabCursor
            breakpoints={{ 0:{slidesPerView:1.3},480:{slidesPerView:2},768:{slidesPerView:3},1024:{slidesPerView:4} }}>
            {relatedProducts.map(item=>(
              <SwiperSlide key={item.id} className="pb-2 h-auto">
                <ProductCard product={item} saved={saved.includes(item.id)} onToggleSave={()=>setSaved(p=>p.includes(item.id)?p.filter(x=>x!==item.id):[...p,item.id])}/>
              </SwiperSlide>
            ))}
          </Swiper>
        </div>

      </div>
    </div>
  );
}
