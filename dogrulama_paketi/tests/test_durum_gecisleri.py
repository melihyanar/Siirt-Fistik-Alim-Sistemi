"""Durum makinesinden türetilen testler: her izinli geçiş için bir olumlu test,
geçiş tablosundaki her "—" hücresi için bir olumsuz test. Olumsuz testte istek
reddedilmeli ve teslimatın durumu değişmemelidir.

"?" hücreleri (müşteriye sorulmamış kararlar) burada SINANMAZ; AÇIK listesinde durur.
"""
import pytest

from conftest import Hata, fiyat, uretici

DURUMLAR = ["Tartılıyor", "Tartıldı", "Fiyat bekliyor", "Fiyatlandı", "İtirazda",
            "Ödeme hazırlandı", "Ödendi", "Reddedildi", "İptal edildi"]
OLAYLAR = ["bos", "kalite", "itiraz", "sonuc", "hazirla", "onay", "ret", "iptal", "duzelt"]
IZINLI = {
    ("Tartılıyor", "bos"): "Tartıldı", ("Tartılıyor", "iptal"): "İptal edildi",
    ("Tartıldı", "kalite"): "Fiyatlandı",
    ("Fiyatlandı", "itiraz"): "İtirazda", ("Fiyatlandı", "hazirla"): "Ödeme hazırlandı",
    ("İtirazda", "sonuc"): "Fiyatlandı",
    ("Ödeme hazırlandı", "onay"): "Ödendi", ("Ödeme hazırlandı", "ret"): "Fiyatlandı",
    # B-39: tartımdan sonra, ödeme hazırlanana kadar yönetici gerekçeyle iptal eder
    ("Tartıldı", "iptal"): "İptal edildi", ("Fiyat bekliyor", "iptal"): "İptal edildi",
    ("Fiyatlandı", "iptal"): "İptal edildi", ("İtirazda", "iptal"): "İptal edildi",
    # B-14: itiraz ödeme hazırlanana kadar açılabilir
    ("Fiyat bekliyor", "itiraz"): "İtirazda",
    # B-16: ödeme öncesi yönetici düzeltmesi durumu değiştirmez (değerler yeniden hesaplanır)
    ("Tartıldı", "duzelt"): "Tartıldı", ("Fiyat bekliyor", "duzelt"): "Fiyat bekliyor",
    ("Fiyatlandı", "duzelt"): "Fiyatlandı",
}
# Müşteriye sorulmamış ("?") hücreler: belgedeki geçiş tablosuyla aynı. Sınanmaz.
ACIK = {("Reddedildi", "itiraz"), ("Reddedildi", "kalite")}


def durumda(s, durum):
    """İstenen durumda bir teslimat üretir; (uid, tid, odeme_no) döner."""
    uid = uretici(s)
    tid = s.tartim(uid, 2000)
    if durum == "Tartılıyor":
        return uid, tid, None
    if durum == "İptal edildi":
        s.iptal(tid)
        return uid, tid, None
    s.bos(tid, 1000, 20)
    if durum == "Tartıldı":
        return uid, tid, None
    if durum == "Fiyat bekliyor":
        s.kalite(tid, 9.0, 88)
        return uid, tid, None
    fiyat(s)
    if durum == "Reddedildi":
        s.kalite(tid, 16.0, 88)
        return uid, tid, None
    s.kalite(tid, 9.0, 88)
    no = None
    if durum == "İtirazda":
        s.itiraz(tid)
    elif durum == "Ödeme hazırlandı":
        no = s.hazirla(uid)["no"]
    elif durum == "Ödendi":
        no = s.ode(uid)["no"]
    return uid, tid, no


def uygula(s, olay, uid, tid, no):
    return {
        "bos": lambda: s.bos(tid, 900, 0),
        "kalite": lambda: s.kalite(tid, 8.0, 88),
        "itiraz": lambda: s.itiraz(tid),
        "sonuc": lambda: s.itiraz_sonuc(tid, 8.0, 88),
        "hazirla": lambda: s.hazirla(uid),
        "onay": lambda: s.onay(no or "M-9999"),
        "ret": lambda: s.ret(no or "M-9999"),
        "iptal": lambda: s.iptal(tid, neden="Yanlış üreticiye açılmış"),
        "duzelt": lambda: s.duzelt(tid, bos=990),
    }[olay]()


YASAK = [(d, o) for d in DURUMLAR for o in OLAYLAR if (d, o) not in IZINLI and (d, o) not in ACIK]


@pytest.mark.parametrize("durum,olay", YASAK, ids=[f"{d}+{o}" for d, o in YASAK])
def test_yasak_gecis_reddedilir_durum_degismez(s, durum, olay):
    uid, tid, no = durumda(s, durum)
    with pytest.raises(Hata):
        uygula(s, olay, uid, tid, no)
    assert s.teslimat(tid)["durum"] == durum


@pytest.mark.parametrize("durum,olay", list(IZINLI), ids=[f"{d}+{o}" for d, o in IZINLI])
def test_izinli_gecis(s, durum, olay):
    if durum != "Fiyat bekliyor":
        fiyat(s)
    uid, tid, no = durumda(s, durum)
    uygula(s, olay, uid, tid, no)
    assert s.teslimat(tid)["durum"] == IZINLI[(durum, olay)]


def test_kalitede_fiyat_yoksa_fiyat_bekliyor(s):
    uid, tid, _ = durumda(s, "Tartıldı")
    s.kalite(tid, 9.0, 88)
    assert s.teslimat(tid)["durum"] == "Fiyat bekliyor"


def test_kalitede_nem_15_ustu_reddedildi(s):
    fiyat(s)
    uid, tid, _ = durumda(s, "Tartıldı")
    s.kalite(tid, 15.5, 88)
    assert s.teslimat(tid)["durum"] == "Reddedildi"


def test_itiraz_sonucunda_ret(s):
    uid, tid, _ = durumda(s, "İtirazda")
    s.itiraz_sonuc(tid, 15.5, 88)
    assert s.teslimat(tid)["durum"] == "Reddedildi"


def test_bekleyen_fiyat_girilince_fiyatlanir(s):
    uid, tid, _ = durumda(s, "Fiyat bekliyor")
    fiyat(s)
    assert s.teslimat(tid)["durum"] == "Fiyatlandı"
