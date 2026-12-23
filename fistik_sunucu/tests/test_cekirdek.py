"""Çekirdek modüllerin birim testleri (beyaz kutu). Kara kutu kabul testleri
ayrı pakettedir (dogrulama_paketi). Çalıştırma: python -m pytest -q tests"""
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fistik.ayarlar import GUVENLIK, VARSAYILAN as A
from fistik.cekirdek import durum as D
from fistik.cekirdek import fiyat as F
from fistik.cekirdek import hesap, kalite, kesinti, kimlik, odeme, tartim, uretici
from fistik.cekirdek.temel import KuralHatasi, kurus, r1


def test_yuvarlama_yarim_yukari():
    assert r1(1989.39999) == 1989.4 and r1(0.05) == 0.1
    assert kurus(0.5) == 1


def test_tc_ve_iban_dogrulama():
    assert uretici.tc_gecerli("28401937510") and not uretici.tc_gecerli("28401937511")
    assert uretici.iban_gecerli("TR15 0001 0000 0000 1234 5678 90")
    assert not uretici.iban_gecerli("TR16 0001 0000 0000 1234 5678 90")


def test_kayit_kurallari_hangi_parcanin_tutmadigini_soyler():
    assert "11 haneli" in uretici.tc_hatasi("1234567890")
    assert "0 ile" in uretici.tc_hatasi("01234567890")
    assert "rakam" in uretici.tc_hatasi("1234567890a")
    assert "TR ile" in uretici.iban_hatasi("DE89370400440532013000")
    assert "26 karakter" in uretici.iban_hatasi("TR12 0001")
    assert "iki kelime" in uretici.ad_hatasi("Mehmet")
    assert "<" in uretici.ad_hatasi("Ali <Veli>")
    assert uretici.ad_hatasi("A" * 40 + " " + "B" * 39) is None          # tam 80 karakter
    assert "en çok" in uretici.ad_hatasi("A" * 40 + " " + "B" * 40)      # 81 karakter
    assert uretici.telefon_hatasi("") is None and uretici.telefon_temizle("") == ""
    assert uretici.telefon_temizle("+905551234567") == "0555 123 45 67"
    with pytest.raises(KuralHatasi):
        uretici.uretici_dogrula("Ali Veli", "1", "TR", "")


def test_uretici_parolasi_kurallari():
    assert kimlik.parola_hatasi("Fistik2026") is None
    assert "8 karakter" in kimlik.parola_hatasi("Fis2026")
    assert "harf ve bir rakam" in kimlik.parola_hatasi("fistikfistik")
    assert "harf ve bir rakam" in kimlik.parola_hatasi("12345678")
    assert "T.C." in kimlik.parola_hatasi("x12345678901", "12345678901")
    assert "64" in kimlik.parola_hatasi("a1" * 33)


def test_net_ve_kantar_siniri():
    assert tartim.net_hesapla(2000, 1000, 20, A) == (1000, 990)
    assert tartim.dolu_dogrula(30000, A) == 30000
    with pytest.raises(KuralHatasi):
        tartim.dolu_dogrula(30000.1, A)
    with pytest.raises(KuralHatasi):
        tartim.net_hesapla(3250, 3250, 0, A)
    with pytest.raises(KuralHatasi):
        tartim.net_hesapla(3250, 1200, 2.5, A)


@pytest.mark.parametrize("nem,dusum", [(7.0, 0), (7.1, 1.0), (9.0, 19.8), (15.0, 79.2)])
def test_nem_fazlasi_kadar_dusulur(nem, dusum):
    assert kalite.nem_dusumu(990, nem, A) == dusum


def test_nem_15_ustu_alinmaz():
    assert kalite.degerlendir(990, 15.0, 88, A)["ret"] is None
    assert kalite.degerlendir(990, 15.1, 88, A)["ret"]


@pytest.mark.parametrize("citlak,sinif", [(100, "A"), (85, "A"), (84.9, "B"), (75, "B"), (74.9, "C"), (0, "C")])
def test_sinif_citlak_oranina_gore(citlak, sinif):
    assert kalite.sinif(citlak, A) == sinif


def test_fiyat_tartim_aninda_kilitlenir():
    sabah = {"id": 1, "an": datetime(2026, 9, 15, 8), "A": 40000}
    ogle = {"id": 2, "an": datetime(2026, 9, 15, 12), "A": 42000}
    t = {"an_dolu": datetime(2026, 9, 15, 10)}
    assert F.gecerli_fiyat([sabah, ogle], F.fiyatlama_ani(t))["A"] == 40000


def test_kesinti_mustahsil_ve_herkes():
    m = kesinti.kesintiler(38808000, A, True)
    assert [k["tutar"] for k in m] == [776160, 388080, 77616]
    assert [k["ad"] for k in kesinti.kesintiler(38808000, A, False)] == ["Ticaret borsası tescil payı"]


def test_ornek_fis_kurusu_kurusuna():
    """Tanıtım sayfasındaki örnek: 1.000 kg brüt, 20 çuval, nem %9, çıtlak %88."""
    _, net = tartim.net_hesapla(2000, 1000, 20, A)
    d = kalite.degerlendir(net, 9.0, 88, A)
    t = {"id": "x", "tutar": F.tutar(d["kg"], 40000), "kurallar": A}
    p = odeme.odeme_hesapla([t], 0, True)
    assert (net, d["kg"], d["sinif"], t["tutar"], p["net"]) == (990, 970.2, "A", 38808000, 37566144)


