"""Kabul kriterlerinden türetilen kara kutu testleri. Her test tek bir olayı sınar
ve yalnızca dışarıdan görünen sonuca bakar. Para: kuruş. Ağırlık: kg."""
from datetime import date

import pytest

from conftest import GUN, Hata, fiyat, iban_uret, tc_uret, teslimat, uretici


# --- Üretici kaydı ----------------------------------------------------------------
def test_gecerli_uretici_kaydedilir_ve_ilk_parola_verilir(s):
    uid = s.uretici("Mehmet Yıldız", tc_uret(), iban_uret())
    assert uid.startswith("U-") and len(s.uretici_parola[uid]) >= 8


def test_ayni_tc_ikinci_kez_kaydedilemez(s):
    tc = tc_uret()
    s.uretici("Mehmet Yıldız", tc, iban_uret())
    with pytest.raises(Hata) as e:
        s.uretici("Başka Biri", tc, iban_uret(5))
    assert e.value.kod == 422 and len(s.ureticiler()) == 1


def test_kayit_formu_kimlik_no_kayitli_mi_sorabilir(s):
    tc = tc_uret()
    assert s.kimlik_kontrol(tc) == {"gecerli": True, "kayitli": None}
    uid = s.uretici("Mehmet Yıldız", tc, iban_uret())
    assert s.kimlik_kontrol(tc)["kayitli"] == {"id": uid, "ad": "Mehmet Yıldız"}
    assert s.kimlik_kontrol(tc[:10] + str((int(tc[10]) + 1) % 10))["gecerli"] is False
    with pytest.raises(Hata) as e:
        s.kimlik_kontrol(tc, rol="muhasebe")
    assert e.value.kod == 403


@pytest.mark.parametrize("bozuk", ["10hane", "12hane", "kontrol"])
def test_gecersiz_tc_reddedilir(s, bozuk):
    tc = tc_uret()
    tc = {"10hane": tc[:10], "12hane": tc + "0", "kontrol": tc[:10] + str((int(tc[10]) + 1) % 10)}[bozuk]
    with pytest.raises(Hata):
        s.uretici("Ayşe Demir", tc, iban_uret())


def test_gecersiz_iban_reddedilir(s):
    with pytest.raises(Hata):
        s.uretici("Ayşe Demir", tc_uret(), "TR000001000000001234567890")


@pytest.mark.parametrize("ad", ["Mehmet", "Mehmet Y", "Ali <b>Veli</b>", "1Ali Veli", "A" * 40 + " " + "B" * 40])
def test_gecersiz_ad_soyad_reddedilir(s, ad):
    with pytest.raises(Hata) as e:
        s.uretici(ad, tc_uret(), iban_uret())
    assert e.value.kod == 422 and s.ureticiler() == []


def test_ad_soyad_tam_80_karakter_kabul_edilir(s):
    assert s.uretici_kaydi(s.uretici("A" * 40 + " " + "B" * 39, tc_uret(), iban_uret()))["ad"] == "A" * 40 + " " + "B" * 39


def test_ad_soyadin_fazla_bosluklari_silinir_tuzel_unvan_kabul_edilir(s):
    assert s.uretici_kaydi(s.uretici("  Ayşe   Demir ", tc_uret(), iban_uret()))["ad"] == "Ayşe Demir"
    assert s.uretici_kaydi(s.uretici("Siirt Tarım Ltd.", tc_uret(), iban_uret(), mustahsil=False))["ad"] == "Siirt Tarım Ltd."


def test_tc_sifirla_baslayamaz(s):
    tc = tc_uret()
    with pytest.raises(Hata):
        s.uretici("Ayşe Demir", "0" + tc[1:], iban_uret())


def test_iban_banka_kodundan_sonraki_hane_sifir_olmali(s):
    """mod-97 tutsa bile 10. karakter 0 değilse geçersizdir."""
    yirmiiki = "0001010000001234567890"
    sayi = "".join(str(ord(c) - 55) if c.isalpha() else c for c in yirmiiki + "TR00")
    iban = f"TR{98 - int(sayi) % 97:02d}{yirmiiki}"
    with pytest.raises(Hata):
        s.uretici("Ayşe Demir", tc_uret(), iban)


def test_iban_bosluklu_ve_kucuk_harfle_girilebilir(s):
    ib = iban_uret()
    yazili = " ".join(ib[i:i + 4] for i in range(0, 26, 4)).lower()
    assert s.uretici_kaydi(s.uretici("Ayşe Demir", tc_uret(), yazili))["iban"] == ib


@pytest.mark.parametrize("yazilan", ["0555 123 45 67", "05551234567", "+90 555 123 45 67", "555 123 45 67", "(0555) 123-45-67"])
def test_telefon_tek_bicimde_saklanir(s, yazilan):
    assert s.uretici_kaydi(s.uretici("Ayşe Demir", tc_uret(), iban_uret(), telefon=yazilan))["telefon"] == "0555 123 45 67"


