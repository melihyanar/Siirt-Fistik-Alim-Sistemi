"""Kimlik ve yetki · Gizlediği karar: parolaların nasıl saklandığı, hesap kilidi
ve hangi rolün hangi işlemi yapabildiği.

Parolalar düz metin değil, tuzlanmış PBKDF2-SHA256 özeti olarak saklanır.
Art arda 5 hatalı denemede hesap 5 dakika kilitlenir."""
import hashlib
import hmac
import secrets
from datetime import timedelta

from .temel import KuralHatasi

ROLLER = {
    "kantarci": "Kantarcı",
    "eksper": "Eksper",
    "muhasebe": "Muhasebe",
    "yonetici": "Yönetici",
    "uretici": "Üretici",
}

PERSONEL = {"kantarci", "eksper", "muhasebe", "yonetici"}

YETKI = {
    "uretici_kaydet": {"kantarci", "yonetici"},
    "tartim": {"kantarci"},
    "iptal": {"kantarci", "yonetici"},          # tartım sürerken
    "iptal_sonra": {"yonetici"},                # tartımdan sonra, gerekçeyle (B-39)
    "duzeltme": {"yonetici"},                   # ödeme öncesi düzeltme, gerekçeyle (B-16)
    "kalite": {"eksper"},
    "itiraz": {"eksper", "yonetici"},
    "fiyat": {"yonetici"},
    "ayar": {"yonetici"},
    "avans": {"muhasebe", "yonetici"},          # avans talebi
    "avans_onay": {"yonetici"},                 # avans onayı; talep eden onaylayamaz (B-41)
    "odeme_hazirla": {"muhasebe"},
    "odeme_onay": {"yonetici"},
    "stok_cikis": {"muhasebe", "yonetici"},
    "uretici_duzenle": {"kantarci", "muhasebe", "yonetici"},  # telefon ve ÇKS
    "uretici_yonet": {"yonetici"},              # ad, IBAN, müstahsil; pasife alma, silme (B-42)
    "personel_yonet": {"yonetici"},             # personel ekleme, pasife alma, parola sıfırlama
    "personel_okur": PERSONEL,
}

KULLANICI_ADI_DESENI = r"[a-z][a-z0-9._-]{2,29}"


def kullanici_adi_hatasi(ka):
    import re
    if not isinstance(ka, str) or not re.fullmatch(KULLANICI_ADI_DESENI, ka):
        return "Kullanıcı adı 3–30 karakter olmalı; küçük harfle başlamalı, yalnızca a–z, rakam, nokta, tire ve alt çizgi içermeli."
    return None


class YetkiHatasi(KuralHatasi):
    """Kullanıcı bu işlemi yapamaz."""


class GirisHatasi(KuralHatasi):
    """Kullanıcı adı ya da parola yanlış, ya da hesap kilitli."""


def yetki_kontrol(kim, islem):
    if not kim:
        raise YetkiHatasi("Bu işlem için giriş yapmalısınız.")
    if kim["rol"] not in YETKI[islem]:
        raise YetkiHatasi(f"{ROLLER[kim['rol']]} rolü bu işlemi yapamaz.")


def parola_ozeti(parola, tuz, tur):
    return hashlib.pbkdf2_hmac("sha256", parola.encode("utf-8"), bytes.fromhex(tuz), tur).hex()


def yeni_ozet(parola, tur):
    if not isinstance(parola, str) or len(parola) < 8:
        raise KuralHatasi("Parola en az 8 karakter olmalı.")
    tuz = secrets.token_hex(16)
    return tuz, parola_ozeti(parola, tuz, tur)


def parola_hatasi(parola, tc=""):
    """Üreticinin kendi seçtiği parola için kurallar; uygunsa None."""
    if not isinstance(parola, str) or not parola:
        return "Parola girin."
    if len(parola) < 8:
        return "Parola en az 8 karakter olmalı."
    if len(parola) > 64:
        return "Parola en çok 64 karakter olabilir."
    if not any(c.isalpha() for c in parola) or not any(c.isdigit() for c in parola):
        return "Parola en az bir harf ve bir rakam içermeli."
    if tc and tc in parola:
        return "Parola T.C. kimlik numaranızı içeremez."
    return None


def parola_dogru_mu(parola, tuz, ozet, tur):
    return hmac.compare_digest(parola_ozeti(parola or "", tuz, tur), ozet)


def kilitli_mi(kullanici, simdi):
    return bool(kullanici.get("kilit_bitis") and kullanici["kilit_bitis"] > simdi)


def hatali_deneme(kullanici, simdi, guvenlik):
    """Hatalı denemeyi sayar; sınıra gelince kilit bitiş anını döner."""
    sayi = (kullanici.get("hatali") or 0) + 1
    if sayi >= guvenlik["kilit_deneme"]:
        return 0, simdi + timedelta(minutes=guvenlik["kilit_dakika"])
    return sayi, None


def yeni_parola():
    """Üretici için ilk parola: 10 karakter, karışması kolay harfler yok."""
    harfler = "abcdefghjkmnpqrstuvwxyz23456789"
    while True:  # en az bir harf ve bir rakam (parola kuralı)
        p = "".join(secrets.choice(harfler) for _ in range(10))
        if any(c.isalpha() for c in p) and any(c.isdigit() for c in p):
            return p
