"""Spesifikasyondaki kabul kriterlerinin örnekleri, belgedeki sayı ve mesajlarla birebir.
Her testin adı hangi kritere ait olduğunu söyler (bkz. test_izlenebilirlik.py)."""
import pytest

from conftest import Hata, fiyat, iban_uret, tc_uret, teslimat, uretici


def test_k1_2_ayni_tc_mesaji(s):
    tc = tc_uret()
    s.uretici("Mehmet Yıldız", tc, iban_uret())
    with pytest.raises(Hata) as e:
        s.uretici("Başka Biri", tc, iban_uret(5))
    assert "Bu kimlik numarası zaten kayıtlı" in e.value.mesaj
    assert len(s.ureticiler()) == 1


def test_k2_1_ornek_fis_brut_dara_net(s):
    tid = s.tartim(uretici(s), 3250)
    t = s.bos(tid, 1200, 40)
    assert (t["dolu"] - t["bos"], t["cuval"] * 0.5, t["net"]) == (2050, 20, 2030)


def test_k2_2_bos_tartim_mesaji_ve_durum(s):
    tid = s.tartim(uretici(s), 2000)
    with pytest.raises(Hata) as e:
        s.bos(tid, 2100, 1)
    assert "Boş tartım dolu tartımdan büyük olamaz" in e.value.mesaj
    assert s.teslimat(tid)["durum"] == "Tartılıyor"


def test_k2_3_kayitsiz_kisi_mesaji(s):
    with pytest.raises(Hata) as e:
        s.tartim("U-999", 2000)
    assert "Önce üretici kaydı yapılmalı" in e.value.mesaj


def test_k5_1_avanstan_sonra_kalan_odenebilir_tutar(s):
    fiyat(s)
    uid, _ = teslimat(s)
    once = s.bakiye(uid)
    s.avans(uid, 3_000_000)
    b = s.bakiye(uid)
    assert b["acikAvans"] == 3_000_000
    assert b["odenmemisHakedis"] - b["acikAvans"] == once["odenmemisHakedis"] - 3_000_000


def test_k5_2_tavan_asiminda_mesaj_ve_bakiye_degismez(s):
    fiyat(s)
    uid, _ = teslimat(s)
    once = s.bakiye(uid)
    with pytest.raises(Hata) as e:
        s.avans(uid, once["avansTavani"] + 1)
    assert "Avans hak edişin %50'sini aşamaz" in e.value.mesaj
    assert s.bakiye(uid) == once