def test_sabit_hat_kabul_edilir_telefon_bos_birakilabilir(s):
    assert s.uretici_kaydi(s.uretici("Ayşe Demir", tc_uret(), iban_uret(), telefon="0484 223 10 20"))["telefon"] == "0484 223 10 20"
    assert s.uretici_kaydi(s.uretici("Hasan Kaya", tc_uret(), iban_uret(), telefon=""))["telefon"] == ""


@pytest.mark.parametrize("yazilan", ["555 123", "0655 123 45 67", "0555 123 45 678", "+1 555 123 4567", "0555-ABC-4567"])
def test_gecersiz_telefon_reddedilir(s, yazilan):
    with pytest.raises(Hata) as e:
        s.uretici("Ayşe Demir", tc_uret(), iban_uret(), telefon=yazilan)
    assert e.value.kod == 422 and s.ureticiler() == []


# --- Üreticinin kendi kaydı (giriş sayfasındaki "Kayıt ol") -----------------------------
def test_uretici_kendini_kaydeder_ve_sectigi_parolayla_girer(s):
    uid = s.kendi_kaydi("Zeynep Arslan", tc_uret(), iban_uret(), "Fistik2026", telefon="05551234567")
    kod, veri = s.giris(uid, "Fistik2026")
    assert uid.startswith("U-") and kod == 200 and veri["kullanici"]["rol"] == "uretici"
    assert s.uretici_kaydi(uid)["telefon"] == "0555 123 45 67"


def test_kendi_kaydi_personele_isaretli_gorunur_kantarcinin_kaydi_gorunmez(s):
    kendi = s.kendi_kaydi("Zeynep Arslan", tc_uret(), iban_uret(), "Fistik2026")
    kantar = s.uretici("Hasan Kaya", tc_uret(), iban_uret())
    liste = {u["id"]: u for u in s.ureticiler()}
    assert liste[kendi]["kendiKaydi"] is True and liste[kantar]["kendiKaydi"] is False


@pytest.mark.parametrize("parola", ["Fistik1", "fistikfistik", "12345678", ""])
def test_kendi_kaydinda_zayif_parola_reddedilir(s, parola):
    with pytest.raises(Hata) as e:
        s.kendi_kaydi("Zeynep Arslan", tc_uret(), iban_uret(), parola)
    assert e.value.kod == 422 and s.ureticiler() == []


def test_parola_tc_numarasini_iceremez(s):
    tc = tc_uret()
    with pytest.raises(Hata):
        s.kendi_kaydi("Zeynep Arslan", tc, iban_uret(), "a" + tc)


def test_kendi_kaydi_da_ayni_kurallara_uyar_ve_tc_tekrari_reddedilir(s):
    tc = tc_uret()
    with pytest.raises(Hata):
        s.kendi_kaydi("Zeynep", tc, iban_uret(), "Fistik2026")
    s.uretici("Mehmet Yıldız", tc, iban_uret())
    with pytest.raises(Hata) as e:
        s.kendi_kaydi("Mehmet Yıldız", tc, iban_uret(), "Fistik2026")
    assert e.value.kod == 422 and "giriş" in e.value.mesaj and len(s.ureticiler()) == 1


def test_kendi_kaydi_personel_rolu_veremez(s):
    """Kayıt yalnızca üretici hesabı açar; gövdeye rol yazmak işe yaramaz."""
    kod, veri = s.t.istek("POST", "/kayit", {"ad": "Zeynep Arslan", "tc": tc_uret(), "iban": iban_uret(),
                                             "parola": "Fistik2026", "rol": "yonetici"})
    assert kod == 201
    _, g = s.giris(veri["id"], "Fistik2026")
    assert g["kullanici"]["rol"] == "uretici"


def test_kisa_surede_cok_fazla_kendi_kaydi_yavaslatilir(s):
    for _ in range(10):
        s.kendi_kaydi("Zeynep Arslan", tc_uret(), iban_uret(), "Fistik2026")
    with pytest.raises(Hata) as e:
        s.kendi_kaydi("Zeynep Arslan", tc_uret(), iban_uret(), "Fistik2026")
    assert "dakika sonra" in e.value.mesaj
    s.ileri(11)
    s.kendi_kaydi("Zeynep Arslan", tc_uret(), iban_uret(), "Fistik2026")


def test_kantarci_ibanin_tamamini_gormez_muhasebe_gorur(s):
    """B-43: kantarcı ve eksper IBAN'ın yalnızca başını ve sonunu görür."""
    ib = iban_uret()
    uid = s.uretici("Ayşe Demir", tc_uret(), ib)
    assert s.uretici_kaydi(uid, rol="muhasebe")["iban"] == ib
    gorunen = s.uretici_kaydi(uid, rol="kantarci")["iban"]
    assert gorunen.startswith(ib[:4]) and gorunen.endswith(ib[-4:]) and ib[4:22] not in gorunen.replace(" ", "")


def test_cks_numarasi_istege_bagli_saklanir(s):
    """B-24"""
    kod, v = s.t.istek("POST", "/kayit", {"ad": "Zeynep Arslan", "tc": tc_uret(), "iban": iban_uret(),
                                         "parola": "Fistik2026", "cks": "56-123456"})
    assert kod == 201 and v["cks"] == "56-123456"
    kod, _ = s.t.istek("POST", "/kayit", {"ad": "Zeynep Arslan", "tc": tc_uret(), "iban": iban_uret(),
                                         "parola": "Fistik2026", "cks": "<script>"})
    assert kod == 422


