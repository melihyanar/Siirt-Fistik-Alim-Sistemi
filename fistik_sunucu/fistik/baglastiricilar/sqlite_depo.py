"""M13 Kalıcılık bağdaştırıcısı · Gizlediği karar: verinin hangi veritabanında,
hangi şemayla tutulduğu (SQLite; başka bir veritabanına geçiş yalnızca bu
dosyayı değiştirir)."""
import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import date, datetime

from ..uygulama.portlar import Depo

SURUM = 4
SEMA = """
CREATE TABLE IF NOT EXISTS sayac (ad TEXT PRIMARY KEY, deger INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS ayar (
  id INTEGER PRIMARY KEY AUTOINCREMENT, an TEXT NOT NULL, degistiren TEXT NOT NULL, icerik TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS kullanici (
  kullanici_adi TEXT PRIMARY KEY, ad TEXT NOT NULL,
  rol TEXT NOT NULL CHECK (rol IN ('kantarci','eksper','muhasebe','yonetici','uretici')),
  tuz TEXT NOT NULL, ozet TEXT NOT NULL, uretici_id TEXT, hatali INTEGER NOT NULL DEFAULT 0, kilit_bitis TEXT,
  aktif INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS uretici (
  id TEXT PRIMARY KEY, ad TEXT NOT NULL, tc TEXT NOT NULL UNIQUE, iban TEXT NOT NULL,
  telefon TEXT, mustahsil INTEGER NOT NULL DEFAULT 1, kayit TEXT NOT NULL, cks TEXT,
  aktif INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS teslimat (
  id TEXT PRIMARY KEY, uretici_id TEXT NOT NULL REFERENCES uretici(id),
  durum TEXT NOT NULL CHECK (durum IN ('Tartılıyor','Tartıldı','Fiyat bekliyor','Fiyatlandı','İtirazda',
                                       'Ödeme hazırlandı','Ödendi','Reddedildi','İptal edildi')),
  dolu REAL NOT NULL, bos REAL, cuval INTEGER, net REAL, nem REAL, citlak REAL,
  sinif TEXT CHECK (sinif IS NULL OR sinif IN ('A','B','C')), nem_dusum REAL, kg REAL,
  fiyat INTEGER, tutar INTEGER, kurallar TEXT NOT NULL,
  an_dolu TEXT NOT NULL, an_bos TEXT, an_kalite TEXT, an_fiyat TEXT,
  odeme_no TEXT, ret_nedeni TEXT, itiraz_notu TEXT,
  teslim_eden TEXT, elle_gerekce TEXT, yabanci REAL, yabanci_dusum REAL, fiyat_id INTEGER, iptal_nedeni TEXT,
  CHECK (net IS NULL OR net > 0), CHECK (kg IS NULL OR net IS NULL OR kg <= net),
  CHECK (durum <> 'Ödendi' OR odeme_no IS NOT NULL),
  CHECK (durum NOT IN ('Fiyatlandı','Ödeme hazırlandı','Ödendi') OR tutar IS NOT NULL));
CREATE TABLE IF NOT EXISTS fiyat (
  id INTEGER PRIMARY KEY AUTOINCREMENT, gun TEXT NOT NULL, an TEXT NOT NULL, giren TEXT NOT NULL,
  a INTEGER NOT NULL CHECK (a > 0), b INTEGER NOT NULL CHECK (b > 0), c INTEGER NOT NULL CHECK (c > 0));
CREATE TABLE IF NOT EXISTS avans_hareket (
  id INTEGER PRIMARY KEY AUTOINCREMENT, uretici_id TEXT NOT NULL REFERENCES uretici(id),
  tutar INTEGER NOT NULL, an TEXT NOT NULL, aciklama TEXT, yapan TEXT);
CREATE TABLE IF NOT EXISTS avans_talep (
  id INTEGER PRIMARY KEY AUTOINCREMENT, uretici_id TEXT NOT NULL REFERENCES uretici(id),
  tutar INTEGER NOT NULL CHECK (tutar > 0), an TEXT NOT NULL, talep_eden TEXT NOT NULL,
  durum TEXT NOT NULL CHECK (durum IN ('Bekliyor','Onaylandı','Reddedildi')),
  onaylayan TEXT, an_karar TEXT, ret_nedeni TEXT,
  CHECK (onaylayan IS NULL OR onaylayan <> talep_eden));  -- B-41: avansta da dört göz
CREATE TABLE IF NOT EXISTS odeme (
  no TEXT PRIMARY KEY, uretici_id TEXT NOT NULL REFERENCES uretici(id),
  durum TEXT NOT NULL CHECK (durum IN ('Hazırlandı','Onaylandı','Reddedildi')),
  an TEXT NOT NULL, hazirlayan TEXT NOT NULL, onaylayan TEXT, an_karar TEXT, ret_nedeni TEXT,
  brut INTEGER NOT NULL, kesinti INTEGER NOT NULL, kesintiler TEXT NOT NULL,
  mahsup INTEGER NOT NULL, net INTEGER NOT NULL CHECK (net >= 0),
  CHECK (onaylayan IS NULL OR onaylayan <> hazirlayan));  -- dört göz ilkesi
CREATE TABLE IF NOT EXISTS odeme_teslimat (
  odeme_no TEXT NOT NULL REFERENCES odeme(no), teslimat_id TEXT NOT NULL REFERENCES teslimat(id),
  aktif INTEGER NOT NULL DEFAULT 1);
CREATE UNIQUE INDEX IF NOT EXISTS tek_aktif_odeme ON odeme_teslimat(teslimat_id) WHERE aktif = 1;  -- D-2
CREATE TABLE IF NOT EXISTS stok_cikis (
  id INTEGER PRIMARY KEY AUTOINCREMENT, sinif TEXT NOT NULL, kg REAL NOT NULL CHECK (kg > 0),
  aciklama TEXT, an TEXT NOT NULL, yapan TEXT);
CREATE TABLE IF NOT EXISTS denetim (
  id INTEGER PRIMARY KEY AUTOINCREMENT, an TEXT NOT NULL, kullanici TEXT, mesaj TEXT NOT NULL, ref TEXT);
CREATE TRIGGER IF NOT EXISTS denetim_silinemez BEFORE DELETE ON denetim
  WHEN (SELECT deger FROM sayac WHERE ad = '_sifirlaniyor') IS NULL
  BEGIN SELECT RAISE(ABORT, 'Denetim kaydı silinemez.'); END;
CREATE TRIGGER IF NOT EXISTS denetim_degismez BEFORE UPDATE ON denetim
  BEGIN SELECT RAISE(ABORT, 'Denetim kaydı değiştirilemez.'); END;
"""
TABLOLAR = ["odeme_teslimat", "odeme", "avans_talep", "avans_hareket", "stok_cikis", "denetim", "fiyat",
            "teslimat", "kullanici", "uretici", "ayar", "sayac"]
