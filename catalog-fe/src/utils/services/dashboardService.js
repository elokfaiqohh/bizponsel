import api from "../api";

// TOTAL PRODUK
export const getTotalProduk = async () => {
  const res = await api("/produk?per_page=1");
  return res?.data?.total ?? res?.total ?? 0;
};

export const getPromoAktif = async () => {
  const res = await api("/promo?status=aktif&per_page=1");
  return res?.data?.total ?? res?.meta?.aktif_count ?? res?.data?.data?.length ?? 0;
};

// TOTAL CABANG
export const getTotalCabang = async () => {
  const res = await api("/cabang");
  const list = Array.isArray(res?.data) ? res.data : (Array.isArray(res) ? res : []);
  return list.length;
};
