from app.models.user import User
from app.models.kategori import Kategori
from app.models.brand import Brand
from app.models.produk import Produk
from app.models.gambar_produk import GambarProduk
from app.models.spesifikasi_produk import SpesifikasiProduk
from app.models.promo import Promo
from app.models.promo_produk import PromoProduk
from app.models.cabang import Cabang
from app.models.aktivitas import Aktivitas
from app.models.kontak import Kontak
from app.models.favorit import Favorit
from app.models.penjualan_produk import PenjualanProduk
from app.models.settings import Setting

__all__ = [
    "User","Kategori","Brand","Produk","GambarProduk","SpesifikasiProduk","Promo","PromoProduk",
    "Cabang","Aktivitas","Kontak","Favorit","PenjualanProduk","Setting",
]