AN_ALANLARI = ("an_dolu", "an_bos", "an_kalite", "an_fiyat", "an", "kayit", "kilit_bitis", "an_karar")
TESLIMAT_ALANLARI = ["id", "uretici_id", "durum", "dolu", "bos", "cuval", "net", "nem", "citlak", "sinif",
                     "nem_dusum", "kg", "fiyat", "tutar", "kurallar", "an_dolu", "an_bos", "an_kalite",
                     "an_fiyat", "odeme_no", "ret_nedeni", "itiraz_notu", "teslim_eden", "elle_gerekce",
                     "yabanci", "yabanci_dusum", "fiyat_id", "iptal_nedeni"]
# Sürüm 2 → 3: eski veritabanı silinmeden yeni sütunlar eklenir (avans_talep tablosu SEMA ile kurulur).
GOC_2_3 = ["ALTER TABLE uretici ADD COLUMN cks TEXT"] + [
    f"ALTER TABLE teslimat ADD COLUMN {a} {tip}" for a, tip in
    (("teslim_eden", "TEXT"), ("elle_gerekce", "TEXT"), ("yabanci", "REAL"), ("yabanci_dusum", "REAL"),
     ("fiyat_id", "INTEGER"), ("iptal_nedeni", "TEXT"))]
# Sürüm 3 → 4: üretici ve kullanıcı pasife alınabilir (kayıt silinmeden).
GOC_3_4 = ["ALTER TABLE uretici ADD COLUMN aktif INTEGER NOT NULL DEFAULT 1",
           "ALTER TABLE kullanici ADD COLUMN aktif INTEGER NOT NULL DEFAULT 1"]