# --- Tartım --------------------------------------------------------------------------
def test_net_cuval_basina_yarim_kilo_daradan_sonra(s):
    tid = s.tartim(uretici(s), 2000)
    assert s.bos(tid, 1000, 20)["net"] == 990


def test_bos_tartim_dolu_tartimdan_buyuk_olamaz(s):
    tid = s.tartim(uretici(s), 2000)
    with pytest.raises(Hata):
        s.bos(tid, 2100, 1)
    assert s.teslimat(tid)["durum"] == "Tartılıyor"


def test_kantar_30000_kg_tartar(s):
    assert s.tartim(uretici(s), 30000)


def test_kantar_30000_kg_ustunu_tartmaz(s):
    with pytest.raises(Hata):
        s.tartim(uretici(s), 30000.1)


def test_kayitsiz_uretici_icin_tartim_yok(s):
    with pytest.raises(Hata):
        s.tartim("U-999", 2000)


def test_kantar_siniri_mesaji_yolu_gosterir(s):
    """B-32: sınırı aşan araç geri çevrilmez, yük iki teslimata bölünür."""
    with pytest.raises(Hata) as e:
        s.tartim(uretici(s), 30_001)
    assert "iki ayrı teslimat" in e.value.mesaj


def test_teslim_eden_kisi_fise_yazilir_odeme_ureticiye(s):
    """B-12"""
    fiyat(s)
    uid = uretici(s, "Mehmet Yıldız")
    tid = s.tartim(uid, 2000, teslim_eden="Ali Yıldız")
    s.bos(tid, 1000, 20)
    s.kalite(tid, 9.0, 88)
    assert s.teslimat(tid)["teslimEden"] == "Ali Yıldız" and s.ode(uid)["uid"] == uid
    with pytest.raises(Hata):
        s.tartim(uid, 2000, teslim_eden="Ali")


def test_elle_girilen_agirlik_gerekceyle_isaretlenir(s):
    """B-27"""
    uid = uretici(s)
    with pytest.raises(Hata):
        s.tartim(uid, 2000, elle="arz")
    tid = s.tartim(uid, 2000, elle="Kantar göstergesi arızalı")
    t = s.bos(tid, 1000, 20, elle="Gösterge hâlâ arızalı")
    assert t["elleGerekce"] == "Dolu tartım: Kantar göstergesi arızalı · Boş tartım: Gösterge hâlâ arızalı"
    assert s.teslimat(s.tartim(uid, 2000))["elleGerekce"] is None


# --- Kalite ---------------------------------------------------------------------------
def test_yabanci_madde_orani_kadar_dusulur(s):
    """B-34: 990 kg net, nem %9 → 19,8 kg; yabancı madde %2 → 19,8 kg; kalan 950,4 kg."""
    fiyat(s)
    uid = uretici(s)
    tid = s.tartim(uid, 2000)
    s.bos(tid, 1000, 20)
    t = s.kalite(tid, 9.0, 88, yabanci=2.0)
    assert (t["nemDusum"], t["yabanciDusum"], t["kg"], t["tutar"]) == (19.8, 19.8, 950.4, 38_016_000)


@pytest.mark.parametrize("oran", [-1, 100, "2"])
def test_gecersiz_yabanci_madde_orani_reddedilir(s, oran):
    uid = uretici(s)
    tid = s.tartim(uid, 2000)
    s.bos(tid, 1000, 20)
    with pytest.raises(Hata):
        s.kalite(tid, 9.0, 88, yabanci=oran)
    assert s.teslimat(tid)["durum"] == "Tartıldı"

def test_nem_fazlasi_kadar_agirlik_dusulur(s):
    fiyat(s)
    _, tid = teslimat(s, nem=9.0)
    t = s.teslimat(tid)
    assert (t["nemDusum"], t["kg"]) == (19.8, 970.2)


def test_nem_esikte_dusum_yok(s):
    fiyat(s)
    _, tid = teslimat(s, nem=7.0)
    assert s.teslimat(tid)["nemDusum"] == 0


def test_nem_tam_yuzde_15_alinir(s):
    fiyat(s)
    _, tid = teslimat(s, nem=15.0)
    assert s.teslimat(tid)["durum"] == "Fiyatlandı"


def test_nem_yuzde_15_ustu_alinmaz_ve_depoya_girmez(s):
    fiyat(s)
    _, tid = teslimat(s, nem=15.1)
    assert s.teslimat(tid)["durum"] == "Reddedildi"
    assert [s.stok(x) for x in "ABC"] == [0, 0, 0]


@pytest.mark.parametrize("citlak,sinif", [(85, "A"), (84.9, "B"), (75, "B"), (74.9, "C")])
def test_sinif_citlak_sinirlari(s, citlak, sinif):
    fiyat(s)
    _, tid = teslimat(s, citlak=citlak)
    assert s.teslimat(tid)["sinif"] == sinif


