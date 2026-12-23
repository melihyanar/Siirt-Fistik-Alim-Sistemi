# Kaynak: B-42 (IBAN değişikliği), kayıt düzeltme, pasife alma, silme ve personel yönetimi.
import pytest

from conftest import Hata, fiyat, iban_uret, teslimat, uretici


def duzenle(s, uid, rol="yonetici", **g):
    return s.ham(rol, "POST", f"/ureticiler/{uid}/duzenle", g)


# --- üretici bilgisi düzeltme -------------------------------------------------
def test_kantarci_telefon_ve_cks_duzeltir(s):
    uid = uretici(s)
    kod, v = duzenle(s, uid, "kantarci", telefon="05321112233", cks="CKS-1234")
    assert kod == 200, v
    assert v["telefon"] == "0532 111 22 33" and v["cks"] == "CKS-1234"
    assert any("telefon" in d["mesaj"] for d in s._c("yonetici", "GET", "/denetim"))


def test_ad_iban_mustahsil_yalnizca_yonetici_degistirir(s):
    uid = uretici(s)
    for rol in ("kantarci", "muhasebe", "eksper"):
        kod, _ = duzenle(s, uid, rol, ad="Başka Ad", gerekce="Nüfus kaydı değişti")
        assert kod == 403
    kod, v = duzenle(s, uid, ad="Ayşe Yeni Soyad", gerekce="Evlilik nedeniyle soyadı değişti")
    assert kod == 200 and v["ad"] == "Ayşe Yeni Soyad"


def test_onemli_degisiklik_gerekce_ister(s):
    uid = uretici(s)
    kod, v = duzenle(s, uid, mustahsil=False)
    assert kod == 422 and "gerekçe" in v["hata"]


def test_iban_kimlik_gorulmeden_degismez(s):
    uid = uretici(s)
    yeni = iban_uret(424242)
    kod, v = duzenle(s, uid, iban=yeni, gerekce="Üretici yeni hesap açtı")
    assert kod == 422 and "kimli" in v["hata"]
    kod, v = duzenle(s, uid, iban=yeni, gerekce="Üretici yeni hesap açtı", kimlikGoruldu=True)
    assert kod == 200 and v["iban"] == yeni


def test_onay_bekleyen_odeme_varken_iban_degismez(s):
    fiyat(s)
    uid, _ = teslimat(s)
    s.hazirla(uid)
    kod, v = duzenle(s, uid, iban=iban_uret(777), gerekce="Yeni hesap", kimlikGoruldu=True)
    assert kod == 422 and "Onay bekleyen" in v["hata"]


def test_gecersiz_yeni_iban_reddedilir_ve_kayit_degismez(s):
    uid = uretici(s)
    eski = s.uretici_kaydi(uid)["iban"]
    kod, _ = duzenle(s, uid, iban="TR000000000000000000000000", gerekce="Yeni hesap", kimlikGoruldu=True)
    assert kod == 422
    assert s.uretici_kaydi(uid)["iban"] == eski


def test_degisen_bilgi_yoksa_reddedilir(s):
    uid = uretici(s)
    kod, _ = duzenle(s, uid, "kantarci", telefon="")
    assert kod == 422


# --- pasife alma ve silme -------------------------------------------------------
def test_pasif_ureticiye_tartim_ve_avans_yapilmaz(s):
    fiyat(s)
    uid, _ = teslimat(s)
    kod, v = s.ham("yonetici", "POST", f"/ureticiler/{uid}/pasif", {"gerekce": "Kooperatiften ayrıldı"})
    assert kod == 200 and v["aktif"] is False
    with pytest.raises(Hata) as e:
        s.tartim(uid, 1500)
    assert e.value.kod == 422
    with pytest.raises(Hata):
        s.avans_talep(uid, 1000)
    # açık işi sürer: hakedişi ödenebilir
    s.ode(uid)
    kod, v = s.ham("yonetici", "POST", f"/ureticiler/{uid}/etkin", {})
    assert kod == 200 and v["aktif"] is True
    s.tartim(uid, 1500)


def test_pasife_alma_gerekce_ister_ve_yalnizca_yonetici(s):
    uid = uretici(s)
    assert s.ham("muhasebe", "POST", f"/ureticiler/{uid}/pasif", {"gerekce": "Ayrıldı gitti"})[0] == 403
    assert s.ham("yonetici", "POST", f"/ureticiler/{uid}/pasif", {"gerekce": ""})[0] == 422


def test_islemi_olmayan_kayit_silinir(s):
    uid = uretici(s)
    kod, _ = s.ham("yonetici", "POST", f"/ureticiler/{uid}/sil", {"gerekce": "Yanlışlıkla iki kez açıldı"})
    assert kod == 200
    assert s.ham("muhasebe", "GET", f"/ureticiler/{uid}")[0] == 404
    assert s.giris(uid, s.uretici_parola[uid])[0] == 401
    assert any("silindi" in d["mesaj"] for d in s._c("yonetici", "GET", "/denetim"))


