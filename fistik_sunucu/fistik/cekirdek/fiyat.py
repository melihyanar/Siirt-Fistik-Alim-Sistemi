"""M4 Fiyat · Gizlediği karar: bir teslimata hangi anın fiyatının uygulandığı.

Fiyat, fıstığın TARTILDIĞI anda (dolu tartım) kilitlenir; sonradan girilen fiyat
önceki teslimatları değiştirmez (ADR-003, güncellendi). O an geçerli fiyat
yoksa teslimat "Fiyat bekliyor" kalır ve AYNI GÜN sonra girilen ilk fiyatla fiyatlanır;
başka günün fiyatı uygulanmaz (B-35). O gün hiç fiyat girilmediyse yönetici o gün için
sonradan fiyat girer."""
from .temel import KuralHatasi, kurus

SINIFLAR = ("A", "B", "C")


def fiyat_dogrula(fiyatlar):
    for s in SINIFLAR:
        v = fiyatlar.get(s)
        if not (isinstance(v, int) and not isinstance(v, bool) and v > 0):
            raise KuralHatasi("A, B ve C sınıflarının fiyatı 0'dan büyük tam sayı (kuruş/kg) olmalı.")


def fiyatlama_ani(teslimat):
    return teslimat["an_dolu"]


def gecerli_fiyat(gunun_fiyatlari, an):
    uygun = [f for f in gunun_fiyatlari if f["an"] <= an]
    return max(uygun, key=lambda f: (f["an"], f["id"])) if uygun else None


def teslimat_fiyati(gunun_fiyatlari, an):
    """Tartım anında geçerli fiyat; yoksa aynı gün tartımdan sonra girilen ilk fiyat."""
    f = gecerli_fiyat(gunun_fiyatlari, an)
    if f:
        return f
    sonra = [f for f in gunun_fiyatlari if f["an"] > an]
    return min(sonra, key=lambda f: (f["an"], f["id"])) if sonra else None


def tutar(kg, birim_kurus):
    return kurus(kg * birim_kurus)