# --- Fiyat: tartım anında kilitlenir ----------------------------------------------------
def test_ornek_fis_kurusu_kurusuna(s):
    fiyat(s)
    uid, tid = teslimat(s)
    assert s.teslimat(tid)["tutar"] == 38_808_000
    p = s.onizle(uid)
    assert (p["kesinti"], p["net"]) == (1_241_856, 37_566_144)  # 375.661,44 TL


def test_fiyat_tartim_aninda_kilitlenir(s):
    fiyat(s, 400)
    s.saat(10, 0)
    uid = uretici(s)
    tid = s.tartim(uid, 2000)
    s.saat(11, 0)
    fiyat(s, 420)
    s.saat(11, 30)
    s.bos(tid, 1000, 20)
    s.kalite(tid, 9.0, 88)
    assert s.teslimat(tid)["fiyat"] == 40000


def test_yeni_fiyattan_sonra_tartilan_yeni_fiyati_alir(s):
    fiyat(s, 400)
    s.saat(11, 0)
    fiyat(s, 420)
    s.saat(11, 10)
    _, tid = teslimat(s)
    assert s.teslimat(tid)["fiyat"] == 42000


def test_yeni_fiyat_fiyatlanmis_teslimati_degistirmez(s):
    fiyat(s, 400)
    _, tid = teslimat(s)
    s.saat(12, 0)
    fiyat(s, 450)
    assert s.teslimat(tid)["tutar"] == 38_808_000


def test_ertesi_gunun_fiyati_dunku_teslimata_uygulanmaz(s):
    """B-35: teslimat yalnızca tartıldığı günün fiyatını alır."""
    _, tid = teslimat(s)
    assert s.teslimat(tid)["durum"] == "Fiyat bekliyor"
    s.saat(8, 0, gun=6)
    fiyat(s, 400)
    assert s.teslimat(tid)["durum"] == "Fiyat bekliyor"
    assert s.fiyat_durumu()["bekleyenGunler"] == [{"gun": "2026-10-05", "teslimatlar": [tid]}]
    s.fiyat(38000, 33000, 26000, gun="2026-10-05")       # yönetici o gün için fiyat girer
    t = s.teslimat(tid)
    assert (t["durum"], t["fiyat"]) == ("Fiyatlandı", 38000)
    assert s.fiyat_durumu()["bekleyenGunler"] == []


def test_tartimdan_sonra_ayni_gun_girilen_fiyat_kaliteden_once_de_uygulanir(s):
    uid = uretici(s)
    tid = s.tartim(uid, 2000)                            # 08:00, fiyat yok
    s.bos(tid, 1000, 20)
    s.saat(9, 0)
    fiyat(s, 400)
    s.saat(10, 0)
    t = s.kalite(tid, 9.0, 88)
    assert (t["durum"], t["fiyat"]) == ("Fiyatlandı", 40000)


def test_gecmis_gune_fiyat_yalnizca_o_gun_fiyat_yoksa_girilir(s):
    fiyat(s, 400)
    s.saat(8, 0, gun=6)
    with pytest.raises(Hata) as e:
        s.fiyat(38000, 33000, 26000, gun="2026-10-05")
    assert e.value.kod == 422 and "zaten" in e.value.mesaj
    with pytest.raises(Hata):
        s.fiyat(38000, 33000, 26000, gun="2026-10-07")  # gelecek gün


# --- Fiyat düzeltme (B-36) ------------------------------------------------------------------
def test_fiyat_duzeltmesi_odenmemisi_yeniden_hesaplar_odenmisi_degistirmez(s):
    fid = s.fiyat(40000, 35000, 28000)["id"]
    odenen_u, odenen = teslimat(s)
    s.ode(odenen_u)
    _, acik = teslimat(s)
    r = s.fiyat_duzelt(fid, 41000, 35000, 28000)
    assert r["yenidenHesaplanan"] == [acik]
    assert (s.teslimat(acik)["fiyat"], s.teslimat(acik)["tutar"]) == (41000, 39_778_200)   # 970,2 kg × 410 TL = 397.782 TL
    assert s.teslimat(odenen)["fiyat"] == 40000


def test_fiyat_duzeltmesi_gerekce_ister_ve_yalnizca_yonetici_yapar(s):
    fid = s.fiyat(40000, 35000, 28000)["id"]
    with pytest.raises(Hata) as e:
        s.fiyat_duzelt(fid, 41000, 35000, 28000, gerekce="")
    assert e.value.kod == 422
    with pytest.raises(Hata) as e:
        s.fiyat_duzelt(fid, 41000, 35000, 28000, rol="muhasebe")
    assert e.value.kod == 403


def test_tutar_kurusa_yuvarlanir_asagi_kesilmez(s):
    # 970,2 kg × 400,03 TL = 388.109,106 TL → 388.109,11 TL (yarım yukarı)
    s.fiyat(40003, 35000, 28000)
    _, tid = teslimat(s)
    assert s.teslimat(tid)["tutar"] == 38_810_911


