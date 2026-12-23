"""M5 Teslimat yaşam döngüsü · Gizlediği karar: hangi durumda hangi olaya izin
verildiği (ADR-005). Belgedeki geçiş tablosuyla birebir aynıdır.

Tartım sürerken iptali kantarcı da yapabilir; tartımdan sonra, ödeme hazırlanana kadar
yalnızca yönetici gerekçe yazarak iptal eder (B-39). Ödeme hazırlanmadan önce yönetici
tartım ve kalite değerlerini gerekçe yazarak düzeltebilir (B-16). Üretici, ödemesi hazırlanana
kadar fiyatı ya da sınıfı kabul etmeyip satışı reddedebilir: teslimat iptal olur, mal geri verilir."""
from .temel import KuralHatasi

TARTILIYOR = "Tartılıyor"
TARTILDI = "Tartıldı"
FIYAT_BEKLIYOR = "Fiyat bekliyor"
FIYATLANDI = "Fiyatlandı"
ITIRAZDA = "İtirazda"
ODEME_HAZIR = "Ödeme hazırlandı"
ODENDI = "Ödendi"
REDDEDILDI = "Reddedildi"
IPTAL = "İptal edildi"

DURUMLAR = (TARTILIYOR, TARTILDI, FIYAT_BEKLIYOR, FIYATLANDI, ITIRAZDA, ODEME_HAZIR, ODENDI, REDDEDILDI, IPTAL)
KABUL = {FIYAT_BEKLIYOR, FIYATLANDI, ITIRAZDA, ODEME_HAZIR, ODENDI}   # depoya girmiş sayılanlar
ODENMEMIS = {FIYATLANDI, ODEME_HAZIR}                                  # hakedişe sayılan, ödenmemiş

IZIN = {
    TARTILIYOR: {"bos_tartim", "iptal"},
    TARTILDI: {"kalite", "iptal", "duzeltme"},                      # B-39, B-16
    FIYAT_BEKLIYOR: {"fiyat", "itiraz", "iptal", "duzeltme", "satis_ret"},   # B-14, B-39, B-16
    FIYATLANDI: {"itiraz", "odeme_hazirla", "iptal", "duzeltme", "satis_ret"},  # satis_ret: üretici satmaktan vazgeçer
    ITIRAZDA: {"itiraz_sonucu", "iptal"},
    ODEME_HAZIR: {"odeme_onay", "odeme_ret"},
    ODENDI: set(),
    REDDEDILDI: set(),
    IPTAL: set(),
}

OLAY_ADI = {"bos_tartim": "boş tartım", "kalite": "kalite girişi", "fiyat": "fiyatlandırma",
            "itiraz": "itiraz", "itiraz_sonucu": "itiraz sonucu", "odeme_hazirla": "ödeme hazırlığı",
            "odeme_onay": "ödeme onayı", "odeme_ret": "ödeme reddi", "iptal": "iptal", "duzeltme": "düzeltme",
            "satis_ret": "satış reddi"}


def izinli_mi(durum, olay):
    return olay in IZIN[durum]


def gecis_kontrol(teslimat, olay):
    if not izinli_mi(teslimat["durum"], olay):
        raise KuralHatasi(
            f"“{teslimat['durum']}” durumundaki {teslimat['id']} teslimatına {OLAY_ADI[olay]} yapılamaz.")
