"""M13 API bağdaştırıcısı · Gizlediği karar: arayüz sözleşmesinin uç noktaları,
alan adları ve oturumun nasıl taşındığı. Hocanın arayüz sözleşmesi geldiğinde
YALNIZCA bu dosyadaki rotalar ve _*_json() alan adları değişir.

Para tutarları kuruş cinsinden tamsayıdır (ADR-002). Hata kodları:
400 bozuk istek · 401 giriş gerekli ya da yanlış · 403 yetki yok ·
404 kayıt yok · 422 kural ihlali. Gövde her zaman {"hata": "..."}.

Oturum: POST /giris başarılıysa HttpOnly, SameSite=Strict bir "oturum" çerezi
verilir. Programlar aynı belirteci "Authorization: Bearer ..." ile de gönderebilir.
"""
import os
import socket
import json
import re
import secrets
import time
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

from ..cekirdek import kimlik
from ..cekirdek.temel import Bulunamadi, KuralHatasi


def _iso(v):
    return v.isoformat() if v is not None and hasattr(v, "isoformat") else v


def _teslimat_json(t):
    return {
        "id": t["id"], "ureticiId": t["uretici_id"], "durum": t["durum"],
        "dolu": t["dolu"], "bos": t.get("bos"), "cuval": t.get("cuval"), "net": t.get("net"),
        "nem": t.get("nem"), "citlak": t.get("citlak"), "sinif": t.get("sinif"),
        "nemDusum": t.get("nem_dusum"), "kg": t.get("kg"), "fiyat": t.get("fiyat"), "tutar": t.get("tutar"),
        "anDolu": _iso(t.get("an_dolu")), "anBos": _iso(t.get("an_bos")), "anKalite": _iso(t.get("an_kalite")),
        "anFiyat": _iso(t.get("an_fiyat")), "odemeNo": t.get("odeme_no"),
        "retNedeni": t.get("ret_nedeni"), "itirazNotu": t.get("itiraz_notu"),
        "teslimEden": t.get("teslim_eden"), "elleGerekce": t.get("elle_gerekce"),
        "yabanci": t.get("yabanci"), "yabanciDusum": t.get("yabanci_dusum"),
        "fiyatId": t.get("fiyat_id"), "iptalNedeni": t.get("iptal_nedeni"),
    }


IBAN_GOREN = {"muhasebe", "yonetici", "uretici"}  # B-43: kantarcı ve eksper IBAN'ın tamamını görmez


def _iban_maske(iban):
    return iban[:4] + " **** **** **** **** " + iban[-4:]


def _uretici_json(u, ilk_parola=None, kim=None):
    iban = u["iban"] if (kim is None or kim["rol"] in IBAN_GOREN) else _iban_maske(u["iban"])
    d = {"id": u["id"], "ad": u["ad"], "iban": iban, "telefon": u["telefon"], "cks": u.get("cks"),
         "mustahsil": u["mustahsil"], "tc": u["tc"][:3] + "*****" + u["tc"][8:], "kayit": _iso(u["kayit"]),
         "aktif": u.get("aktif", True)}
    if "kendi_kaydi" in u:
        d["kendiKaydi"] = u["kendi_kaydi"]  # True: kimliği henüz kantarda görülmedi
    if ilk_parola:
        d["ilkParola"] = ilk_parola  # yalnızca kayıt anında, bir kez
    return d


def _odeme_json(p):
    return {"no": p.get("no"), "uid": p.get("uid"), "durum": p.get("durum"), "an": _iso(p.get("an")),
            "hazirlayan": p.get("hazirlayan"), "onaylayan": p.get("onaylayan"), "anKarar": _iso(p.get("an_karar")),
            "retNedeni": p.get("ret_nedeni"), "teslimatlar": p["teslimatlar"], "brut": p["brut"],
            "kesintiler": p["kesintiler"], "kesinti": p["kesinti"], "mahsup": p["mahsup"], "net": p["net"]}


def _fiyat_json(f):
    return f and {"id": f.get("id"), "gun": _iso(f.get("gun")), "an": _iso(f["an"]), "giren": f.get("giren"),
                  "A": f["A"], "B": f["B"], "C": f["C"]}


