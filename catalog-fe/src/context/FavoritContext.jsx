// import { createContext, useContext, useState, useEffect, useCallback } from "react";
// import { getFavorit, addFavorit, removeFavorit } from "../utils/services/favoritService";

// const FavoritContext = createContext(null);

// export function FavoritProvider({ children }) {
//   const [savedMap, setSavedMap] = useState({});

//   const load = useCallback(async () => {
//     try {
//       const res = await getFavorit();
//       const data = res?.data || res || [];
//       const map = {};
//       data.forEach((item) => { map[item.produk.id] = true; });
//       setSavedMap(map);
//     } catch {
//       // belum login, savedMap tetap kosong
//     }
//   }, []);

//   useEffect(() => {
//     load();
//   }, [load]);

//   const toggleSave = useCallback(async (productId) => {
//     const isSaved = !!savedMap[productId];
//     setSavedMap((prev) => ({ ...prev, [productId]: !isSaved }));
//     try {
//       if (isSaved) {
//         await removeFavorit(productId);
//       } else {
//         await addFavorit(productId);
//       }
//     } catch {
//       setSavedMap((prev) => ({ ...prev, [productId]: isSaved }));
//     }
//   }, [savedMap]);

//   return (
//     <FavoritContext.Provider value={{ savedMap, toggleSave, reload: load }}>
//       {children}
//     </FavoritContext.Provider>
//   );
// }

// export function useFavorit() {
//   return useContext(FavoritContext);
// }


import { createContext, useContext, useState, useEffect, useCallback } from "react";
import { getFavorit, addFavorit, removeFavorit } from "../utils/services/favoritService";
import { toastSuccess, toastError } from "../utils/swal";

const FavoritContext = createContext({
  savedMap: {},
  toggleSave: () => {},
  reload: () => {},
});

const hasToken = () => !!localStorage.getItem("token");

export function FavoritProvider({ children }) {
  const [savedMap, setSavedMap] = useState({});

  const load = useCallback(async () => {
    if (!hasToken()) {
      setSavedMap({});
      return;
    }
    try {
      const res = await getFavorit();
      const data = Array.isArray(res?.data) ? res.data : [];
      const map = {};
      data.forEach((item) => {
        if (item?.produk?.id) {
          map[item.produk.id] = true;
        }
      });
      setSavedMap(map);
    } catch (err) {
      if (err?.status === 401) {
        setSavedMap({});
        return;
      }
      setSavedMap({});
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const toggleSave = useCallback(async (productId) => {
    if (!hasToken()) {
      toastError("Silakan masuk untuk menyimpan favorit");
      return;
    }
    const isSaved = !!savedMap[productId];
    setSavedMap((prev) => ({ ...prev, [productId]: !isSaved }));
    try {
      if (isSaved) {
        await removeFavorit(productId);
        toastSuccess("Produk dihapus dari wishlist");
      } else {
        await addFavorit(productId);
        toastSuccess("Produk ditambahkan ke wishlist");
      }
    } catch (err) {
      setSavedMap((prev) => ({ ...prev, [productId]: isSaved }));
      if (err?.status === 401) {
        toastError("Sesi berakhir, silakan masuk kembali");
      } else {
        toastError(isSaved ? "Gagal menghapus dari wishlist" : "Gagal menambahkan ke wishlist");
      }
    }
  }, [savedMap]);

  return (
    <FavoritContext.Provider value={{ savedMap, toggleSave, reload: load }}>
      {children}
    </FavoritContext.Provider>
  );
}

export function useFavorit() {
  const ctx = useContext(FavoritContext);
  if (!ctx) return { savedMap: {}, toggleSave: () => {}, reload: () => {} };
  return ctx;
}