# --- Kesintiler ---------------------------------------------------------------------------
def test_mustahsilden_uc_kesinti(s):
    fiyat(s)
    uid, _ = teslimat(s)
    assert [k["tutar"] for k in s.onizle(uid)["kesintiler"]] == [776_160, 388_080, 77_616]


def test_kesinti_kurusa_yuvarlanir_asagi_kesilmez(s):
    # Borsa payı: 388.109,11 TL × %0,2 = 776,21822 TL → 776,22 TL
    s.fiyat(40003, 35000, 28000)
    uid, _ = teslimat(s)
    kes = {k["ad"]: k["tutar"] for k in s.onizle(uid)["kesintiler"]}
    assert kes == {"Gelir vergisi stopajı": 776_218, "Bağ-Kur primi": 388_109, "Ticaret borsası tescil payı": 77_622}


def test_mustahsil_olmayandan_yalnizca_borsa_payi(s):
    fiyat(s)
    uid, _ = teslimat(s, uid=uretici(s, "Siirt Tarım Ltd.", mustahsil=False))
    p = s.onizle(uid)
    assert [k["ad"] for k in p["kesintiler"]] == ["Ticaret borsası tescil payı"] and p["kesinti"] == 77_616


def test_yasal_oran_degisikligi_odenmemis_teslimatlara_da_uygulanir(s):
    """B-37: stopaj, ödeme günündeki oranla kesilir."""
    fiyat(s)
    uid, _ = teslimat(s)
    s.ayar_degistir(kesintiler=[{"ad": "Gelir vergisi stopajı", "oran": 4.0}])
    _, t2 = teslimat(s, uid=uid)
    kes = {k["ad"]: k["tutar"] for k in s.onizle(uid)["kesintiler"]}
    assert kes["Gelir vergisi stopajı"] == 1_552_320 + 1_552_320


def test_onaylanmis_odemenin_kesintisi_oran_degisince_degismez(s):
    fiyat(s)
    uid, _ = teslimat(s)
    no = s.ode(uid)["no"]
    s.ayar_degistir(kesintiler=[{"ad": "Gelir vergisi stopajı", "oran": 4.0}])
    assert s.odeme(no)["kesinti"] == 776_160 + 388_080 + 77_616          # %2 + %1 + %0,2 (eski oranlar)


def test_nem_esigi_degisikligi_onceden_tartilmis_teslimata_uygulanmaz(s):
    """ADR-006: dara, nem ve sınıf kuralları teslimatın tartıldığı andaki kopyadan okunur."""
    fiyat(s)
    uid = uretici(s)
    tid = s.tartim(uid, 2000)
    s.bos(tid, 1000, 20)
    s.ayar_degistir(nem_esik=6.0)
    assert s.kalite(tid, 9.0, 88)["nemDusum"] == 19.8      # eski eşik %7: 990 × %2


# --- Avans -----------------------------------------------------------------------------------
def test_avans_en_fazla_odenmemis_hakedisin_yarisi(s):
    fiyat(s)
    uid, _ = teslimat(s)
    tavan = 37_566_144 // 2
    assert s.bakiye(uid)["avansTavani"] == tavan
    with pytest.raises(Hata):
        s.avans(uid, tavan + 1)
    s.avans(uid, tavan)
    assert s.bakiye(uid)["acikAvans"] == tavan


def test_avans_talebi_onaylanana_kadar_verilmis_sayilmaz_ama_tavandan_duser(s):
    """B-41: avans da iki kişiden geçer."""
    fiyat(s)
    uid, _ = teslimat(s)
    talep = s.avans_talep(uid, 5_000_000)
    b = s.bakiye(uid)
    assert (talep["durum"], b["acikAvans"], b["bekleyenAvans"]) == ("Bekliyor", 0, 5_000_000)
    assert b["avansTavani"] == 37_566_144 // 2 - 5_000_000
    assert s.avans_onay(talep["id"])["durum"] == "Onaylandı"
    assert (s.bakiye(uid)["acikAvans"], s.bakiye(uid)["bekleyenAvans"]) == (5_000_000, 0)


def test_avansi_talep_eden_onaylayamaz_muhasebe_onaylayamaz(s):
    fiyat(s)
    uid, _ = teslimat(s)
    kendi = s.avans_talep(uid, 1_000_000, rol="yonetici")
    with pytest.raises(Hata) as e:
        s.avans_onay(kendi["id"])
    assert e.value.kod == 422 and "dört göz" in e.value.mesaj
    talep = s.avans_talep(uid, 1_000_000)
    with pytest.raises(Hata) as e:
        s.avans_onay(talep["id"], rol="muhasebe")
    assert e.value.kod == 403


def test_reddedilen_avans_talebi_gerekce_ister_ve_tavani_geri_acar(s):
    fiyat(s)
    uid, _ = teslimat(s)
    talep = s.avans_talep(uid, 18_000_000)
    with pytest.raises(Hata):
        s.avans_ret(talep["id"], neden="")
    assert s.avans_ret(talep["id"])["durum"] == "Reddedildi"
    assert s.bakiye(uid)["avansTavani"] == 37_566_144 // 2
    with pytest.raises(Hata):
        s.avans_onay(talep["id"])                       # reddedilen talep onaylanamaz