def _avans_talep_json(a):
    return {"id": a["id"], "ureticiId": a["uretici_id"], "tutar": a["tutar"], "an": _iso(a["an"]),
            "talepEden": a["talep_eden"], "durum": a["durum"], "onaylayan": a.get("onaylayan"),
            "anKarar": _iso(a.get("an_karar")), "retNedeni": a.get("ret_nedeni")}


def _kullanici_json(k):
    return k and {"kullaniciAdi": k["kullanici_adi"], "ad": k["ad"], "rol": k["rol"],
                  "rolAdi": kimlik.ROLLER[k["rol"]], "ureticiId": k["uretici_id"]}


def _hesap_json(k):
    return {"kullaniciAdi": k["kullanici_adi"], "ad": k["ad"], "rol": k["rol"], "rolAdi": kimlik.ROLLER[k["rol"]],
            "aktif": k.get("aktif", True), "kilitli": k.get("kilitli", False), "hatali": k.get("hatali", 0)}


def _personel(k):
    kimlik.yetki_kontrol(k, "personel_okur")
    return True


def _gerekli(g, *alanlar):
    eksik = [a for a in alanlar if a not in g]
    if eksik:
        raise KuralHatasi("Eksik alan: " + ", ".join(eksik))
    return [g[a] for a in alanlar]


class Oturumlar:
    def __init__(self, saat_suresi):
        self.sure = saat_suresi * 3600
        self._d = {}

    def ac(self, kullanici):
        tok = secrets.token_urlsafe(32)
        self._d[tok] = (kullanici, time.time() + self.sure)
        return tok

    def bul(self, tok):
        v = self._d.get(tok or "")
        if not v or v[1] < time.time():
            self._d.pop(tok or "", None)
            return None
        return v[0]

    def kapat(self, tok):
        self._d.pop(tok or "", None)

    def temizle(self):
        self._d.clear()


