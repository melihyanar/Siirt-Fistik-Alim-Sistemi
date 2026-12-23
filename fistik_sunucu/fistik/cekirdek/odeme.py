"""M8 Ödeme · Gizlediği karar: bir ödemenin hangi teslimatları kapsadığı ve nasıl
hesaplandığı. Kesintiler teslimat başına hesaplanıp toplanır: yasal kesintiler ödeme
günündeki oranla (B-37), kooperatifin kendi kesintileri teslimat anındaki oranla.
Avans, kesinti sonrası kalandan düşülür."""
from .hesap import mahsup
from .kesinti import birlesik, kesintiler


def odeme_hesapla(teslimatlar, acik_avans, mustahsil, guncel_kesintiler=None):
    toplam = {}
    for t in teslimatlar:
        kur = t["kurallar"]
        if guncel_kesintiler is not None:
            kur = {**kur, "kesintiler": birlesik(kur["kesintiler"], guncel_kesintiler)}
        for k in kesintiler(t["tutar"], kur, mustahsil):
            m = toplam.setdefault(k["ad"], {"ad": k["ad"], "oran": k["oran"], "tutar": 0})
            m["tutar"] += k["tutar"]
    brut = sum(t["tutar"] for t in teslimatlar)
    kes = list(toplam.values())
    kes_toplam = sum(k["tutar"] for k in kes)
    m = mahsup(acik_avans, brut - kes_toplam)
    return {"teslimatlar": [t["id"] for t in teslimatlar], "brut": brut, "kesintiler": kes,
            "kesinti": kes_toplam, "mahsup": m, "net": brut - kes_toplam - m}
