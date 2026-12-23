"""Testlerin sisteme bağlandığı tek yer (hexagonal: testler yalnızca bu sınıfı tanır).

İki taşıma var:
- IcTasima: sunucunun kendi API katmanını (http_api.cagir) ağ açmadan, bellekte çalıştırır.
- HttpTasima: çalışan bir sunucuya HTTP ile bağlanır (HEDEF=http://127.0.0.1:8000,
  sunucu --test-modu ile başlatılmış olmalı).

Hocanın arayüz sözleşmesi geldiğinde YALNIZCA bu dosyadaki yollar ve alan adları
sözleşmeye uydurulur; test dosyaları değişmez.

Para: kuruş cinsinden tamsayı. Ağırlık: kg.
"""
import json
import urllib.error
import urllib.request

PERSONEL = {"kantarci": "Kantar-2026", "eksper": "Eksper-2026",
            "muhasebe": "Muhasebe-2026", "yonetici": "Yonetici-2026"}


class Hata(Exception):
    """Sistem isteği reddetti (4xx)."""

    def __init__(self, kod, mesaj):
        super().__init__(f"{kod}: {mesaj}")
        self.kod, self.mesaj = kod, mesaj


class IcTasima:
    def __init__(self):
        from fistik.ayarlar import GUVENLIK
        from fistik import ornek_veri
        from fistik.baglastiricilar.http_api import Oturumlar, cagir, rotalar
        from fistik.baglastiricilar.saat_banka import DosyaBankasi, TestSaati
        from fistik.baglastiricilar.sqlite_depo import SqliteDepo
        from fistik.uygulama.servis import AlimServisi

        self.saat = TestSaati()
        self.servis = AlimServisi(SqliteDepo(":memory:"), self.saat, DosyaBankasi(None),
                                  dict(GUVENLIK, pbkdf2_tur=1000))
        self.oturumlar = Oturumlar(8)
        self.tablo = rotalar(self.servis, self.saat, None, ornek_veri.personel_tohumla, sifirlanabilir=True)
        self._cagir = cagir

    def istek(self, yontem, yol, govde=None, belirtec=None):
        y, _, sorgu = yol.partition("?")
        q = dict(p.split("=", 1) for p in sorgu.split("&") if "=" in p)
        kod, veri, _ = self._cagir(self.tablo, self.oturumlar, self.servis, yontem, y,
                                   json.loads(json.dumps(govde or {})), q, belirtec)
        return kod, json.loads(json.dumps(veri, default=str))


class HttpTasima:
    def __init__(self, taban):
        self.taban = taban.rstrip("/")

    def istek(self, yontem, yol, govde=None, belirtec=None):
        veri = json.dumps(govde).encode() if govde is not None else (b"{}" if yontem == "POST" else None)
        bas = {"Content-Type": "application/json"}
        if belirtec:
            bas["Authorization"] = f"Bearer {belirtec}"
        req = urllib.request.Request(self.taban + yol, data=veri, method=yontem, headers=bas)
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return r.status, json.loads(r.read().decode() or "null")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode() or "null")