def rotalar(s, test_saati=None, gosterim_hesaplari=None, tohumla=None, sifirlanabilir=False):
    """(yöntem, yol kalıbı, işleyici). İşleyici (gövde, sorgu, kim, **yol) alır, (kod, json) döner."""
    T = _teslimat_json
    R = [
        # --- herkese açık
        ("GET", r"/saglik", lambda g, q, k: (200, {"durum": "çalışıyor", "saatAyarlanir": test_saati is not None,
                                                     "gosterim": bool(gosterim_hesaplari), "saat": _iso(s.saat.simdi())})),
        ("GET", r"/ayarlar", lambda g, q, k: (200, s.ayar())),
        ("GET", r"/ozet", lambda g, q, k: (200, {**s.ozet(), "bugununFiyati": _fiyat_json(s.bugunun_fiyati()),
                                                  "sonFiyat": _fiyat_json(s.depo.son_fiyat())})),
        ("GET", r"/fiyatlar/bugun", lambda g, q, k: (200, _fiyat_json(s.bugunun_fiyati()))),
        ("POST", r"/hesap-onizleme", lambda g, q, k: (200, s.hesap_onizle(
            *_gerekli(g, "doluKg", "bosKg", "cuval", "nem", "citlak"), g.get("mustahsil", True)))),
        ("GET", r"/gosterim-hesaplari", lambda g, q, k: (200, (gosterim_hesaplari() if callable(gosterim_hesaplari) else gosterim_hesaplari) or [])),
        ("GET", r"/ben", lambda g, q, k: (200, _kullanici_json(k))),
        # --- üreticiler
        ("GET", r"/ureticiler", lambda g, q, k: (200, [_uretici_json(u, kim=k) for u in s.ureticiler(k)])),
        ("POST", r"/ureticiler", lambda g, q, k: (201, (lambda u: _uretici_json(u, u["ilkParola"], k))(
            s.uretici_kaydet(k, *_gerekli(g, "ad", "tc", "iban"), g.get("telefon", ""), g.get("mustahsil", True),
                             None, g.get("cks", ""))))),
        ("POST", r"/kayit", lambda g, q, k: (201, _uretici_json(s.kendi_kaydi(
            *_gerekli(g, "ad", "tc", "iban"), g.get("telefon", ""), g.get("mustahsil", True), g.get("parola", ""),
            g.get("cks", ""))))),
        ("POST", r"/ureticiler/kimlik-kontrol", lambda g, q, k: (200, s.kimlik_kontrol(k, *_gerekli(g, "tc")))),
        ("GET", r"/ureticiler/(?P<uid>[^/]+)", lambda g, q, k, uid: (200, _uretici_json(s.uretici(k, uid), kim=k))),
        ("POST", r"/ureticiler/(?P<uid>[^/]+)/duzenle", lambda g, q, k, uid: (200, _uretici_json(s.uretici_guncelle(
            k, uid, {a: g.get(a) for a in ("ad", "iban", "telefon", "cks", "mustahsil")}, g.get("gerekce", ""),
            g.get("kimlikGoruldu", False)), kim=k))),
        ("POST", r"/ureticiler/(?P<uid>[^/]+)/pasif", lambda g, q, k, uid: (200, _uretici_json(s.uretici_aktiflik(k, uid, False, g.get("gerekce", "")), kim=k))),
        ("POST", r"/ureticiler/(?P<uid>[^/]+)/etkin", lambda g, q, k, uid: (200, _uretici_json(s.uretici_aktiflik(k, uid, True, g.get("gerekce", "")), kim=k))),
        ("POST", r"/ureticiler/(?P<uid>[^/]+)/sil", lambda g, q, k, uid: (200, s.uretici_sil(k, uid, g.get("gerekce", "")))),
        ("POST", r"/ureticiler/(?P<uid>[^/]+)/parola-sifirla", lambda g, q, k, uid: (200, s.parola_sifirla(k, uid))),
        # --- personel ve hesap
        ("GET", r"/personel", lambda g, q, k: (200, [_hesap_json(x) for x in s.personel_listesi(k)])),
        ("POST", r"/personel", lambda g, q, k: (201, _hesap_json(s.personel_ekle(k, *_gerekli(g, "kullaniciAdi", "ad", "rol", "parola"))))),
        ("POST", r"/personel/(?P<ka>[^/]+)/duzenle", lambda g, q, k, ka: (200, _hesap_json(s.personel_guncelle(k, ka, g.get("ad"), g.get("rol"), g.get("aktif"))))),
        ("POST", r"/personel/(?P<ka>[^/]+)/parola-sifirla", lambda g, q, k, ka: (200, s.parola_sifirla(k, ka, g.get("parola")))),
        ("POST", r"/personel/(?P<ka>[^/]+)/kilit-ac", lambda g, q, k, ka: (200, s.kilit_ac(k, ka))),
        ("POST", r"/parola", lambda g, q, k: (200, s.parola_degistir(k, *_gerekli(g, "eski", "yeni")))),
        ("GET", r"/ureticiler/(?P<uid>[^/]+)/bakiye", lambda g, q, k, uid: (200, s.bakiye(k, uid))),
        ("POST", r"/ureticiler/(?P<uid>[^/]+)/avans", lambda g, q, k, uid: (201, _avans_talep_json(s.avans_talep(k, uid, *_gerekli(g, "tutar"))))),
        ("GET", r"/avans-talepleri", lambda g, q, k: (200, [_avans_talep_json(a) for a in s.avans_talepleri(k, q.get("durum"))])),
        ("POST", r"/avans-talepleri/(?P<no>\d+)/onay", lambda g, q, k, no: (200, _avans_talep_json(s.avans_onayla(k, int(no))))),
        ("POST", r"/avans-talepleri/(?P<no>\d+)/ret", lambda g, q, k, no: (200, _avans_talep_json(s.avans_reddet(k, int(no), g.get("neden", ""))))),
        ("GET", r"/ureticiler/(?P<uid>[^/]+)/odeme-onizleme", lambda g, q, k, uid: (200, _odeme_json(s.odeme_onizle(k, uid)))),
        ("POST", r"/ureticiler/(?P<uid>[^/]+)/odemeler", lambda g, q, k, uid: (201, _odeme_json(s.odeme_hazirla(k, uid)))),
        # --- ödemeler
        ("GET", r"/odemeler", lambda g, q, k: (200, [_odeme_json(o) for o in s.odemeler(k, q.get("uretici"), q.get("durum"))])),
        ("GET", r"/odemeler/(?P<no>[^/]+)", lambda g, q, k, no: (200, _odeme_json(s.odeme_getir(k, no)))),
        ("POST", r"/odemeler/(?P<no>[^/]+)/onay", lambda g, q, k, no: (200, _odeme_json(s.odeme_onayla(k, no)))),
        ("POST", r"/odemeler/(?P<no>[^/]+)/ret", lambda g, q, k, no: (200, _odeme_json(s.odeme_reddet(k, no, g.get("neden", ""))))),
        # --- teslimatlar
        ("GET", r"/teslimatlar", lambda g, q, k: (200, [T(t) for t in s.teslimatlar(k, q.get("uretici"), q.get("durum"))])),
        ("POST", r"/teslimatlar", lambda g, q, k: (201, T(s.tartim_baslat(k, *_gerekli(g, "ureticiId", "doluKg"),
                                                                          g.get("teslimEden", ""), g.get("elleGerekce", ""))))),
        ("GET", r"/teslimatlar/(?P<tid>[^/]+)", lambda g, q, k, tid: (200, T(s.teslimat(k, tid)))),
        ("POST", r"/teslimatlar/(?P<tid>[^/]+)/bos-tartim", lambda g, q, k, tid: (200, T(s.tartim_tamamla(k, tid, *_gerekli(g, "bosKg", "cuval"), g.get("elleGerekce", ""))))),
        ("POST", r"/teslimatlar/(?P<tid>[^/]+)/kalite", lambda g, q, k, tid: (200, T(s.kalite_gir(k, tid, *_gerekli(g, "nem", "citlak"), g.get("yabanci", 0))))),
        ("POST", r"/teslimatlar/(?P<tid>[^/]+)/iptal", lambda g, q, k, tid: (200, T(s.iptal(k, tid, g.get("neden", ""))))),
        ("POST", r"/teslimatlar/(?P<tid>[^/]+)/satis-ret", lambda g, q, k, tid: (200, T(s.satis_reddet(k, tid, g.get("neden", ""))))),
        ("POST", r"/teslimatlar/(?P<tid>[^/]+)/itiraz", lambda g, q, k, tid: (200, T(s.itiraz(k, tid, g.get("not", ""))))),
        ("POST", r"/teslimatlar/(?P<tid>[^/]+)/itiraz-sonucu", lambda g, q, k, tid: (200, T(s.itiraz_sonucu(k, tid, *_gerekli(g, "nem", "citlak"), g.get("yabanci"))))),
        ("POST", r"/teslimatlar/(?P<tid>[^/]+)/duzeltme", lambda g, q, k, tid: (200, T(s.duzeltme(
            k, tid, {a: g.get(b) for a, b in (("dolu", "doluKg"), ("bos", "bosKg"), ("cuval", "cuval"), ("nem", "nem"),
                                              ("citlak", "citlak"), ("yabanci", "yabanci"))}, g.get("gerekce", ""))))),
        ("GET", r"/teslimatlar/(?P<tid>[^/]+)/denetim", lambda g, q, k, tid: (200, [
            {"an": _iso(d["an"]), "kullanici": d["kullanici"], "mesaj": d["mesaj"]} for d in s.denetim(k, tid)])),
        # --- yönetim
        ("POST", r"/fiyatlar", lambda g, q, k: (201, _fiyat_json(s.fiyat_gir(k, {x: g.get(x) for x in ("A", "B", "C")}, g.get("gun"))))),
        ("GET", r"/fiyatlar", lambda g, q, k: (200, (lambda d: {
            "fiyatlar": [{**_fiyat_json(f), "acik": f["acik"], "kapali": f["kapali"]} for f in d["fiyatlar"]],
            "bekleyenGunler": d["bekleyenGunler"]})(s.fiyat_durumu(k)))),
        ("POST", r"/fiyatlar/(?P<no>\d+)/duzeltme", lambda g, q, k, no: (200, (lambda f: {**_fiyat_json(f), "yenidenHesaplanan": f["yenidenHesaplanan"]})(
            s.fiyat_duzelt(k, int(no), {x: g.get(x) for x in ("A", "B", "C")}, g.get("gerekce", ""))))),
        ("POST", r"/ayarlar", lambda g, q, k: (200, s.ayar_degistir(k, g))),
        ("GET", r"/ayarlar/gecmis", lambda g, q, k: (200, [{"an": _iso(a["an"]), "degistiren": a["degistiren"], "icerik": a["icerik"]}
                                                            for a in s.ayar_gecmisi(k)])),
        ("GET", r"/stok", lambda g, q, k: (200, _personel(k) and {x: s.stok(x) for x in ("A", "B", "C")})),
        ("GET", r"/stok/(?P<sinif>[ABC])", lambda g, q, k, sinif: (200, _personel(k) and {"sinif": sinif, "kg": s.stok(sinif)})),
        ("POST", r"/stok/(?P<sinif>[ABC])/cikis", lambda g, q, k, sinif: (201, s.stok_cikis(k, sinif, *_gerekli(g, "kg"), g.get("aciklama", "")))),
        ("GET", r"/raporlar/gunluk/(?P<gun>\d{4}-\d{2}-\d{2})", lambda g, q, k, gun: (200, s.gun_sonu_raporu(k, date.fromisoformat(gun)))),
        ("GET", r"/denetim", lambda g, q, k: (200, [{"an": _iso(d["an"]), "kullanici": d["kullanici"], "mesaj": d["mesaj"], "ref": d["ref"]}
                                                    for d in s.denetim(k, None, int(q.get("limit", 200)))])),
        ("GET", r"/dokum", lambda g, q, k: (200, (lambda d: {
            "uretici": _uretici_json(d["uretici"]), "teslimatlar": [T(t) for t in d["teslimatlar"]],
            "avansTalepleri": [_avans_talep_json(a) for a in d["avansTalepleri"]],
            "odemeler": [_odeme_json(o) for o in d["odemeler"]], "bakiye": d["bakiye"],
            "avanslar": [{"an": _iso(a["an"]), "tutar": a["tutar"], "aciklama": a["aciklama"]} for a in d["avanslar"]]})(s.dokum(k)))),
    ]
    if test_saati is not None:  # yalnızca --test-modu ve --ornek-veri ile açılır
        def sifirla(g, q, k):
            s.depo.sifirla()
            s._kendi_kayitlar = []  # kayıt deneme sınırı da sıfırlanır
            test_saati.sifirla()
            if tohumla:
                tohumla(s)
            return 200, {"tamam": True}

        def saat(g, q, k):
            test_saati.ayarla(int(g["saat"]), int(g["dakika"]), g.get("gun"))
            return 200, {"an": _iso(test_saati.simdi())}

        def ileri(g, q, k):
            test_saati.ileri(int(g.get("dakika", 60)))
            return 200, {"an": _iso(test_saati.simdi())}

        def simdi(g, q, k):
            test_saati.gercek()
            return 200, {"an": _iso(test_saati.simdi())}
        R += [("POST", r"/test/saat", saat), ("POST", r"/test/saat-ileri", ileri), ("POST", r"/test/saat-simdi", simdi)]
        if sifirlanabilir:  # veritabanını siler: yalnızca --test-modu
            R.append(("POST", r"/test/sifirla", sifirla))
    return [(y, re.compile(f"^{k}$"), f) for y, k, f in R]