def test_teslimati_olan_uretici_silinmez(s):
    uid = uretici(s)
    s.tartim(uid, 1500)
    kod, v = s.ham("yonetici", "POST", f"/ureticiler/{uid}/sil", {"gerekce": "Yanlış kayıt sanıldı"})
    assert kod == 422 and "Pasife" in v["hata"]


# --- personel -------------------------------------------------------------------
def test_yonetici_personel_ekler_yeni_personel_girer(s):
    kod, v = s.ham("yonetici", "POST", "/personel", {"kullaniciAdi": "kantar2", "ad": "Veli Kaya",
                                                       "rol": "kantarci", "parola": "Kantar2-2026"})
    assert kod == 201, v
    kod, v = s.giris("kantar2", "Kantar2-2026")
    assert kod == 200 and v["kullanici"]["rol"] == "kantarci"
    assert s.ham("muhasebe", "POST", "/personel", {"kullaniciAdi": "x12", "ad": "Ali Can", "rol": "kantarci",
                                                   "parola": "Parola123"})[0] == 403


@pytest.mark.parametrize("ka,rol,parola", [("Ab", "kantarci", "Parola123"), ("u-001", "uretici", "Parola123"),
                                           ("yeni1", "kantarci", "kisa1"), ("yeni2", "kantarci", "sadeceharf")])
def test_personel_kurallari(s, ka, rol, parola):
    kod, _ = s.ham("yonetici", "POST", "/personel", {"kullaniciAdi": ka, "ad": "Ali Can", "rol": rol, "parola": parola})
    assert kod == 422


def test_kapatilan_hesap_giremez_ve_oturumu_duser(s):
    kod, _ = s.ham("yonetici", "POST", "/personel/eksper/duzenle", {"aktif": False})
    assert kod == 200
    assert s.ham("eksper", "GET", "/teslimatlar")[0] == 401
    kod, v = s.giris("eksper", "Eksper-2026")
    assert kod == 401 and "kapatıldı" in v["hata"]
    s.ham("yonetici", "POST", "/personel/eksper/duzenle", {"aktif": True})
    assert s.giris("eksper", "Eksper-2026")[0] == 200


def test_son_yonetici_ve_kendi_hesabi_kapatilamaz(s):
    assert s.ham("yonetici", "POST", "/personel/yonetici/duzenle", {"aktif": False})[0] == 422
    s.ham("yonetici", "POST", "/personel", {"kullaniciAdi": "mudur2", "ad": "Zeynep Ak", "rol": "yonetici",
                                           "parola": "Mudur2-2026"})
    assert s.ham("yonetici", "POST", "/personel/yonetici/duzenle", {"aktif": False})[0] == 422  # kendisi
    assert s.ham("yonetici", "POST", "/personel/yonetici/duzenle", {"rol": "muhasebe"})[0] == 422


def test_rol_degisikligi_acik_oturumda_hemen_gecerli(s):
    s.ham("yonetici", "POST", "/personel/eksper/duzenle", {"rol": "muhasebe"})
    assert s.ham("eksper", "GET", "/ben")[1]["rol"] == "muhasebe"
    uid = uretici(s)  # eski rolün yetkisi de hemen düşer: artık kalite giremez
    s.tartim(uid, 1500)
    tid = s.teslimatlar()[0]["id"]
    s.bos(tid, 1000, 10)
    assert s.ham("eksper", "POST", f"/teslimatlar/{tid}/kalite", {"nem": 8, "citlak": 88})[0] == 403


def test_parola_sifirlama_kilidi_acar(s):
    for _ in range(5):
        s.giris("kantarci", "yanlis-parola1")
    assert "kilit" in s.giris("kantarci", "Kantar-2026")[1]["hata"]
    kod, v = s.ham("yonetici", "POST", "/personel/kantarci/parola-sifirla", {})
    assert kod == 200
    assert s.giris("kantarci", v["yeniParola"])[0] == 200


def test_uretici_parolasi_sifirlanir(s):
    uid = uretici(s)
    kod, v = s.ham("yonetici", "POST", f"/ureticiler/{uid}/parola-sifirla", {})
    assert kod == 200
    assert s.giris(uid, s.uretici_parola[uid])[0] == 401
    assert s.giris(uid, v["yeniParola"])[0] == 200


def test_kullanici_kendi_parolasini_degistirir(s):
    assert s.ham("kantarci", "POST", "/parola", {"eski": "yanlis", "yeni": "YeniParola9"})[0] == 422
    assert s.ham("kantarci", "POST", "/parola", {"eski": "Kantar-2026", "yeni": "YeniParola9"})[0] == 200
    assert s.giris("kantarci", "Kantar-2026")[0] == 401
    assert s.giris("kantarci", "YeniParola9")[0] == 200