class Baglanti:
    def __init__(self, tasima):
        self.t = tasima
        self.oturum = {}
        self.uretici_parola = {}

    # --- ham istek
    def ham(self, rol, yontem, yol, govde=None):
        """Testlerin yetki ve hata kodlarını doğrudan görmesi için: (kod, veri)."""
        return self.t.istek(yontem, yol, govde, self.oturum.get(rol))

    def _c(self, rol, yontem, yol, govde=None):
        kod, veri = self.ham(rol, yontem, yol, govde)
        if kod >= 400:
            raise Hata(kod, (veri or {}).get("hata"))
        return veri

    def giris(self, kullanici_adi, parola):
        return self.t.istek("POST", "/giris", {"kullaniciAdi": kullanici_adi, "parola": parola})

    def sifirla(self):
        kod, _ = self.t.istek("POST", "/test/sifirla", {})
        assert kod == 200, "Sunucu --test-modu ile başlatılmalı"
        self.oturum.clear()
        for rol, parola in PERSONEL.items():
            kod, veri = self.giris(rol, parola)
            assert kod == 200, veri
            self.oturum[rol] = veri["belirtec"]

    def saat(self, hh, mm, gun=None):
        self.t.istek("POST", "/test/saat", {"saat": hh, "dakika": mm, "gun": gun})

    def ileri(self, dakika):
        self.t.istek("POST", "/test/saat-ileri", {"dakika": dakika})

    # --- üretici
    def uretici(self, ad, tc, iban, mustahsil=True, telefon=None):
        g = {"ad": ad, "tc": tc, "iban": iban, "mustahsil": mustahsil}
        if telefon is not None:
            g["telefon"] = telefon
        v = self._c("kantarci", "POST", "/ureticiler", g)
        self.uretici_parola[v["id"]] = v["ilkParola"]
        return v["id"]

    def kendi_kaydi(self, ad, tc, iban, parola, mustahsil=True, telefon=None):
        """Üretici oturum açmadan kendini kaydeder; döner: üretici no."""
        g = {"ad": ad, "tc": tc, "iban": iban, "mustahsil": mustahsil, "parola": parola}
        if telefon is not None:
            g["telefon"] = telefon
        kod, veri = self.t.istek("POST", "/kayit", g)
        if kod >= 400:
            raise Hata(kod, (veri or {}).get("hata"))
        self.uretici_parola[veri["id"]] = parola
        return veri["id"]

    def kimlik_kontrol(self, tc, rol="kantarci"):
        return self._c(rol, "POST", "/ureticiler/kimlik-kontrol", {"tc": tc})

    def uretici_kaydi(self, uid, rol="muhasebe"):
        return self._c(rol, "GET", f"/ureticiler/{uid}")

    def uretici_girisi(self, uid):
        kod, veri = self.giris(uid, self.uretici_parola[uid])
        assert kod == 200, veri
        self.oturum[uid] = veri["belirtec"]
        return uid

    def ureticiler(self):
        return self._c("kantarci", "GET", "/ureticiler")

    # --- teslimat
    def tartim(self, uid, dolu, teslim_eden=None, elle=None):
        g = {"ureticiId": uid, "doluKg": dolu}
        if teslim_eden is not None:
            g["teslimEden"] = teslim_eden
        if elle is not None:
            g["elleGerekce"] = elle
        return self._c("kantarci", "POST", "/teslimatlar", g)["id"]

    def bos(self, tid, bos, cuval, elle=None):
        g = {"bosKg": bos, "cuval": cuval}
        if elle is not None:
            g["elleGerekce"] = elle
        return self._c("kantarci", "POST", f"/teslimatlar/{tid}/bos-tartim", g)

    def kalite(self, tid, nem, citlak, yabanci=None):
        g = {"nem": nem, "citlak": citlak}
        if yabanci is not None:
            g["yabanci"] = yabanci
        return self._c("eksper", "POST", f"/teslimatlar/{tid}/kalite", g)

    def iptal(self, tid, neden=None, rol=None):
        """Tartım sürerken kantarcı; sonrasında yönetici, gerekçeyle (B-39)."""
        rol = rol or ("yonetici" if neden else "kantarci")
        return self._c(rol, "POST", f"/teslimatlar/{tid}/iptal", {"neden": neden or ""})

    def duzelt(self, tid, gerekce="Kantar fişi yeniden okundu", rol="yonetici", **alanlar):
        ad = {"dolu": "doluKg", "bos": "bosKg"}
        g = {ad.get(k, k): v for k, v in alanlar.items()}
        g["gerekce"] = gerekce
        return self._c(rol, "POST", f"/teslimatlar/{tid}/duzeltme", g)

    def itiraz(self, tid, not_=""):
        return self._c("eksper", "POST", f"/teslimatlar/{tid}/itiraz", {"not": not_})

    def itiraz_sonuc(self, tid, nem, citlak):
        return self._c("eksper", "POST", f"/teslimatlar/{tid}/itiraz-sonucu", {"nem": nem, "citlak": citlak})

    def teslimat(self, tid):
        return self._c("muhasebe", "GET", f"/teslimatlar/{tid}")

    def teslimatlar(self):
        return self._c("muhasebe", "GET", "/teslimatlar")

    def denetim(self, tid):
        return self._c("yonetici", "GET", f"/teslimatlar/{tid}/denetim")

    # --- fiyat ve ayar
    def fiyat(self, a, b, c, gun=None):
        """Kuruş/kg. gun: geçmiş bir gün için sonradan girilen fiyat (B-35)."""
        g = {"A": a, "B": b, "C": c}
        if gun is not None:
            g["gun"] = gun
        return self._c("yonetici", "POST", "/fiyatlar", g)

    def fiyat_duzelt(self, fid, a, b, c, gerekce="Fiyat yanlış yazılmıştı", rol="yonetici"):
        return self._c(rol, "POST", f"/fiyatlar/{fid}/duzeltme", {"A": a, "B": b, "C": c, "gerekce": gerekce})

    def fiyat_durumu(self):
        return self._c("yonetici", "GET", "/fiyatlar")

    def ayar_degistir(self, **degisiklik):
        return self._c("yonetici", "POST", "/ayarlar", degisiklik)

    # --- hakediş, avans, ödeme
    def bakiye(self, uid):
        return self._c("muhasebe", "GET", f"/ureticiler/{uid}/bakiye")

    def avans_talep(self, uid, tutar, rol="muhasebe"):
        return self._c(rol, "POST", f"/ureticiler/{uid}/avans", {"tutar": tutar})

    def avans_onay(self, no, rol="yonetici"):
        return self._c(rol, "POST", f"/avans-talepleri/{no}/onay")

    def avans_ret(self, no, neden="Hakediş henüz kesinleşmedi", rol="yonetici"):
        return self._c(rol, "POST", f"/avans-talepleri/{no}/ret", {"neden": neden})

    def avans(self, uid, tutar):
        """Avansın tamamı: muhasebe talep eder, yönetici onaylar (B-41)."""
        return self.avans_onay(self.avans_talep(uid, tutar)["id"])

    def onizle(self, uid):
        return self._c("muhasebe", "GET", f"/ureticiler/{uid}/odeme-onizleme")

    def hazirla(self, uid):
        return self._c("muhasebe", "POST", f"/ureticiler/{uid}/odemeler")

    def onay(self, no):
        return self._c("yonetici", "POST", f"/odemeler/{no}/onay")

    def ret(self, no, neden="IBAN teyit edilecek"):
        return self._c("yonetici", "POST", f"/odemeler/{no}/ret", {"neden": neden})

    def ode(self, uid):
        """Hazırla + onayla."""
        return self.onay(self.hazirla(uid)["no"])

    def odemeler(self):
        return self._c("muhasebe", "GET", "/odemeler")

    def odeme(self, no):
        return self._c("muhasebe", "GET", f"/odemeler/{no}")

    # --- stok ve rapor
    def stok(self, sinif):
        return self._c("muhasebe", "GET", f"/stok/{sinif}")["kg"]

    def stok_cikis(self, sinif, kg):
        return self._c("muhasebe", "POST", f"/stok/{sinif}/cikis", {"kg": kg})

    def rapor(self, gun):
        return self._c("muhasebe", "GET", f"/raporlar/gunluk/{gun.isoformat()}")