def test_bekleyen_talepler_toplami_tavani_asamaz(s):
    fiyat(s)
    uid, _ = teslimat(s)
    s.avans_talep(uid, 10_000_000)
    with pytest.raises(Hata):
        s.avans_talep(uid, 37_566_144 // 2 - 10_000_000 + 1)


def test_hakedisi_olmayana_avans_yok(s):
    with pytest.raises(Hata):
        s.avans(uretici(s), 100_000)


# --- Ödeme: muhasebe hazırlar, yönetici onaylar ------------------------------------------------
def test_hazirlanan_odeme_onay_bekler(s):
    fiyat(s)
    uid, tid = teslimat(s)
    o = s.hazirla(uid)
    assert o["durum"] == "Hazırlandı" and s.teslimat(tid)["durum"] == "Ödeme hazırlandı"


def test_onaylanan_odeme_teslimati_oder_ve_avansi_duser(s):
    fiyat(s)
    uid, tid = teslimat(s)
    s.avans(uid, 10_000_000)
    o = s.ode(uid)
    assert (o["durum"], o["mahsup"], o["net"]) == ("Onaylandı", 10_000_000, 27_566_144)
    assert s.teslimat(tid)["durum"] == "Ödendi" and s.bakiye(uid)["acikAvans"] == 0


def test_onay_hazirlayani_ve_onaylayani_kaydeder(s):
    fiyat(s)
    uid, _ = teslimat(s)
    o = s.ode(uid)
    assert o["hazirlayan"] == "Burak Koç" and o["onaylayan"] == "Elif Doğan"


def test_odeme_reddi_gerekce_ister(s):
    """B-40"""
    fiyat(s)
    uid, _ = teslimat(s)
    no = s.hazirla(uid)["no"]
    with pytest.raises(Hata) as e:
        s.ret(no, "")
    assert e.value.kod == 422 and s.odeme(no)["durum"] == "Hazırlandı"


def test_reddedilen_odemenin_teslimati_yeniden_odenebilir(s):
    fiyat(s)
    uid, tid = teslimat(s)
    s.ret(s.hazirla(uid)["no"], "IBAN teyit edilecek")
    assert s.teslimat(tid)["durum"] == "Fiyatlandı"
    assert s.ode(uid)["durum"] == "Onaylandı"


def test_ayni_teslimat_ikinci_kez_odenemez(s):
    fiyat(s)
    uid, _ = teslimat(s)
    s.ode(uid)
    with pytest.raises(Hata):
        s.hazirla(uid)


def test_onaylanmis_odeme_yeniden_onaylanamaz(s):
    fiyat(s)
    uid, _ = teslimat(s)
    no = s.ode(uid)["no"]
    with pytest.raises(Hata):
        s.onay(no)


def test_mahsup_net_odemeyi_eksiye_dusurmez(s):
    fiyat(s)
    uid, buyuk = teslimat(s)                                   # 375.661,44 TL hakediş
    s.avans(uid, 18_000_000)
    s.itiraz(buyuk)
    _, kucuk = teslimat(s, uid=uid, dolu=1050, bos=1000, cuval=0, nem=7.0)   # 50 kg = 20.000 TL
    o = s.ode(uid)
    assert o["net"] == 0 and o["mahsup"] == 2_000_000 - 64_000


# --- İptal ve itiraz ---------------------------------------------------------------------------
def test_tartim_surerken_kantarci_iptal_eder(s):
    tid = s.tartim(uretici(s), 2000)
    assert s.iptal(tid)["durum"] == "İptal edildi"


def test_tartimdan_sonra_yalnizca_yonetici_gerekceyle_iptal_eder(s):
    """B-39"""
    fiyat(s)
    uid, tid = teslimat(s)
    with pytest.raises(Hata) as e:
        s.iptal(tid, rol="kantarci")
    assert e.value.kod == 403
    with pytest.raises(Hata) as e:
        s.iptal(tid, neden="", rol="yonetici")
    assert e.value.kod == 422
    t = s.iptal(tid, neden="Yanlış üreticiye açılmış")
    assert (t["durum"], t["iptalNedeni"]) == ("İptal edildi", "Yanlış üreticiye açılmış")
    assert s.stok("A") == 0 and s.bakiye(uid)["odenmemisHakedis"] == 0


def test_odemesi_hazirlanmis_teslimat_iptal_edilemez(s):
    fiyat(s)
    uid, tid = teslimat(s)
    s.hazirla(uid)
    with pytest.raises(Hata) as e:
        s.iptal(tid, neden="Yanlış üreticiye açılmış")
    assert e.value.kod == 422 and s.teslimat(tid)["durum"] == "Ödeme hazırlandı"


def test_fiyat_bekleyen_teslimata_itiraz_edilir_sonuc_fiyat_bekler(s):
    """B-14: itiraz ödeme hazırlanana kadar açılabilir."""
    _, tid = teslimat(s)
    s.itiraz(tid, "Yeni numune istendi")
    t = s.itiraz_sonuc(tid, 8.0, 80)
    assert (t["durum"], t["sinif"]) == ("Fiyat bekliyor", "B")


# --- Ödeme öncesi düzeltme (B-16) -----------------------------------------------------------------
def test_yonetici_odeme_oncesi_tartimi_duzeltir_tutar_yeniden_hesaplanir(s):
    fiyat(s)
    _, tid = teslimat(s)
    t = s.duzelt(tid, bos=1010)                         # net 980, nem düşümü 19,6 → 960,4 kg
    assert (t["net"], t["kg"], t["tutar"], t["durum"]) == (980.0, 960.4, 38_416_000, "Fiyatlandı")


def test_duzeltme_sinifi_degistirirse_ayni_fiyat_kaydindan_fiyatlanir(s):
    fiyat(s, 400, 350, 280)
    _, tid = teslimat(s)
    s.saat(10, 0)
    fiyat(s, 500, 450, 380)
    t = s.duzelt(tid, citlak=80)
    assert (t["sinif"], t["fiyat"]) == ("B", 35000)


def test_duzeltme_gerekce_ister_yalnizca_yonetici_ve_odeme_oncesi(s):
    fiyat(s)
    uid, tid = teslimat(s)
    with pytest.raises(Hata) as e:
        s.duzelt(tid, gerekce="", bos=1010)
    assert e.value.kod == 422
    with pytest.raises(Hata) as e:
        s.duzelt(tid, rol="kantarci", bos=1010)
    assert e.value.kod == 403
    s.hazirla(uid)
    with pytest.raises(Hata) as e:
        s.duzelt(tid, bos=1010)
    assert e.value.kod == 422 and s.teslimat(tid)["bos"] == 1000


def test_duzeltilen_nem_ret_sinirini_asarsa_teslimat_reddedilir(s):
    fiyat(s)
    _, tid = teslimat(s)
    assert s.duzelt(tid, nem=16.0)["durum"] == "Reddedildi"


def test_itiraz_sonucu_tartim_anindaki_fiyatla(s):
    fiyat(s, 400, 350, 280)
    s.saat(9, 0)
    _, tid = teslimat(s, citlak=88)
    s.saat(10, 0)
    fiyat(s, 500, 450, 380)
    s.itiraz(tid, "Üretici çıtlak sayımına itiraz etti")
    t = s.itiraz_sonuc(tid, 9.0, 80)
    assert (t["durum"], t["sinif"], t["fiyat"]) == ("Fiyatlandı", "B", 35000)


def test_itirazdaki_teslimat_odenmez(s):
    fiyat(s)
    uid, tid = teslimat(s)
    s.itiraz(tid)
    with pytest.raises(Hata):
        s.hazirla(uid)


# --- Stok, rapor, denetim -------------------------------------------------------------------------
def test_kabul_edilen_depoya_girer_cikis_stoktan_fazla_olamaz(s):
    fiyat(s)
    teslimat(s)
    assert s.stok("A") == 970.2
    with pytest.raises(Hata):
        s.stok_cikis("A", 970.3)
    s.stok_cikis("A", 970.2)
    assert s.stok("A") == 0


def test_gun_sonu_raporu_tartim_gunune_gore(s):
    fiyat(s)
    uid = uretici(s)
    for _ in range(3):
        teslimat(s, uid=uid)
    teslimat(s, uid=uid, nem=16)
    r = s.rapor(GUN)
    assert (r["kabul"], r["ret"], r["kg"]["A"], r["tutar"]) == (3, 1, 2910.6, 3 * 38_808_000)
    assert s.rapor(date(2026, 10, 6))["kabul"] == 0


def test_gece_yarisini_gecen_teslimat_tartildigi_gune_yazilir(s):
    fiyat(s)
    uid = uretici(s)
    s.saat(23, 50)
    tid = s.tartim(uid, 2000)
    s.bos(tid, 1000, 20)
    s.saat(0, 10, gun=6)
    s.kalite(tid, 9.0, 88)
    assert (s.rapor(GUN)["kabul"], s.rapor(date(2026, 10, 6))["kabul"]) == (1, 0)


def test_denetim_kaydi_yapan_kisinin_adiyla(s):
    fiyat(s)
    _, tid = teslimat(s)
    kayit = s.denetim(tid)
    assert [k["kullanici"] for k in kayit][:3] == ["Emre Yılmaz", "Emre Yılmaz", "Selin Aydın"]


def test_avans_onayinda_tavan_yeniden_denetlenir(s):
    """B-41: talep ile onay arasında tavan düşerse (ör. oran indirildi) onay reddedilir."""
    fiyat(s)
    uid, _ = teslimat(s)
    tavan = s.bakiye(uid)["avansTavani"]
    talep = s.avans_talep(uid, tavan)
    s.ayar_degistir(avans_oran=10)
    with pytest.raises(Hata) as e:
        s.avans_onay(talep["id"])
    assert e.value.kod == 422
    assert s.bakiye(uid)["acikAvans"] == 0


# --- B-14: üretici kendi teslimatına itiraz eder ---------------------------------
def _uretici_itiraz(s, uid, tid, not_="Çıtlak oranı düşük ölçüldü, yeni numune istiyorum"):
    return s.ham(uid, "POST", f"/teslimatlar/{tid}/itiraz", {"not": not_})


def test_uretici_kendi_teslimatina_itiraz_eder_eksper_sonuclandirir(s):
    fiyat(s)
    uid, tid = teslimat(s)
    s.uretici_girisi(uid)
    kod, v = _uretici_itiraz(s, uid, tid)
    assert kod == 200 and v["durum"] == "İtirazda" and v["itirazNotu"].startswith("Üretici:")
    with pytest.raises(Hata):
        s.hazirla(uid)  # itiraz sürerken ödeme hazırlanamaz
    s.itiraz_sonuc(tid, 7.0, 90)
    assert s.teslimat(tid)["durum"] == "Fiyatlandı"


def test_uretici_baskasinin_teslimatina_itiraz_edemez(s):
    fiyat(s)
    uid, _ = teslimat(s)
    _, tid2 = teslimat(s)
    s.uretici_girisi(uid)
    assert _uretici_itiraz(s, uid, tid2)[0] == 403
    assert s.teslimat(tid2)["durum"] == "Fiyatlandı"


def test_uretici_itirazi_gerekce_ister_ve_bir_kez_acilir(s):
    fiyat(s)
    uid, tid = teslimat(s)
    s.uretici_girisi(uid)
    assert _uretici_itiraz(s, uid, tid, "")[0] == 422
    assert _uretici_itiraz(s, uid, tid)[0] == 200
    s.itiraz_sonuc(tid, 9.0, 88)
    kod, v = _uretici_itiraz(s, uid, tid)
    assert kod == 422 and "daha önce" in v["hata"]


def test_odemesi_hazirlanmis_teslimata_uretici_itiraz_edemez(s):
    fiyat(s)
    uid, tid = teslimat(s)
    s.hazirla(uid)
    s.uretici_girisi(uid)
    assert _uretici_itiraz(s, uid, tid)[0] == 422


# --- Üretici satışı ve ödemeyi reddeder -----------------------------------------
def _satis_ret(s, rol, tid, neden="Fiyat beklediğimden düşük, malımı geri alıyorum"):
    return s.ham(rol, "POST", f"/teslimatlar/{tid}/satis-ret", {"neden": neden})


def test_uretici_satisi_reddeder_mal_stoktan_ve_hakedisten_duser(s):
    fiyat(s)
    uid, tid = teslimat(s)
    stok_once = s.stok("A")
    s.uretici_girisi(uid)
    kod, v = _satis_ret(s, uid, tid)
    assert kod == 200 and v["durum"] == "İptal edildi" and v["iptalNedeni"].startswith("Üretici satışı reddetti")
    assert s.stok("A") == round(stok_once - v["kg"], 1)
    assert s.bakiye(uid)["odenmemisHakedis"] == 0


def test_satis_reddi_gerekce_ister_yalnizca_sahibi_ve_odeme_oncesi(s):
    fiyat(s)
    uid, tid = teslimat(s)
    uid2, tid2 = teslimat(s)
    s.uretici_girisi(uid)
    assert _satis_ret(s, uid, tid, "")[0] == 422
    assert _satis_ret(s, uid, tid2)[0] == 403          # başkasının malı
    assert _satis_ret(s, "kantarci", tid)[0] == 403     # personel üretici adına reddedemez
    s.hazirla(uid)
    assert _satis_ret(s, uid, tid)[0] == 422            # ödeme hazırlandı


def test_tartilan_ama_kalitesi_girilmemis_teslimatin_satisi_reddedilemez(s):
    uid = uretici(s)
    tid = s.tartim(uid, 1500)
    s.bos(tid, 1000, 10)
    s.uretici_girisi(uid)
    assert _satis_ret(s, uid, tid)[0] == 422


def test_uretici_hazirlanan_odemeyi_reddeder_teslimatlar_geri_doner(s):
    fiyat(s)
    uid, tid = teslimat(s)
    no = s.hazirla(uid)["no"]
    s.uretici_girisi(uid)
    assert s.ham(uid, "POST", f"/odemeler/{no}/ret", {"neden": ""})[0] == 422
    kod, v = s.ham(uid, "POST", f"/odemeler/{no}/ret", {"neden": "Tutar hesabıma uymuyor"})
    assert kod == 200 and v["durum"] == "Reddedildi" and v["retNedeni"].startswith("Üretici reddetti")
    assert s.teslimat(tid)["durum"] == "Fiyatlandı"
    s.hazirla(uid)  # muhasebe yeniden hazırlayabilir


def test_uretici_baskasinin_ya_da_onaylanmis_odemeyi_reddedemez(s):
    fiyat(s)
    uid, _ = teslimat(s)
    uid2, _ = teslimat(s)
    no2 = s.hazirla(uid2)["no"]
    s.uretici_girisi(uid)
    assert s.ham(uid, "POST", f"/odemeler/{no2}/ret", {"neden": "Benim değil ama"})[0] == 403
    no = s.ode(uid)["no"]
    assert s.ham(uid, "POST", f"/odemeler/{no}/ret", {"neden": "Sonradan vazgeçtim"})[0] == 422