def cagir(tablo, oturumlar, servis, yontem, yol, govde, sorgu, belirtec):
    """Rota tablosunda isteği yürütür. Döner: (kod, veri, yeni_belirtec ya da None ya da '')."""
    if yontem == "POST" and yol == "/giris":
        try:
            kim = servis.giris(*_gerekli(govde, "kullaniciAdi", "parola"))
        except kimlik.GirisHatasi as e:
            return 401, {"hata": str(e)}, None
        except KuralHatasi as e:
            return 400, {"hata": str(e)}, None
        tok = oturumlar.ac(kim)
        return 200, {"kullanici": _kullanici_json(kim), "belirtec": tok}, tok
    if yontem == "POST" and yol == "/cikis":
        oturumlar.kapat(belirtec)
        return 200, {"tamam": True}, ""
    kim = oturumlar.bul(belirtec)
    if kim:  # kapatılan hesap hemen dışarı düşer; rol değişikliği hemen geçerli olur
        kim = servis.oturum_kullanicisi(kim)
        if not kim:
            oturumlar.kapat(belirtec)
    for y, kalip, f in tablo:
        m = kalip.match(yol)
        if y == yontem and m:
            try:
                kod, veri = f(govde, sorgu, kim, **{a: unquote(b) for a, b in m.groupdict().items()})
            except kimlik.YetkiHatasi as e:
                return (401 if not kim else 403), {"hata": str(e)}, None
            except Bulunamadi as e:
                return 404, {"hata": str(e)}, None
            except KuralHatasi as e:
                return 422, {"hata": str(e)}, None
            except (TypeError, ValueError, KeyError) as e:
                return 400, {"hata": f"Geçersiz istek: {e}"}, None
            return kod, veri, None
    return 404, {"hata": "Böyle bir uç nokta yok."}, None


