"""M6 Hak ediş ve avans · Gizlediği karar: avans tavanı ve avansın
hangi ödemeden, hangi sırayla mahsup edildiği."""
from .temel import KuralHatasi, tl


def avans_kontrol(tutar, acik_hak_edis, acik_avans, ayar):
    """K5.1–K5.3. Döner: verilebilecek en yüksek tutar."""
    if not (isinstance(tutar, int) and not isinstance(tutar, bool) and tutar > 0):
        raise KuralHatasi("Avans tutarı 0'dan büyük tam sayı (kuruş) olmalı.")
    if acik_hak_edis == 0:
        raise KuralHatasi("Fiyatlanmış ve ödenmemiş teslimatı olmayan üreticiye avans verilemez.")
    tavan = acik_hak_edis * ayar["avans_oran"] // 100 - acik_avans
    if tutar > tavan:
        raise KuralHatasi(
            f"Avans hak edişin %{ayar['avans_oran']}'sini aşamaz: en fazla {tl(max(tavan, 0))} "
            f"verilebilir (verilmiş avans düşülerek).")
    return tavan


def mahsup(acik_avans, kesinti_sonrasi):
    """Avans, ödemeden en fazla kesinti sonrası kalan kadar düşülür (net < 0 olmaz)."""
    return min(acik_avans, kesinti_sonrasi)
