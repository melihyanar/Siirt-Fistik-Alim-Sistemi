"""M3 Kalite · Gizlediği karar: sınıf eşikleri (çıtlak oranı) ve nem düşümü.

Nem eşiği aşılırsa FAZLASI kadar ağırlık düşülür: %9 nemde net × %2.
Nem ret sınırının üstündeki fıstık alınmaz (tam sınır alınır)."""
from .temel import KuralHatasi, r1, sayi


def olcum_dogrula(nem, citlak):
    for ad, v in (("Nem", nem), ("Çıtlak oranı", citlak)):
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 100:
            raise KuralHatasi(f"{ad} 0–100 arasında olmalı.")


def sinif(citlak, ayar):
    for s in ayar["siniflar"]:
        if citlak >= s["citlak_min"]:
            return s["ad"]
    return ayar["siniflar"][-1]["ad"]


def nem_dusumu(net_kg, nem, ayar):
    fazla = max(0.0, r1(nem - ayar["nem_esik"]))
    return r1(net_kg * fazla / 100)


def yabanci_dogrula(yabanci):
    if not isinstance(yabanci, (int, float)) or isinstance(yabanci, bool) or not 0 <= yabanci < 100:
        raise KuralHatasi("Yabancı madde oranı 0 ile 100 arasında olmalı (100 hariç).")


def yabanci_dusumu(net_kg, yabanci):
    """B-34: sap, taş, boş kabuk gibi yabancı madde oranı kadar ağırlık netten düşülür."""
    return r1(net_kg * yabanci / 100)


def degerlendir(net_kg, nem, citlak, ayar):
    """Döner: {sinif, nemDusum, kg, ret}. ret doluysa fıstık alınmaz."""
    olcum_dogrula(nem, citlak)
    if nem > ayar["nem_red"]:
        return {"sinif": None, "nemDusum": None, "kg": 0.0,
                "ret": f"Nem %{sayi(nem)}; %{sayi(ayar['nem_red'])} üstünde fıstık alınmaz."}
    d = nem_dusumu(net_kg, nem, ayar)
    return {"sinif": sinif(citlak, ayar), "nemDusum": d, "kg": r1(net_kg - d), "ret": None}
