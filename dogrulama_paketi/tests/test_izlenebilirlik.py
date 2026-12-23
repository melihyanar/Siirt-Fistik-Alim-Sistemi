"""İzlenebilirlik: spesifikasyondaki her kabul kriteri (K1.1 … K8.2) hangi testlerle
doğrulanıyor. Bu test, tablodaki her testin gerçekten var olduğunu ve hiçbir kriterin
boş kalmadığını denetler; bir test silinir ya da adı değişirse burada kırılır."""
import ast
from pathlib import Path

KABUL = "test_kabul_kriterleri.py"
DURUM = "test_durum_gecisleri.py"
YETKI = "test_yetki.py"
ORNEK = "test_spesifikasyon_ornekleri.py"

IZ = {
    "K1.1": [(KABUL, "test_gecerli_uretici_kaydedilir_ve_ilk_parola_verilir")],
    "K1.2": [(KABUL, "test_ayni_tc_ikinci_kez_kaydedilemez"), (ORNEK, "test_k1_2_ayni_tc_mesaji")],
    "K1.3": [(KABUL, "test_gecersiz_tc_reddedilir"), (KABUL, "test_tc_sifirla_baslayamaz")],
    "K1.4": [(KABUL, "test_gecersiz_ad_soyad_reddedilir"), (KABUL, "test_ad_soyad_tam_80_karakter_kabul_edilir"),
             (KABUL, "test_gecersiz_iban_reddedilir"), (KABUL, "test_iban_banka_kodundan_sonraki_hane_sifir_olmali"),
             (KABUL, "test_gecersiz_telefon_reddedilir")],
    "K1.5": [(KABUL, "test_uretici_kendini_kaydeder_ve_sectigi_parolayla_girer"),
             (KABUL, "test_kendi_kaydinda_zayif_parola_reddedilir"), (KABUL, "test_parola_tc_numarasini_iceremez"),
             (KABUL, "test_kendi_kaydi_personele_isaretli_gorunur_kantarcinin_kaydi_gorunmez")],
    "K2.1": [(KABUL, "test_net_cuval_basina_yarim_kilo_daradan_sonra"), (ORNEK, "test_k2_1_ornek_fis_brut_dara_net")],
    "K2.2": [(KABUL, "test_bos_tartim_dolu_tartimdan_buyuk_olamaz"), (ORNEK, "test_k2_2_bos_tartim_mesaji_ve_durum")],
    "K2.3": [(KABUL, "test_kayitsiz_uretici_icin_tartim_yok"), (ORNEK, "test_k2_3_kayitsiz_kisi_mesaji")],
    "K3.1": [(KABUL, "test_nem_fazlasi_kadar_agirlik_dusulur")],
    "K3.2": [(KABUL, "test_nem_esikte_dusum_yok"), (KABUL, "test_nem_tam_yuzde_15_alinir"),
             (KABUL, "test_nem_yuzde_15_ustu_alinmaz_ve_depoya_girmez"), (DURUM, "test_kalitede_nem_15_ustu_reddedildi")],
    "K3.3": [(KABUL, "test_sinif_citlak_sinirlari")],
    "K4.1": [(KABUL, "test_fiyat_tartim_aninda_kilitlenir")],
    "K4.2": [(KABUL, "test_yeni_fiyattan_sonra_tartilan_yeni_fiyati_alir"),
             (KABUL, "test_yeni_fiyat_fiyatlanmis_teslimati_degistirmez")],
    "K4.3": [(DURUM, "test_kalitede_fiyat_yoksa_fiyat_bekliyor"), (DURUM, "test_bekleyen_fiyat_girilince_fiyatlanir")],
    "K5.1": [(ORNEK, "test_k5_1_avanstan_sonra_kalan_odenebilir_tutar")],
    "K5.2": [(KABUL, "test_avans_en_fazla_odenmemis_hakedisin_yarisi"),
             (ORNEK, "test_k5_2_tavan_asiminda_mesaj_ve_bakiye_degismez")],
    "K5.3": [(KABUL, "test_hakedisi_olmayana_avans_yok")],
    "K6.1": [(KABUL, "test_mustahsilden_uc_kesinti"), (KABUL, "test_mustahsil_olmayandan_yalnizca_borsa_payi")],
    "K6.2": [(KABUL, "test_hazirlanan_odeme_onay_bekler"), (KABUL, "test_onaylanan_odeme_teslimati_oder_ve_avansi_duser"),
             (KABUL, "test_reddedilen_odemenin_teslimati_yeniden_odenebilir"),
             (KABUL, "test_ayni_teslimat_ikinci_kez_odenemez"), (YETKI, "test_odemeyi_muhasebe_onaylayamaz")],
    "K6.3": [(KABUL, "test_mahsup_net_odemeyi_eksiye_dusurmez")],
    "K7.1": [(KABUL, "test_kabul_edilen_depoya_girer_cikis_stoktan_fazla_olamaz")],
    "K7.2": [(KABUL, "test_nem_yuzde_15_ustu_alinmaz_ve_depoya_girmez")],
    "K8.1": [(KABUL, "test_gun_sonu_raporu_tartim_gunune_gore")],
    "K8.2": [(KABUL, "test_gece_yarisini_gecen_teslimat_tartildigi_gune_yazilir")],
}

KRITERLER = [f"K{h}.{i}" for h, n in [(1, 5), (2, 3), (3, 3), (4, 3), (5, 3), (6, 3), (7, 2), (8, 2)]
             for i in range(1, n + 1)]


def _testler(dosya):
    agac = ast.parse((Path(__file__).parent / dosya).read_text(encoding="utf-8"))
    return {d.name for d in agac.body if isinstance(d, ast.FunctionDef) and d.name.startswith("test_")}


def test_her_kabul_kriterinin_en_az_bir_testi_var():
    assert sorted(IZ) == sorted(KRITERLER)
    assert all(IZ[k] for k in KRITERLER)


def test_tablodaki_her_test_gercekten_var():
    eksik = [(k, d, t) for k, liste in IZ.items() for d, t in liste if t not in _testler(d)]
    assert not eksik, f"Tabloda olup dosyada bulunmayan testler: {eksik}"