def isleyici_sinifi(servis, oturumlar, tablo, statik=None, test_modu=False):
    class Isleyici(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _gonder(self, kod, veri, tur="application/json; charset=utf-8", cerez=None):
            govde = veri if isinstance(veri, bytes) else json.dumps(veri, ensure_ascii=False, default=str).encode()
            self.send_response(kod)
            self.send_header("Content-Type", tur)
            self.send_header("Content-Length", str(len(govde)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            if cerez is not None:
                ek = f"; Max-Age={oturumlar.sure}" if cerez else "; Max-Age=0"
                self.send_header("Set-Cookie", f"oturum={cerez}; HttpOnly; SameSite=Strict; Path=/{ek}")
            self.end_headers()
            self.wfile.write(govde)

        def _belirtec(self):
            a = self.headers.get("Authorization", "")
            if a.startswith("Bearer "):
                return a[7:]
            for parca in (self.headers.get("Cookie") or "").split(";"):
                ad, _, deger = parca.strip().partition("=")
                if ad == "oturum":
                    return deger
            return None

        def _yurut(self, yontem):
            u = urlparse(self.path)
            if yontem == "GET" and u.path in ("/", "/index.html") and statik:
                return self._gonder(200, statik, "text/html; charset=utf-8")
            try:
                n = int(self.headers.get("Content-Length") or 0)
                govde = json.loads(self.rfile.read(n) or b"{}") if n else {}
                if not isinstance(govde, dict):
                    raise ValueError
            except ValueError:
                return self._gonder(400, {"hata": "Gövde geçerli bir JSON nesnesi olmalı."})
            sorgu = {k: v[0] for k, v in parse_qs(u.query).items()}
            kod, veri, yeni = cagir(tablo, oturumlar, servis, yontem, u.path, govde, sorgu, self._belirtec())
            if isinstance(veri, dict) and "belirtec" in veri and not test_modu:
                veri = {k: v for k, v in veri.items() if k != "belirtec"}  # belirteç yalnızca çerezde
            self._gonder(kod, veri, cerez=yeni)

        def do_GET(self):
            self._yurut("GET")

        def do_POST(self):
            self._yurut("POST")

    return Isleyici


class _OzelSunucu(ThreadingHTTPServer):
    """Kapıyı (port) başka bir programla paylaşmaz. Windows'ta SO_REUSEADDR, aynı kapıyı
    dinleyen ikinci bir programa izin verir; bu yüzden orada kapı yalnız bize ayrılır."""
    allow_reuse_address = os.name != "nt"
    request_queue_size = 128  # aynı anda açılan çok sayıda sayfa bağlantısı geri çevrilmesin

    def server_bind(self):
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def sunucu(servis, host, port, test_saati=None, statik=None, gosterim_hesaplari=None, tohumla=None, oturum_saat=8,
           test_modu=False):
    oturumlar = Oturumlar(oturum_saat)
    tablo = rotalar(servis, test_saati, gosterim_hesaplari, tohumla, sifirlanabilir=test_modu)
    return _OzelSunucu((host, port), isleyici_sinifi(servis, oturumlar, tablo, statik, test_modu))