class EskiVeritabani(Exception):
    pass


def _yaz(v):
    if isinstance(v, datetime):
        return v.isoformat(timespec="seconds")
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, bool):
        return int(v)
    return v


def _oku(satir):
    d = dict(satir)
    for k in AN_ALANLARI:
        if d.get(k):
            d[k] = datetime.fromisoformat(d[k])
    for k in ("kurallar", "kesintiler", "icerik"):
        if isinstance(d.get(k), str):
            d[k] = json.loads(d[k])
    for k in ("mustahsil", "aktif"):
        if k in d:
            d[k] = bool(d[k])
    return d


class _Sonuc:
    """Kilit altında tamamen okunmuş sorgu sonucu (sqlite3 imlecinin kullandığımız kısmı)."""
    def __init__(self, imlec):
        self._satirlar = imlec.fetchall()
        self.lastrowid = imlec.lastrowid
        self.rowcount = imlec.rowcount

    def fetchone(self):
        return self._satirlar[0] if self._satirlar else None

    def fetchall(self):
        return self._satirlar

    def __iter__(self):
        return iter(self._satirlar)


class SqliteDepo(Depo):
    def __init__(self, yol=":memory:"):
        self.db = sqlite3.connect(yol, check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        surum = self.db.execute("PRAGMA user_version").fetchone()[0]
        tablo_var = self.db.execute("SELECT count(*) FROM sqlite_master WHERE name='teslimat'").fetchone()[0]
        if tablo_var and surum in (2, 3):
            for komut in (GOC_2_3 if surum == 2 else []) + GOC_3_4:
                self.db.execute(komut)
        elif tablo_var and surum != SURUM:
            raise EskiVeritabani(f"{yol} eski bir sürümün veritabanı. Silip sunucuyu yeniden başlatın.")
        self.db.executescript(SEMA)
        self.db.execute(f"PRAGMA user_version = {SURUM}")
        self._kilit = threading.RLock()
        self._derinlik = 0

    @contextmanager
    def islem(self):
        with self._kilit:
            if self._derinlik == 0:
                self.db.execute("BEGIN IMMEDIATE")
            self._derinlik += 1
            try:
                yield
            except BaseException:
                self._derinlik -= 1
                if self._derinlik == 0:
                    self.db.execute("ROLLBACK")
                raise
            self._derinlik -= 1
            if self._derinlik == 0:
                self.db.execute("COMMIT")

    def _q(self, sql, *p):
        # Bağlantı bütün iş parçacıklarınca paylaşılır: sonuç satırları da kilit
        # bırakılmadan okunur, yoksa araya giren başka bir sorgu imleci sıfırlar.
        with self._kilit:
            return _Sonuc(self.db.execute(sql, [_yaz(x) for x in p]))

    def sifirla(self):
        """Yalnızca test modunda çağrılır."""
        with self.islem():
            self._q("INSERT OR REPLACE INTO sayac(ad, deger) VALUES('_sifirlaniyor', 1)")
            for t in TABLOLAR:
                self._q(f"DELETE FROM {t}")
            self._q("DELETE FROM sqlite_sequence")

    def sonraki_no(self, ad):
        self._q("INSERT INTO sayac(ad, deger) VALUES(?, 1) ON CONFLICT(ad) DO UPDATE SET deger = deger + 1", ad)
        return self._q("SELECT deger FROM sayac WHERE ad = ?", ad).fetchone()[0]

    # --- ayar
    def ayar_ekle(self, an, degistiren, icerik):
        self._q("INSERT INTO ayar(an, degistiren, icerik) VALUES(?,?,?)", an, degistiren, icerik)

    def guncel_ayar(self):
        r = self._q("SELECT * FROM ayar ORDER BY id DESC LIMIT 1").fetchone()
        return _oku(r) if r else None

    def ayar_gecmisi(self):
        return [_oku(r) for r in self._q("SELECT * FROM ayar ORDER BY id DESC")]

    # --- kullanıcı
    def kullanici_ekle(self, k):
        self._q("INSERT INTO kullanici(kullanici_adi, ad, rol, tuz, ozet, uretici_id) VALUES(?,?,?,?,?,?)",
                k["kullanici_adi"], k["ad"], k["rol"], k["tuz"], k["ozet"], k.get("uretici_id"))

    def kullanici_getir(self, kullanici_adi):
        r = self._q("SELECT * FROM kullanici WHERE kullanici_adi = ?", kullanici_adi).fetchone()
        return _oku(r) if r else None

    def kullanici_deneme(self, kullanici_adi, hatali, kilit_bitis):
        self._q("UPDATE kullanici SET hatali = ?, kilit_bitis = ? WHERE kullanici_adi = ?",
                hatali, kilit_bitis, kullanici_adi)

    def personel(self):
        return [_oku(r) for r in self._q("SELECT kullanici_adi, ad, rol, aktif, hatali, kilit_bitis FROM kullanici "
                                         "WHERE rol <> 'uretici' ORDER BY rol, kullanici_adi")]

    def kullanici_guncelle(self, kullanici_adi, **alanlar):
        izinli = {"ad", "rol", "aktif", "tuz", "ozet", "hatali", "kilit_bitis"}
        assert set(alanlar) <= izinli
        if alanlar:
            kume = ", ".join(f"{a} = ?" for a in alanlar)
            self._q(f"UPDATE kullanici SET {kume} WHERE kullanici_adi = ?", *alanlar.values(), kullanici_adi)

    def kullanici_sil(self, kullanici_adi):
        self._q("DELETE FROM kullanici WHERE kullanici_adi = ?", kullanici_adi)

    def aktif_yonetici_sayisi(self):
        return self._q("SELECT count(*) FROM kullanici WHERE rol = 'yonetici' AND aktif = 1").fetchone()[0]

    # --- üretici
    def uretici_ekle(self, u):
        self._q("INSERT INTO uretici(id, ad, tc, iban, telefon, mustahsil, kayit, cks) VALUES(?,?,?,?,?,?,?,?)",
                u["id"], u["ad"], u["tc"], u["iban"], u["telefon"], u["mustahsil"], u["kayit"], u.get("cks"))

    def uretici_getir(self, uid):
        r = self._q("SELECT * FROM uretici WHERE id = ?", uid).fetchone()
        return _oku(r) if r else None

    def uretici_tc_var_mi(self, tc):
        return self._q("SELECT 1 FROM uretici WHERE tc = ?", tc).fetchone() is not None

    def uretici_guncelle(self, uid, **alanlar):
        izinli = {"ad", "iban", "telefon", "cks", "mustahsil", "aktif"}
        assert set(alanlar) <= izinli
        if alanlar:
            kume = ", ".join(f"{a} = ?" for a in alanlar)
            self._q(f"UPDATE uretici SET {kume} WHERE id = ?", *alanlar.values(), uid)

    def uretici_kayit_sayisi(self, uid):
        """Üreticiye bağlı para ve mal kayıtlarının sayısı; 0 ise kayıt silinebilir."""
        return sum(self._q(f"SELECT count(*) FROM {t} WHERE uretici_id = ?", uid).fetchone()[0]
                   for t in ("teslimat", "avans_hareket", "avans_talep", "odeme"))

    def uretici_sil(self, uid):
        self._q("DELETE FROM kullanici WHERE uretici_id = ?", uid)
        self._q("DELETE FROM uretici WHERE id = ?", uid)

    def ureticiler(self):
        return [_oku(r) for r in self._q("SELECT * FROM uretici ORDER BY id")]

    # --- teslimat
    def teslimat_ekle(self, t):
        alanlar = [k for k in TESLIMAT_ALANLARI if k in t]
        self._q(f"INSERT INTO teslimat({','.join(alanlar)}) VALUES({','.join('?' * len(alanlar))})",
                *[t[k] for k in alanlar])

    def teslimat_getir(self, tid):
        r = self._q("SELECT * FROM teslimat WHERE id = ?", tid).fetchone()
        return _oku(r) if r else None

    def teslimat_kaydet(self, t):
        alanlar = [k for k in TESLIMAT_ALANLARI if k != "id"]
        self._q(f"UPDATE teslimat SET {','.join(k + '=?' for k in alanlar)} WHERE id = ?",
                *[t.get(k) for k in alanlar], t["id"])

    def teslimatlar(self, uretici_id=None, durum=None):
        sql, p = "SELECT * FROM teslimat WHERE 1=1", []
        if uretici_id:
            sql += " AND uretici_id = ?"; p.append(uretici_id)
        if durum:
            durumlar = [durum] if isinstance(durum, str) else list(durum)
            sql += f" AND durum IN ({','.join('?' * len(durumlar))})"; p += durumlar
        return [_oku(r) for r in self._q(sql + " ORDER BY id", *p)]

    # --- fiyat
    def fiyat_ekle(self, f):
        cur = self._q("INSERT INTO fiyat(gun, an, giren, a, b, c) VALUES(?,?,?,?,?,?)",
                      f["gun"], f["an"], f["giren"], f["A"], f["B"], f["C"])
        return {**f, "id": cur.lastrowid}

    def _fiyat(self, r):
        d = _oku(r)
        return {"id": d["id"], "gun": d["gun"], "an": d["an"], "giren": d["giren"], "A": d["a"], "B": d["b"], "C": d["c"]}

    def fiyat_getir(self, fid):
        r = self._q("SELECT * FROM fiyat WHERE id = ?", fid).fetchone()
        return self._fiyat(r) if r else None

    def fiyat_guncelle(self, fid, a, b, c):
        self._q("UPDATE fiyat SET a = ?, b = ?, c = ? WHERE id = ?", a, b, c, fid)

    def fiyatlar(self, limit=60):
        return [self._fiyat(r) for r in self._q("SELECT * FROM fiyat ORDER BY an DESC, id DESC LIMIT ?", limit)]

    def gunun_fiyatlari(self, gun):
        return [self._fiyat(r) for r in self._q("SELECT * FROM fiyat WHERE gun = ? ORDER BY an, id", gun)]

    def son_fiyat(self):
        r = self._q("SELECT * FROM fiyat ORDER BY an DESC, id DESC LIMIT 1").fetchone()
        return self._fiyat(r) if r else None

    # --- avans
    def avans_ekle(self, uretici_id, tutar, an, aciklama, yapan=None):
        self._q("INSERT INTO avans_hareket(uretici_id, tutar, an, aciklama, yapan) VALUES(?,?,?,?,?)",
                uretici_id, tutar, an, aciklama, yapan)

    def acik_avans(self, uretici_id):
        return self._q("SELECT COALESCE(SUM(tutar), 0) FROM avans_hareket WHERE uretici_id = ?",
                       uretici_id).fetchone()[0]

    def avans_talep_ekle(self, t):
        cur = self._q("INSERT INTO avans_talep(uretici_id, tutar, an, talep_eden, durum) VALUES(?,?,?,?,'Bekliyor')",
                      t["uretici_id"], t["tutar"], t["an"], t["talep_eden"])
        return self.avans_talep_getir(cur.lastrowid)

    def avans_talep_getir(self, tid):
        r = self._q("SELECT * FROM avans_talep WHERE id = ?", tid).fetchone()
        return _oku(r) if r else None

    def avans_talep_karar(self, t):
        self._q("UPDATE avans_talep SET durum = ?, onaylayan = ?, an_karar = ?, ret_nedeni = ? WHERE id = ?",
                t["durum"], t["onaylayan"], t["an_karar"], t.get("ret_nedeni"), t["id"])

    def avans_talepleri(self, uretici_id=None, durum=None):
        sql, p = "SELECT * FROM avans_talep WHERE 1=1", []
        if uretici_id:
            sql += " AND uretici_id = ?"; p.append(uretici_id)
        if durum:
            sql += " AND durum = ?"; p.append(durum)
        return [_oku(r) for r in self._q(sql + " ORDER BY id DESC", *p)]

    def bekleyen_avans(self, uretici_id):
        return self._q("SELECT COALESCE(SUM(tutar), 0) FROM avans_talep WHERE uretici_id = ? AND durum = 'Bekliyor'",
                       uretici_id).fetchone()[0]

    def avans_hareketleri(self, uretici_id=None):
        sql, p = "SELECT * FROM avans_hareket", []
        if uretici_id:
            sql += " WHERE uretici_id = ?"; p.append(uretici_id)
        return [_oku(r) for r in self._q(sql + " ORDER BY id", *p)]

    # --- ödeme
    def odeme_ekle(self, o):
        self._q("INSERT INTO odeme(no, uretici_id, durum, an, hazirlayan, brut, kesinti, kesintiler, mahsup, net) "
                "VALUES(?,?,?,?,?,?,?,?,?,?)", o["no"], o["uid"], o["durum"], o["an"], o["hazirlayan"],
                o["brut"], o["kesinti"], o["kesintiler"], o["mahsup"], o["net"])
        for tid in o["teslimatlar"]:
            self._q("INSERT INTO odeme_teslimat(odeme_no, teslimat_id) VALUES(?,?)", o["no"], tid)

    def odeme_karar(self, o):
        self._q("UPDATE odeme SET durum=?, onaylayan=?, an_karar=?, ret_nedeni=?, kesinti=?, kesintiler=?, mahsup=?, net=? "
                "WHERE no=?", o["durum"], o.get("onaylayan"), o.get("an_karar"), o.get("ret_nedeni"),
                o["kesinti"], o["kesintiler"], o["mahsup"], o["net"], o["no"])
        if o["durum"] == "Reddedildi":
            self._q("UPDATE odeme_teslimat SET aktif = 0 WHERE odeme_no = ?", o["no"])

    def _odeme(self, r):
        o = _oku(r)
        o["uid"] = o.pop("uretici_id")
        o["teslimatlar"] = [x[0] for x in self._q(
            "SELECT teslimat_id FROM odeme_teslimat WHERE odeme_no = ? ORDER BY teslimat_id", o["no"])]
        return o

    def odeme_getir(self, no):
        r = self._q("SELECT * FROM odeme WHERE no = ?", no).fetchone()
        return self._odeme(r) if r else None

    def odemeler(self, uretici_id=None, durum=None):
        sql, p = "SELECT * FROM odeme WHERE 1=1", []
        if uretici_id:
            sql += " AND uretici_id = ?"; p.append(uretici_id)
        if durum:
            sql += " AND durum = ?"; p.append(durum)
        return [self._odeme(r) for r in self._q(sql + " ORDER BY no", *p).fetchall()]

    # --- stok
    def stok_cikis_ekle(self, c):
        self._q("INSERT INTO stok_cikis(sinif, kg, aciklama, an, yapan) VALUES(?,?,?,?,?)",
                c["sinif"], c["kg"], c["aciklama"], c["an"], c.get("yapan"))

    def stok_cikislar(self):
        return [_oku(r) for r in self._q("SELECT * FROM stok_cikis ORDER BY id")]

    # --- denetim (D-8: yalnızca ekleme; tetikleyiciler güncelleme ve silmeyi engeller)
    def denetim_ekle(self, an, mesaj, ref, kullanici=None):
        self._q("INSERT INTO denetim(an, kullanici, mesaj, ref) VALUES(?,?,?,?)", an, kullanici, mesaj, ref)

    def denetim(self, ref=None, limit=200):
        if ref:
            rows = self._q("SELECT an, kullanici, mesaj, ref FROM denetim WHERE ref = ? ORDER BY id", ref)
        else:
            rows = self._q("SELECT an, kullanici, mesaj, ref FROM denetim ORDER BY id DESC LIMIT ?", limit)
        return [_oku(r) for r in rows]
