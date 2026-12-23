import os
import sys
from datetime import date
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
sys.path.insert(0, str(KOK.parent / "fistik_sunucu"))  # gerçek ürün kodu (iç taşıma için)

from sistem.baglanti import Baglanti, Hata, HttpTasima, IcTasima  # noqa: E402
from sistem import mutantlar  # noqa: E402

HEDEF = os.environ.get("HEDEF")  # boş: ürün kodu bellekte · http://...: çalışan sunucu
if not HEDEF:
    mutantlar.uygula(os.environ.get("BOZUK"))

GUN = date(2026, 10, 5)
_sayac = [100000000]


def tc_uret():
    _sayac[0] += 7919
    d = [int(c) for c in str(_sayac[0])[:9]]
    d10 = ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10
    return "".join(map(str, d)) + str(d10) + str((sum(d) + d10) % 10)


def iban_uret(n=None):
    n = n if n is not None else _sayac[0]
    yirmiiki = f"000100{n % 10**16:016d}"
    sayi = "".join(str(ord(c) - 55) if c.isalpha() else c for c in yirmiiki + "TR00")
    return f"TR{98 - int(sayi) % 97:02d}{yirmiiki}"


@pytest.fixture
def s():
    b = Baglanti(HttpTasima(HEDEF) if HEDEF else IcTasima())
    b.sifirla()
    b.saat(8, 0)
    return b


def uretici(s, ad="Örnek Üretici", mustahsil=True):
    tc = tc_uret()
    return s.uretici(ad, tc, iban_uret(), mustahsil)


def fiyat(s, a=400, b=350, c=280):
    """TL/kg alır."""
    s.fiyat(a * 100, b * 100, c * 100)


def teslimat(s, uid=None, dolu=2000, bos=1000, cuval=20, nem=9.0, citlak=88):
    """Kalitesi girilmiş bir teslimat (varsayılan: tanıtım sayfasındaki örnek fiş)."""
    uid = uid or uretici(s)
    tid = s.tartim(uid, dolu)
    s.bos(tid, bos, cuval)
    s.kalite(tid, nem, citlak)
    return uid, tid
