"""Sunucuyu başlatır: python -m fistik [--port 8000] [--db fistik.db] [--ornek-veri] [--test-modu]"""
import argparse
import getpass
import sys
import threading
import webbrowser
from pathlib import Path

from .ayarlar import GUVENLIK
from .baglastiricilar.http_api import sunucu
from .baglastiricilar.saat_banka import DosyaBankasi, SistemSaati, TestSaati
from .baglastiricilar.sqlite_depo import EskiVeritabani, SqliteDepo
from .uygulama.servis import AlimServisi
from . import ornek_veri


def ilk_yonetici_olustur(servis, girdi=input, gizli=getpass.getpass):
    """Komut satırında sorar; döner: çıkış kodu."""
    from .cekirdek.temel import KuralHatasi
    print("İlk yönetici hesabı (sonraki personeli bu hesapla Personel ekranından eklersiniz).")
    try:
        ka = girdi("Kullanıcı adı (küçük harf, ör. yonetici): ").strip()
        ad = girdi("Ad soyad: ").strip()
        parola = gizli("Parola (en az 8 karakter, harf ve rakam): ")
        if gizli("Parola (tekrar): ") != parola:
            print("Parolalar aynı değil. Hesap oluşturulmadı.")
            return 1
        h = servis.ilk_yonetici(ka, ad, parola)
    except (KuralHatasi, EOFError, KeyboardInterrupt) as e:
        print(f"Hesap oluşturulmadı: {e}")
        return 1
    print(f"Yönetici hesabı açıldı: {h['kullanici_adi']}. Şimdi sunucuyu başlatıp bu hesapla girin.")
    return 0


def main():
    p = argparse.ArgumentParser(description="Siirt Fıstığı Alım ve Üretici Ödeme Sistemi")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--db", default="fistik.db", help="SQLite dosyası (':memory:' bellekte tutar)")
    p.add_argument("--ornek-veri", action="store_true",
                   help="Gösterim: örnek veriler, herkesçe bilinen deneme hesapları ve ileri alınabilen saat.")
    p.add_argument("--tarayici", action="store_true", help="Sunucu açılınca tarayıcıda sayfayı aç.")
    p.add_argument("--test-modu", action="store_true",
                   help="Otomatik testler için: /test/sifirla ve ayarlanabilir saat. Gerçek kullanımda açmayın.")
    p.add_argument("--ilk-yonetici", action="store_true",
                   help="Kurulum: hiç yönetici yokken ilk yönetici hesabını oluşturur ve çıkar.")
    a = p.parse_args()
    for akis in (sys.stdout, sys.stderr):
        try:
            akis.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    test_saati = None
    if a.test_modu:
        test_saati = TestSaati()
    elif a.ornek_veri:
        test_saati = TestSaati(SistemSaati().simdi())
    saat = test_saati or SistemSaati()
    guvenlik = dict(GUVENLIK, pbkdf2_tur=1000) if a.test_modu else GUVENLIK
    try:
        depo = SqliteDepo(a.db)
    except EskiVeritabani as e:
        raise SystemExit(str(e))
    servis = AlimServisi(depo, saat, DosyaBankasi(None if a.test_modu else "odeme_talimatlari.csv"), guvenlik)
    if a.ilk_yonetici:
        raise SystemExit(ilk_yonetici_olustur(servis))
    if a.ornek_veri and ornek_veri.yukle(servis):
        print("Örnek veriler yüklendi.")
    if a.test_modu:
        ornek_veri.personel_tohumla(servis)
    personel_var = any(servis.depo.kullanici_getir(k) for k, *_ in ornek_veri.PERSONEL) or servis.depo.personel()
    if not personel_var:
        print("Uyarı: hiç personel hesabı yok. Gerçek kullanım için önce ilk yöneticiyi oluşturun:\n"
              f"  python -m fistik --ilk-yonetici --db {a.db}\n"
              "Gösterim için --ornek-veri ile başlatın.")

    arayuz = Path(__file__).resolve().parent.parent / "arayuz" / "index.html"
    statik = arayuz.read_bytes() if arayuz.exists() else None
    srv = None
    for port in range(a.port, a.port + 20):
        try:
            srv = sunucu(servis, a.host, port, test_saati, statik,
                         (lambda: ornek_veri.gosterim_hesaplari(servis)) if (a.ornek_veri or a.test_modu) else None,
                         ornek_veri.personel_tohumla if a.test_modu else None, guvenlik["oturum_saat"], a.test_modu)
            break
        except OSError:
            print(f"{port} numaralı kapı (port) dolu, bir sonrakini deniyorum…")
    if srv is None:
        raise SystemExit("Boş bir kapı (port) bulunamadı. Açık kalan eski siyah pencereleri kapatıp yeniden deneyin.")
    a.port = port
    mod = " · TEST MODU" if a.test_modu else (" · GÖSTERİM (deneme hesapları açık)" if a.ornek_veri else "")
    print(f"Siirt Fıstık Alım Merkezi çalışıyor. Tarayıcıda açın: http://{a.host}:{a.port}  · veritabanı: {a.db}{mod}")
    print("Durdurmak için bu pencereyi kapatın ya da Ctrl+C'ye basın.")
    if a.tarayici:
        threading.Timer(1.0, webbrowser.open, args=(f"http://127.0.0.1:{a.port}",)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
