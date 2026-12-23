"""Değişmezler (D-1 … D-7) ve "dokunulmayanlar".

Rastgele işlem dizilerinden sonra her adımda "her an doğru olması gereken"
kurallar kontrol edilir. Ayrıca bir üretici için yapılan işlemin başka bir
üreticinin kayıtlarını değiştirmediği sınanır (sözleşmenin "Dokunulmayanlar" satırı).
"""
import random

import pytest

from conftest import Hata, fiyat, teslimat, uretici

KABUL = {"Fiyat bekliyor", "Fiyatlandı", "İtirazda", "Ödeme hazırlandı", "Ödendi"}


def goruntu(s, uid):
    """Bir üreticinin dışarıdan görünen tüm durumu."""
    ts = [t for t in s.teslimatlar() if t["ureticiId"] == uid]
    return {"bakiye": s.bakiye(uid), "teslimatlar": {t["id"]: (t["durum"], t["tutar"]) for t in ts},
            "odemeler": [(o["no"], o["durum"], o["net"]) for o in s.odemeler() if o["uid"] == uid]}


# --- Dokunulmayanlar ------------------------------------------------------------------------
@pytest.mark.parametrize("islem", ["avans", "hazirla", "onay", "ret", "itiraz"])
def test_bir_ureticiye_islem_digerine_dokunmaz(s, islem):
    fiyat(s)
    ali, t_ali = teslimat(s)
    ayse, _ = teslimat(s)
    s.avans(ayse, 1_000_000)
    once = goruntu(s, ayse)
    if islem == "avans":
        s.avans(ali, 1_000_000)
    elif islem == "hazirla":
        s.hazirla(ali)
    elif islem == "onay":
        s.ode(ali)
    elif islem == "ret":
        s.ret(s.hazirla(ali)["no"])
    elif islem == "itiraz":
        s.itiraz(t_ali)
    assert goruntu(s, ayse) == once


def test_fiyat_girisi_fiyatlanmis_teslimatlara_dokunmaz(s):
    fiyat(s)
    uid, tid = teslimat(s)
    once = goruntu(s, uid)
    s.saat(13, 0)
    fiyat(s, 500, 450, 400)
    assert goruntu(s, uid) == once


def test_odeme_stoka_dokunmaz(s):
    fiyat(s)
    uid, _ = teslimat(s)
    once = [s.stok(x) for x in "ABC"]
    s.ode(uid)
    assert [s.stok(x) for x in "ABC"] == once


# --- Değişmezler (rastgele işlem dizileri) --------------------------------------------------
def kontrol(s, uidler, odemeler, verilen_avans, ilk_tutar):
    ts = s.teslimatlar()
    aktif = [t for o in s.odemeler() if o["durum"] != "Reddedildi" for t in o["teslimatlar"]]
    assert len(aktif) == len(set(aktif)), "D-2: bir teslimat iki geçerli ödemede"
    for t in ts:
        if t["durum"] in KABUL:
            assert t["net"] > 0 and t["kg"] <= t["net"], f"D-3: {t['id']}"
        if t["durum"] in ("Reddedildi", "İptal edildi"):
            assert not t["tutar"], f"D-5: {t['id']}"
        if t["id"] in ilk_tutar and t["durum"] in ("Fiyatlandı", "Ödeme hazırlandı", "Ödendi"):
            assert t["tutar"] == ilk_tutar[t["id"]], f"D-6: {t['id']} tutarı değişti"
    for x in "ABC":
        assert s.stok(x) >= 0, "D-4"
    onayli = [o for o in s.odemeler() if o["durum"] == "Onaylandı"]
    for uid in uidler:
        b = s.bakiye(uid)
        assert b["acikAvans"] >= 0, "D-7"
        hak = sum(o["brut"] - o["kesinti"] for o in onayli if o["uid"] == uid) + b["odenmemisHakedis"]
        verilen = verilen_avans.get(uid, 0) + sum(o["net"] for o in onayli if o["uid"] == uid)
        assert verilen <= hak, f"D-1: {uid} hakedişinden fazla para aldı"


@pytest.mark.parametrize("tohum", range(20))
def test_rastgele_islemlerden_sonra_degismezler_bozulmaz(s, tohum):
    r = random.Random(tohum)
    uidler = [uretici(s) for _ in range(3)]
    tidler, odemeler, verilen, ilk_tutar, itirazli = [], [], {}, {}, set()
    saat = 8
    for _ in range(45):
        islem = r.choice(["teslimat", "teslimat", "bos", "kalite", "kalite", "fiyat", "avans",
                          "hazirla", "onay", "ret", "itiraz", "sonuc", "iptal", "stok"])
        try:
            if islem == "teslimat":
                tidler.append(s.tartim(r.choice(uidler), r.randint(1500, 4000)))
            elif islem == "fiyat":
                saat = min(saat + 1, 22)
                s.saat(saat, r.randint(0, 59))
                s.fiyat(*[r.randint(28000, 45000) for _ in range(3)])
            elif islem == "avans":
                uid, tutar = r.choice(uidler), r.randint(1, 5_000_000)
                s.avans(uid, tutar)
                verilen[uid] = verilen.get(uid, 0) + tutar
            elif islem == "hazirla":
                s.hazirla(r.choice(uidler))
            elif islem in ("onay", "ret"):
                bekleyen = [o["no"] for o in s.odemeler() if o["durum"] == "Hazırlandı"]
                if bekleyen:
                    (s.onay if islem == "onay" else s.ret)(r.choice(bekleyen))
            elif islem == "stok":
                s.stok_cikis(r.choice("ABC"), r.randint(1, 800))
            elif tidler:
                tid = r.choice(tidler)
                if islem == "bos":
                    s.bos(tid, r.randint(1000, 1400), r.randint(0, 40))
                elif islem == "kalite":
                    s.kalite(tid, round(r.uniform(5, 16), 1), round(r.uniform(60, 95), 1))
                elif islem == "itiraz":
                    s.itiraz(tid)
                    itirazli.add(tid)
                elif islem == "sonuc":
                    s.itiraz_sonuc(tid, round(r.uniform(5, 16), 1), round(r.uniform(60, 95), 1))
                elif islem == "iptal":
                    s.iptal(tid)
        except Hata:
            pass
        for t in s.teslimatlar():
            if t["id"] in itirazli:
                ilk_tutar.pop(t["id"], None)
            elif t["id"] not in ilk_tutar and t["durum"] == "Fiyatlandı":
                ilk_tutar[t["id"]] = t["tutar"]
        kontrol(s, uidler, odemeler, verilen, ilk_tutar)
