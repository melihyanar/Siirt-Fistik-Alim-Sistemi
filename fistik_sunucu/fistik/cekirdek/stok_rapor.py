"""M9 Stok · Gizlediği karar: stokun hangi birimde tutulduğu (kalite sınıfı A/B/C).
M10 Raporlama · Gizlediği karar: "gün"ün tanımı (fıstığın tartıldığı takvim günü)
ve rapor içeriği."""
from .durum import KABUL, REDDEDILDI
from .fiyat import SINIFLAR
from .temel import KuralHatasi, r1


def stok_hesapla(teslimatlar, cikislar, sinif):
    giren = sum(t["kg"] for t in teslimatlar if t["durum"] in KABUL and t["sinif"] == sinif)
    cikan = sum(c["kg"] for c in cikislar if c["sinif"] == sinif)
    return r1(giren - cikan)


def sinif_kontrol(sinif):
    if sinif not in SINIFLAR:
        raise KuralHatasi("Sınıf A, B ya da C olmalı.")


def stok_cikis_kontrol(sinif, kg, mevcut):
    sinif_kontrol(sinif)
    if not isinstance(kg, (int, float)) or isinstance(kg, bool) or not kg > 0:
        raise KuralHatasi("Çıkış miktarı 0'dan büyük olmalı.")
    if kg > mevcut:
        raise KuralHatasi(f"{sinif} sınıfı stokta yalnızca {mevcut} kg var.")


def rapor_gunu(teslimat):
    return teslimat["an_dolu"].date()


def gun_sonu_raporu(gunun_teslimatlari):
    kabul = [t for t in gunun_teslimatlari if t["durum"] in KABUL]
    return {
        "teslimat": len(gunun_teslimatlari),
        "kabul": len(kabul),
        "ret": sum(1 for t in gunun_teslimatlari if t["durum"] == REDDEDILDI),
        "kg": {s: r1(sum(t["kg"] for t in kabul if t["sinif"] == s)) for s in SINIFLAR},
        "tutar": sum(t.get("tutar") or 0 for t in kabul),
    }