def test_odeme_mahsup_neti_eksiye_dusurmez():
    p = odeme.odeme_hesapla([{"id": "x", "tutar": 2_000_000, "kurallar": A}], 5_000_000, True)
    assert p["net"] == 0 and p["mahsup"] == 2_000_000 - 64_000


def test_gecis_tablosu():
    assert D.izinli_mi(D.FIYATLANDI, "odeme_hazirla") and not D.izinli_mi(D.FIYATLANDI, "odeme_onay")
    assert D.izinli_mi(D.ODEME_HAZIR, "odeme_onay") and D.izinli_mi(D.ODEME_HAZIR, "odeme_ret")
    assert all(not D.IZIN[s] for s in (D.ODENDI, D.REDDEDILDI, D.IPTAL))


def test_avans_tavani():
    assert hesap.avans_kontrol(5_000_000, 10_000_000, 0, A) == 5_000_000
    with pytest.raises(KuralHatasi):
        hesap.avans_kontrol(5_000_001, 10_000_000, 0, A)


def test_parola_ozeti_ve_kilit():
    tuz, oz = kimlik.yeni_ozet("Gizli-Parola-1", 1000)
    assert oz != "Gizli-Parola-1" and kimlik.parola_dogru_mu("Gizli-Parola-1", tuz, oz, 1000)
    assert not kimlik.parola_dogru_mu("yanlis", tuz, oz, 1000)
    k, simdi = {"hatali": 3}, datetime(2026, 9, 15, 8)
    assert kimlik.hatali_deneme(k, simdi, GUVENLIK) == (4, None)
    hatali, kilit = kimlik.hatali_deneme({"hatali": 4}, simdi, GUVENLIK)
    assert kilit == simdi + timedelta(minutes=5)
    assert kimlik.kilitli_mi({"kilit_bitis": kilit}, simdi + timedelta(minutes=4))
    assert not kimlik.kilitli_mi({"kilit_bitis": kilit}, simdi + timedelta(minutes=5))


def test_yetki_tablosu():
    kantarci = {"rol": "kantarci"}
    kimlik.yetki_kontrol(kantarci, "tartim")
    for islem in ("kalite", "fiyat", "odeme_onay", "odeme_hazirla"):
        with pytest.raises(kimlik.YetkiHatasi):
            kimlik.yetki_kontrol(kantarci, islem)


# --- Kurulum ve eşzamanlılık (bağdaştırıcılarla birlikte) ---------------------------
def _servis(yol=":memory:"):
    from fistik.baglastiricilar.saat_banka import DosyaBankasi, TestSaati
    from fistik.baglastiricilar.sqlite_depo import SqliteDepo
    from fistik.uygulama.servis import AlimServisi
    return AlimServisi(SqliteDepo(yol), TestSaati(), DosyaBankasi(None), dict(GUVENLIK, pbkdf2_tur=1000))


def test_ilk_yonetici_bir_kez_acilir_ve_kurallara_uyar():
    s = _servis()
    with pytest.raises(KuralHatasi):
        s.ilk_yonetici("yonetici", "Elif Doğan", "kisa")
    with pytest.raises(KuralHatasi):
        s.ilk_yonetici("Yönetici!", "Elif Doğan", "Guclu-Parola-1")
    h = s.ilk_yonetici("yonetici", "Elif Doğan", "Guclu-Parola-1")
    assert h["rol"] == "yonetici"
    assert s.giris("yonetici", "Guclu-Parola-1")["rol"] == "yonetici"
    with pytest.raises(KuralHatasi):
        s.ilk_yonetici("ikinci", "Başka Yönetici", "Guclu-Parola-2")


def test_ilk_yonetici_komut_satirindan(capsys):
    from fistik.__main__ import ilk_yonetici_olustur
    s = _servis()
    cevaplar = iter(["yonetici", "Elif Doğan"])
    parolalar = iter(["Guclu-Parola-1", "Guclu-Parola-1"])
    assert ilk_yonetici_olustur(s, lambda _: next(cevaplar), lambda _: next(parolalar)) == 0
    farkli = iter(["Guclu-Parola-1", "Baska-Parola-2"])
    assert ilk_yonetici_olustur(_servis(), lambda _: "yonetici", lambda _: next(farkli)) == 1


def test_eszamanli_isteklerde_okuma_bos_donmez(tmp_path):
    """Paylaşılan bağlantıda sonuç kilit içinde okunmazsa araya giren sorgu imleci
    sıfırlar ve var olan kullanıcı 'yok' görünür (oturum düşerdi)."""
    import threading
    s = _servis(str(tmp_path / "t.db"))
    s.ilk_yonetici("yonetici", "Elif Doğan", "Guclu-Parola-1")
    hatalar = []

    def oku():
        for _ in range(300):
            if not s.depo.kullanici_getir("yonetici"):
                hatalar.append(1)

    def yaz():
        for i in range(300):
            s.depo.denetim_ekle(datetime(2026, 10, 5), f"deneme {i}", None, "Sistem")

    ipler = [threading.Thread(target=f) for f in (oku, oku, oku, yaz, yaz)]
    for t in ipler:
        t.start()
    for t in ipler:
        t.join()
    assert not hatalar
