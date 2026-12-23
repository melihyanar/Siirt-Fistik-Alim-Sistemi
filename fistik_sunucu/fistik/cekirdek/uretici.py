"""M1 Üretici · Gizlediği karar: kayıt için hangi bilgilerin zorunlu olduğu
ve kimliğin nasıl doğrulandığı.

Kayıt kuralları (K1.1–K1.4):
- Ad soyad ya da unvan: en az iki kelime (her birinde en az iki harf), en çok 80
  karakter; yalnızca harf, rakam, boşluk ve . ' - & karakterleri. Fazla boşluklar silinir.
- T.C. kimlik no: 11 rakam, 0 ile başlamaz, 10. ve 11. haneler kontrol hanesidir.
- IBAN: TR + 24 rakam (26 karakter); banka kodundan sonraki hane 0'dır; mod-97 tutar.
  Boşluklar silinir, harfler büyütülür.
- Telefon: isteğe bağlı. Doluysa 0 ya da +90 ile ya da başsız yazılmış 10 haneli
  Türkiye numarasıdır (ilk hane 2, 3, 4 ya da 5). "0555 123 45 67" biçiminde saklanır."""
import re

from .temel import KuralHatasi

AD_EN_COK = 80
_AD_ISARET = " .'-&"


def tc_gecerli(tc):
    if not (isinstance(tc, str) and len(tc) == 11 and tc.isdigit() and tc[0] != "0"):
        return False
    d = [int(c) for c in tc]
    tek = d[0] + d[2] + d[4] + d[6] + d[8]
    cift = d[1] + d[3] + d[5] + d[7]
    d10 = (tek * 7 - cift) % 10
    d11 = (sum(d[:9]) + d10) % 10
    return d[9] == d10 and d[10] == d11


def tc_hatasi(tc):
    """Kuralın hangi parçasının tutmadığını söyler; geçerliyse None."""
    if not isinstance(tc, str) or not tc:
        return "T.C. kimlik numarasını girin."
    if not tc.isdigit():
        return "T.C. kimlik numarası yalnızca rakamdan oluşur."
    if len(tc) != 11:
        return f"T.C. kimlik numarası 11 haneli olmalı ({len(tc)} hane girildi)."
    if tc[0] == "0":
        return "T.C. kimlik numarası 0 ile başlayamaz."
    if not tc_gecerli(tc):
        return "T.C. kimlik numarası geçersiz: kontrol haneleri tutmuyor."
    return None


def _iban_sayi(s):
    return "".join(str(ord(c) - 55) if c.isalpha() else c for c in s)


def iban_temizle(iban):
    return str(iban or "").replace(" ", "").upper()


def iban_gecerli(iban):
    s = iban_temizle(iban)
    if len(s) != 26 or not s.startswith("TR") or not s[2:].isdigit() or s[9] != "0":
        return False
    return int(_iban_sayi(s[4:] + s[:4])) % 97 == 1


def iban_hatasi(iban):
    s = iban_temizle(iban)
    if not s:
        return "IBAN'ı girin."
    if not s.startswith("TR"):
        return "IBAN TR ile başlamalı."
    if not s[2:].isdigit():
        return "IBAN'da TR'den sonra yalnızca rakam olur."
    if len(s) != 26:
        return f"TR IBAN 26 karakter olmalı ({len(s)} karakter girildi)."
    if s[9] != "0":
        return "IBAN geçersiz: banka kodundan sonraki hane 0 olmalı."
    if not iban_gecerli(s):
        return "IBAN geçersiz: kontrol haneleri tutmuyor. Rakamları yeniden kontrol edin."
    return None


def ad_temizle(ad):
    return re.sub(r"\s+", " ", str(ad or "")).strip()


def ad_hatasi(ad):
    ad = ad_temizle(ad)
    if not ad:
        return "Ad soyadı ya da unvanı girin."
    if len(ad) > AD_EN_COK:
        return f"Ad soyad en çok {AD_EN_COK} karakter olabilir."
    yasak = sorted({c for c in ad if not (c.isalpha() or c.isdigit() or c in _AD_ISARET)})
    if yasak:
        return f"Ad soyadda kullanılamayan karakter var: {' '.join(yasak)}"
    if not ad[0].isalpha():
        return "Ad soyad bir harfle başlamalı."
    if sum(1 for k in ad.split(" ") if sum(c.isalpha() for c in k) >= 2) < 2:
        return "Ad ve soyadı (ya da unvanı) en az iki kelime olarak yazın."
    return None


def telefon_hatasi(tel):
    s = str(tel or "").strip()
    if not s:
        return None
    if re.search(r"[^\d\s()+\-]", s) or "+" in s[1:]:
        return "Telefonda yalnızca rakam, boşluk ve + ( ) - olabilir."
    if _telefon_rakam(s) is None:
        return "Telefon 10 haneli bir Türkiye numarası olmalı (ör. 0555 123 45 67)."
    return None


def _telefon_rakam(s):
    r = re.sub(r"\D", "", s)
    if s.startswith("+"):
        if not r.startswith("90"):
            return None
        r = r[2:]
    elif len(r) == 11 and r.startswith("0"):
        r = r[1:]
    if len(r) != 10 or r[0] not in "2345":
        return None
    return r


def telefon_temizle(tel):
    """Geçerli telefonu '0555 123 45 67' biçimine çevirir; boşsa ''."""
    s = str(tel or "").strip()
    if not s:
        return ""
    r = _telefon_rakam(s)
    return f"0{r[:3]} {r[3:6]} {r[6:8]} {r[8:]}"


def cks_hatasi(cks):
    """B-24: ÇKS numarası isteğe bağlıdır ve yalnızca saklanır; biçimi müşteriden öğrenilecek."""
    s = str(cks or "").strip()
    if not s:
        return None
    if len(s) > 20 or not all(c.isdigit() or c.isalpha() or c == "-" for c in s):
        return "ÇKS numarası en çok 20 karakter olabilir; yalnızca harf, rakam ve - içerir."
    return None


def uretici_dogrula(ad, tc, iban, telefon=""):
    """Ön koşullar (K1.1–K1.4). Kimlik tekrarı depo üzerinden ayrıca kontrol edilir.
    Döner: temizlenmiş (ad, tc, iban, telefon)."""
    if not isinstance(telefon, (str, type(None))):
        raise KuralHatasi("Telefon metin olarak gönderilmeli.")
    for hata in (ad_hatasi(ad), tc_hatasi(tc) if not tc_gecerli(tc) else None,
                 iban_hatasi(iban) if not iban_gecerli(iban) else None, telefon_hatasi(telefon)):
        if hata:
            raise KuralHatasi(hata)
    return ad_temizle(ad), tc, iban_temizle(iban), telefon_temizle(telefon)
