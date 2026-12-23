"""M7 Kesinti · Gizlediği karar: kesinti kalemleri, kime uygulandığı, hesap tabanı
ve kuruş yuvarlaması. Her kalem brütten ayrı hesaplanır ve ayrı yuvarlanır.
"mustahsil" kalemleri yalnızca müstahsil üreticiye, "herkes" kalemleri herkese."""
from .temel import kurus


def birlesik(teslimat_kesintileri, guncel_kesintiler):
    """B-37: yasal kesintiler ödeme günündeki (güncel) oranla, kooperatifin kendi
    kesintileri ("yasal": false) teslimat anındaki oranla hesaplanır."""
    return ([k for k in guncel_kesintiler if k.get("yasal", True)]
            + [k for k in teslimat_kesintileri if not k.get("yasal", True)])


def kesintiler(brut, kurallar, mustahsil):
    return [{"ad": k["ad"], "oran": k["oran"], "tutar": kurus(brut * k["oran"] / 100)}
            for k in kurallar["kesintiler"] if k["kime"] == "herkes" or mustahsil]
