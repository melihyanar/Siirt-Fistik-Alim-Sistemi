"""Roller, giriş ve hesap kilidi. "Herkes yalnızca kendi işini görür":
her rol yalnızca kendi işlemlerini yapabilir; üretici yalnızca kendi kayıtlarını görür."""
import pytest

from conftest import fiyat, iban_uret, tc_uret, teslimat, uretici

# işlem → (yöntem, yol şablonu, gövde, izinli roller)
ISLEMLER = {
    "uretici_kaydet": ("POST", "/ureticiler", lambda c: {"ad": "Yeni Üretici", "tc": tc_uret(), "iban": iban_uret()}, {"kantarci", "yonetici"}),
    "tartim": ("POST", "/teslimatlar", lambda c: {"ureticiId": c["uid"], "doluKg": 1500}, {"kantarci"}),
    "kalite": ("POST", "/teslimatlar/{tid}/kalite", lambda c: {"nem": 8.0, "citlak": 88}, {"eksper"}),
    "fiyat": ("POST", "/fiyatlar", lambda c: {"A": 41000, "B": 36000, "C": 29000}, {"yonetici"}),
    "avans": ("POST", "/ureticiler/{uid2}/avans", lambda c: {"tutar": 100_000}, {"muhasebe", "yonetici"}),
    "odeme_hazirla": ("POST", "/ureticiler/{uid2}/odemeler", lambda c: {}, {"muhasebe"}),
    "ayar": ("POST", "/ayarlar", lambda c: {"avans_oran": 40}, {"yonetici"}),
}
ROLLER = ["kantarci", "eksper", "muhasebe", "yonetici"]


def baglam(s):
    fiyat(s)
    uid = uretici(s)
    tid = s.tartim(uid, 2000)
    s.bos(tid, 1000, 20)
    uid2, _ = teslimat(s)
    return {"uid": uid, "tid": tid, "uid2": uid2}


DURUMLAR = [(i, r) for i in ISLEMLER for r in ROLLER]


@pytest.mark.parametrize("islem,rol", DURUMLAR, ids=[f"{i}-{r}" for i, r in DURUMLAR])
def test_rol_yalnizca_kendi_isini_yapar(s, islem, rol):
    c = baglam(s)
    yontem, yol, govde, izinli = ISLEMLER[islem]
    kod, veri = s.ham(rol, yontem, yol.format(**c), govde(c))
    if rol in izinli:
        assert kod in (200, 201), veri
    else:
        assert kod == 403, (kod, veri)


def test_giris_yapmadan_islem_yapilamaz(s):
    kod, _ = s.ham(None, "GET", "/teslimatlar")
    assert kod == 401


def test_odemeyi_muhasebe_onaylayamaz(s):
    fiyat(s)
    uid, _ = teslimat(s)
    no = s.hazirla(uid)["no"]
    kod, _ = s.ham("muhasebe", "POST", f"/odemeler/{no}/onay")
    assert kod == 403


def test_uretici_yalnizca_kendi_fisini_gorur(s):
    fiyat(s)
    u1, t1 = teslimat(s)
    u2, t2 = teslimat(s)
    s.uretici_girisi(u1)
    assert s.ham(u1, "GET", f"/teslimatlar/{t1}")[0] == 200
    assert s.ham(u1, "GET", f"/teslimatlar/{t2}")[0] == 403
    kod, veri = s.ham(u1, "GET", "/teslimatlar")
    assert kod == 200 and {t["id"] for t in veri} == {t1}


def test_uretici_dokumu(s):
    fiyat(s)
    uid, tid = teslimat(s)
    s.ode(uid)
    s.uretici_girisi(uid)
    kod, d = s.ham(uid, "GET", "/dokum")
    assert kod == 200 and d["teslimatlar"][0]["durum"] == "Ödendi" and d["odemeler"][0]["net"] == 37_566_144


def test_uretici_personel_islemi_yapamaz(s):
    fiyat(s)
    uid, tid = teslimat(s)
    s.uretici_girisi(uid)
    assert s.ham(uid, "POST", "/fiyatlar", {"A": 1, "B": 1, "C": 1})[0] == 403
    assert s.ham(uid, "GET", "/ureticiler")[0] == 403


def test_yanlis_parola_reddedilir(s):
    kod, _ = s.giris("kantarci", "yanlis-parola")
    assert kod == 401


def test_bes_hatali_denemede_hesap_kilitlenir(s):
    for _ in range(5):
        s.giris("eksper", "yanlis-parola")
    kod, veri = s.giris("eksper", "Eksper-2026")
    assert kod == 401 and "kilit" in veri["hata"].lower()


def test_kilit_bes_dakika_sonra_acilir(s):
    for _ in range(5):
        s.giris("eksper", "yanlis-parola")
    s.ileri(5)
    assert s.giris("eksper", "Eksper-2026")[0] == 200


def test_kilit_dort_dakika_sonra_hala_suruyor(s):
    for _ in range(5):
        s.giris("eksper", "yanlis-parola")
    s.ileri(4)
    assert s.giris("eksper", "Eksper-2026")[0] == 401


def test_dort_hatali_deneme_kilitlemez(s):
    for _ in range(4):
        s.giris("eksper", "yanlis-parola")
    assert s.giris("eksper", "Eksper-2026")[0] == 200
