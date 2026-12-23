"""Uygulama servisi: her kullanım senaryosunu çekirdek kurallar ve portlarla yürütür.

- Her komut ilk argüman olarak işlemi yapan kullanıcıyı (`kim`) alır ve önce
  yetkisini kontrol eder (kimlik.YETKI).
- Her komut tek bir veritabanı işlemidir (KS-3): ya hepsi yazılır ya hiçbiri.
- Her yazma, yapan kişinin adıyla denetim günlüğüne eklenir (D-8).
"""
import copy
from datetime import date, datetime, time, timedelta

from ..ayarlar import GUVENLIK, VARSAYILAN
from ..cekirdek import durum as D
from ..cekirdek import fiyat as F
from ..cekirdek import hesap, kalite, kimlik, odeme, stok_rapor, tartim, uretici
from ..cekirdek.kimlik import yetki_kontrol
from ..cekirdek.temel import Bulunamadi, KuralHatasi, r1, sayi, tl


class AlimServisi:
    def __init__(self, depo, saat, banka, guvenlik=GUVENLIK):
        self.depo, self.saat, self.banka, self.guvenlik = depo, saat, banka, guvenlik

    # --- yardımcılar ---------------------------------------------------------
    def _kaydet(self, kim, mesaj, ref=None):
        self.depo.denetim_ekle(self.saat.simdi(), mesaj, ref, kim["ad"] if kim else "Sistem")

    def _uretici(self, uid):
        u = self.depo.uretici_getir(uid)
        if not u:
            raise Bulunamadi("Önce üretici kaydı yapılmalı." if uid else "Üretici belirtilmedi.")
        return u

    def _teslimat(self, tid):
        t = self.depo.teslimat_getir(tid)
        if not t:
            raise Bulunamadi(f"{tid} numaralı teslimat bulunamadı.")
        return t

    @staticmethod
    def _gerekce(metin, ne):
        g = " ".join(str(metin or "").split())
        if len(g) < 5:
            raise KuralHatasi(f"{ne} için en az 5 karakterlik bir gerekçe yazın.")
        return g

    def _guncel_kesintiler(self):
        return self.ayar()["kesintiler"]

    def _okuma(self, kim, uretici_id=None):
        """Personel her şeyi okur; üretici yalnızca kendi kaydını."""
        if kim and kim["rol"] == "uretici":
            if uretici_id is not None and uretici_id != kim["uretici_id"]:
                raise kimlik.YetkiHatasi("Yalnızca kendi kayıtlarınızı görebilirsiniz.")
            return
        yetki_kontrol(kim, "personel_okur")

    # --- ayarlar ---------------------------------------------------------------
    def ayar(self):
        a = self.depo.guncel_ayar()
        return a["icerik"] if a else copy.deepcopy(VARSAYILAN)

    def ayar_degistir(self, kim, degisiklik):
        """Yönetici oranları değiştirir. Yalnızca bundan sonra tartılan fıstığa uygulanır."""
        yetki_kontrol(kim, "ayar")
        yeni = self.ayar()
        sayisal = {"nem_esik": (0, 100), "nem_red": (0, 100), "dara_cuval": (0, 10),
                   "avans_oran": (0, 100), "kantar_azami_kg": (1, 200000)}
        for k, (alt, ust) in sayisal.items():
            if k in degisiklik:
                v = degisiklik[k]
                if not isinstance(v, (int, float)) or isinstance(v, bool) or not alt <= v <= ust:
                    raise KuralHatasi(f"{k} {alt}–{ust} arasında olmalı.")
                yeni[k] = v
        for kalem in degisiklik.get("kesintiler", []):
            hedef = next((k for k in yeni["kesintiler"] if k["ad"] == kalem.get("ad")), None)
            v = kalem.get("oran")
            if not hedef or not isinstance(v, (int, float)) or not 0 <= v <= 50:
                raise KuralHatasi("Kesinti oranı 0–50 arasında olmalı ve bilinen bir kaleme ait olmalı.")
            hedef["oran"] = v
        for s in degisiklik.get("siniflar", []):
            hedef = next((x for x in yeni["siniflar"] if x["ad"] == s.get("ad")), None)
            if not hedef or hedef["ad"] == "C" or not isinstance(s.get("citlak_min"), (int, float)):
                raise KuralHatasi("Yalnızca A ve B sınıflarının eşiği değiştirilebilir.")
            hedef["citlak_min"] = s["citlak_min"]
        a, b = yeni["siniflar"][0]["citlak_min"], yeni["siniflar"][1]["citlak_min"]
        if not 100 >= a > b > 0:
            raise KuralHatasi("Eşikler 100 ≥ A > B > 0 olmalı.")
        if yeni["nem_red"] <= yeni["nem_esik"]:
            raise KuralHatasi("Ret nemi, düşüm eşiğinden büyük olmalı.")
        with self.depo.islem():
            self.depo.ayar_ekle(self.saat.simdi(), kim["ad"], yeni)
            self._kaydet(kim, "Kurallar değiştirildi; yalnızca bundan sonraki tartımlara uygulanır")
        return yeni

    def ayar_gecmisi(self, kim):
        yetki_kontrol(kim, "personel_okur")
        return self.depo.ayar_gecmisi()

    # --- kimlik ------------------------------------------------------------------
    def kullanici_olustur(self, kullanici_adi, ad, rol, parola, uretici_id=None, kim=None):
        if rol not in kimlik.ROLLER:
            raise KuralHatasi("Bilinmeyen rol.")
        if kim is not None:
            yetki_kontrol(kim, "ayar")
        tuz, ozet = kimlik.yeni_ozet(parola, self.guvenlik["pbkdf2_tur"])
        with self.depo.islem():
            if self.depo.kullanici_getir(kullanici_adi):
                raise KuralHatasi("Bu kullanıcı adı alınmış.")
            self.depo.kullanici_ekle({"kullanici_adi": kullanici_adi, "ad": ad, "rol": rol,
                                      "tuz": tuz, "ozet": ozet, "uretici_id": uretici_id})

    def giris(self, kullanici_adi, parola):
        """Başarılıysa kullanıcıyı döner. 5 hatalı denemede hesap 5 dakika kilitlenir.
        Hatalı deneme sayacı, hata fırlatılmadan ÖNCE kaydedilir (yoksa işlem geri alınır)."""
        simdi = self.saat.simdi()
        hata = None
        with self.depo.islem():
            k = self.depo.kullanici_getir((kullanici_adi or "").strip())
            if not k:
                hata = "Kullanıcı adı ya da parola yanlış."
            elif not k.get("aktif", True) and kimlik.parola_dogru_mu(parola, k["tuz"], k["ozet"], self.guvenlik["pbkdf2_tur"]):
                hata = "Bu hesap kapatıldı. Yöneticiye başvurun."
            elif not k.get("aktif", True):
                hata = "Kullanıcı adı ya da parola yanlış."
            elif kimlik.kilitli_mi(k, simdi):
                dk = max(1, int((k["kilit_bitis"] - simdi).total_seconds() // 60) + 1)
                hata = f"Çok sayıda hatalı deneme. Hesap {dk} dakika daha kilitli."
            elif not kimlik.parola_dogru_mu(parola, k["tuz"], k["ozet"], self.guvenlik["pbkdf2_tur"]):
                hatali, kilit = kimlik.hatali_deneme(k, simdi, self.guvenlik)
                self.depo.kullanici_deneme(k["kullanici_adi"], hatali, kilit)
                if kilit:
                    self.depo.denetim_ekle(simdi, f"{k['kullanici_adi']} hesabı hatalı denemeler yüzünden kilitlendi", None, "Sistem")
                    hata = f"Çok sayıda hatalı deneme. Hesap {self.guvenlik['kilit_dakika']} dakika kilitlendi."
                else:
                    kalan = self.guvenlik["kilit_deneme"] - hatali
                    hata = f"Kullanıcı adı ya da parola yanlış. Kilitlenmeden önce {kalan} deneme hakkı kaldı."
            else:
                self.depo.kullanici_deneme(k["kullanici_adi"], 0, None)
        if hata:
            raise kimlik.GirisHatasi(hata)
        return {"kullanici_adi": k["kullanici_adi"], "ad": k["ad"], "rol": k["rol"], "uretici_id": k["uretici_id"]}

    # --- M1 Üretici ---------------------------------------------------------------
    def uretici_kaydet(self, kim, ad, tc, iban, telefon="", mustahsil=True, parola=None, cks=""):
        yetki_kontrol(kim, "uretici_kaydet")
        u, ilk = self._uretici_ekle(ad, tc, iban, telefon, mustahsil, parola or kimlik.yeni_parola(),
                                    kim["ad"], "kaydedildi", "Bu kimlik numarası zaten kayıtlı.", cks)
        return {**u, "ilkParola": ilk}

    KENDI_KAYIT_ETIKETI = "kendi kaydını yaptı"
    KENDI_KAYIT_SINIRI = (10, 10)  # en çok 10 kayıt / 10 dakika (bütün sunucu için)

    def kendi_kaydi(self, ad, tc, iban, telefon="", mustahsil=True, parola="", cks=""):
        """Üretici kendini kaydeder (oturum gerekmez). Parolayı kendisi seçer.
        Kimliği ilk teslimatta kantarda görülür; personel ekranlarında işaretli görünür (B-52)."""
        simdi = self.saat.simdi()
        adet, dakika = self.KENDI_KAYIT_SINIRI
        self._kendi_kayitlar = [a for a in getattr(self, "_kendi_kayitlar", []) if a > simdi - timedelta(minutes=dakika)]
        if len(self._kendi_kayitlar) >= adet:
            raise KuralHatasi("Şu an çok fazla kayıt deneniyor. Birkaç dakika sonra yeniden deneyin.")
        hata = kimlik.parola_hatasi(parola, str(tc or ""))
        if hata:
            uretici.uretici_dogrula(ad, tc, iban, telefon)  # önce bilgi hataları söylensin
            raise KuralHatasi(hata)
        u, _ = self._uretici_ekle(ad, tc, iban, telefon, mustahsil, parola, f"{uretici.ad_temizle(ad)} (kendi kaydı)",
                                  f"{self.KENDI_KAYIT_ETIKETI}; kimliği ilk teslimatta kantarda görülmeli",
                                  "Bu kimlik numarasıyla zaten bir üretici kaydı var. Üretici numaranızla giriş "
                                  "yapın; numaranızı bilmiyorsanız kantara başvurun.", cks)
        self._kendi_kayitlar.append(simdi)
        return u

    def _uretici_ekle(self, ad, tc, iban, telefon, mustahsil, parola, kim_ad, mesaj, tekrar_hatasi, cks=""):
        ad, tc, iban, telefon = uretici.uretici_dogrula(ad, tc, iban, telefon)
        hata = uretici.cks_hatasi(cks)
        if hata:
            raise KuralHatasi(hata)
        if not isinstance(mustahsil, bool):
            raise KuralHatasi("Müstahsil bilgisi evet ya da hayır olmalı.")
        with self.depo.islem():
            if self.depo.uretici_tc_var_mi(tc):
                raise KuralHatasi(tekrar_hatasi)
            uid = f"U-{self.depo.sonraki_no('uretici'):03d}"
            u = {"id": uid, "ad": ad, "tc": tc, "iban": iban, "telefon": telefon or "",
                 "mustahsil": mustahsil, "kayit": self.saat.simdi(), "cks": str(cks or "").strip() or None}
            self.depo.uretici_ekle(u)
            self.kullanici_olustur(uid, ad, "uretici", parola, uretici_id=uid)
            self.depo.denetim_ekle(self.saat.simdi(), f"{uid} · {ad} {mesaj}", uid, kim_ad)
            return u, parola

    def kendi_kaydi_mi(self, uid):
        return any(self.KENDI_KAYIT_ETIKETI in d["mesaj"] for d in self.depo.denetim(ref=uid, limit=5))

    def kimlik_kontrol(self, kim, tc):
        """Kayıt formu için: T.C. no başka bir üreticide kayıtlı mı? Yalnızca kayıt yapabilen
        roller sorabilir; numara yanıtta geri gönderilmez."""
        yetki_kontrol(kim, "uretici_kaydet")
        tc = str(tc or "")
        if not uretici.tc_gecerli(tc):
            return {"gecerli": False, "kayitli": None}
        u = next((u for u in self.depo.ureticiler() if u["tc"] == tc), None)
        return {"gecerli": True, "kayitli": {"id": u["id"], "ad": u["ad"]} if u else None}

    def ureticiler(self, kim):
        yetki_kontrol(kim, "personel_okur")
        return [{**u, "kendi_kaydi": self.kendi_kaydi_mi(u["id"])} for u in self.depo.ureticiler()]

    def uretici(self, kim, uid):
        self._okuma(kim, uid)
        return {**self._uretici(uid), "kendi_kaydi": self.kendi_kaydi_mi(uid)}

    # --- Üretici kaydını düzeltme, pasife alma, silme (B-42) ---------------------
    def uretici_guncelle(self, kim, uid, degisiklik, gerekce="", kimlik_goruldu=False):
        """Telefon ve ÇKS'yi kantarcı, muhasebe ve yönetici düzeltir. Ad, IBAN ve müstahsil
        bilgisini yalnızca yönetici, gerekçe yazarak değiştirir; IBAN için kimlik görülmüş olmalı
        ve onay bekleyen ödeme bulunmamalı (para yanlış hesaba gitmesin)."""
        yetki_kontrol(kim, "uretici_duzenle")
        d = {a: v for a, v in (degisiklik or {}).items() if v is not None}
        bilinmeyen = set(d) - {"ad", "iban", "telefon", "cks", "mustahsil"}
        if bilinmeyen:
            raise KuralHatasi("Değiştirilemeyen alan: " + ", ".join(sorted(bilinmeyen)))
        with self.depo.islem():
            u = self._uretici(uid)
            yeni = {}
            if "ad" in d and uretici.ad_temizle(d["ad"]) != u["ad"]:
                yeni["ad"] = d["ad"]
            if "iban" in d and uretici.iban_temizle(d["iban"]) != u["iban"]:
                yeni["iban"] = d["iban"]
            if "telefon" in d and uretici.telefon_temizle(d["telefon"]) != (u["telefon"] or ""):
                yeni["telefon"] = d["telefon"]
            if "cks" in d and (str(d["cks"]).strip() or None) != u.get("cks"):
                yeni["cks"] = d["cks"]
            if "mustahsil" in d:
                if not isinstance(d["mustahsil"], bool):
                    raise KuralHatasi("Müstahsil bilgisi evet ya da hayır olmalı.")
                if d["mustahsil"] != u["mustahsil"]:
                    yeni["mustahsil"] = d["mustahsil"]
            if not yeni:
                raise KuralHatasi("Değişen bir bilgi yok.")
            onemli = {"ad", "iban", "mustahsil"} & set(yeni)
            g = None
            if onemli:
                yetki_kontrol(kim, "uretici_yonet")
                g = self._gerekce(gerekce, "Ad, IBAN ya da müstahsil değişikliği")
            if "iban" in yeni:
                if kimlik_goruldu is not True:
                    raise KuralHatasi("IBAN değişikliği için üreticinin kimliği görülmüş olmalı.")
                if self.depo.odemeler(uid, "Hazırlandı"):
                    raise KuralHatasi("Onay bekleyen bir ödeme var. IBAN, ödeme sonuçlandıktan sonra değiştirilebilir.")
            ad, _, iban, tel = uretici.uretici_dogrula(yeni.get("ad", u["ad"]), u["tc"],
                                                       yeni.get("iban", u["iban"]), yeni.get("telefon", u["telefon"] or ""))
            if "cks" in yeni:
                h = uretici.cks_hatasi(yeni["cks"])
                if h:
                    raise KuralHatasi(h)
            alanlar = {}
            if "ad" in yeni: alanlar["ad"] = ad
            if "iban" in yeni: alanlar["iban"] = iban
            if "telefon" in yeni: alanlar["telefon"] = tel or ""
            if "cks" in yeni: alanlar["cks"] = str(yeni["cks"]).strip() or None
            if "mustahsil" in yeni: alanlar["mustahsil"] = yeni["mustahsil"]
            self.depo.uretici_guncelle(uid, **alanlar)
            if "ad" in alanlar:
                self.depo.kullanici_guncelle(uid, ad=ad)
            gizle = lambda i: f"{i[:4]}…{i[-4:]}"
            parcalar = []
            for a, v in alanlar.items():
                eski = u.get(a)
                if a == "iban":
                    parcalar.append(f"IBAN {gizle(eski)} → {gizle(v)} (kimlik görüldü)")
                elif a == "mustahsil":
                    parcalar.append(f"müstahsil {'evet' if eski else 'hayır'} → {'evet' if v else 'hayır'}")
                else:
                    parcalar.append(f"{ {'ad': 'ad', 'telefon': 'telefon', 'cks': 'ÇKS'}[a]} {eski or '—'} → {v or '—'}")
            self._kaydet(kim, f"{uid} bilgileri değişti: " + "; ".join(parcalar) + (f" · gerekçe: {g}" if g else ""), uid)
            return self.depo.uretici_getir(uid)

    def uretici_aktiflik(self, kim, uid, aktif, gerekce=""):
        """Pasif üreticiye yeni tartım ve avans yapılmaz; açık işleri sürer, kayıtları kalır."""
        yetki_kontrol(kim, "uretici_yonet")
        if not isinstance(aktif, bool):
            raise KuralHatasi("Durum etkin ya da pasif olmalı.")
        with self.depo.islem():
            u = self._uretici(uid)
            if u.get("aktif", True) == aktif:
                raise KuralHatasi(f"{uid} zaten {'etkin' if aktif else 'pasif'}.")
            g = self._gerekce(gerekce, "Pasife alma") if not aktif else (" ".join(str(gerekce or "").split()) or None)
            self.depo.uretici_guncelle(uid, aktif=aktif)
            self._kaydet(kim, f"{uid} · {u['ad']} " + ("yeniden etkinleştirildi" if aktif else "pasife alındı")
                         + (f" · gerekçe: {g}" if g else ""), uid)
            return self.depo.uretici_getir(uid)

    def uretici_sil(self, kim, uid, gerekce=""):
        """Yalnızca hiç teslimatı, avansı ve ödemesi olmayan (yanlış açılmış) kayıt silinir.
        Kaydı olan üretici silinmez, pasife alınır: para kayıtları yasal olarak saklanır."""
        yetki_kontrol(kim, "uretici_yonet")
        with self.depo.islem():
            u = self._uretici(uid)
            g = self._gerekce(gerekce, "Silme")
            if self.depo.uretici_kayit_sayisi(uid):
                raise KuralHatasi(f"{uid} adına teslimat, avans ya da ödeme kaydı var; silinemez. Pasife alabilirsiniz.")
            self.depo.uretici_sil(uid)
            self._kaydet(kim, f"{uid} · {u['ad']} kaydı silindi (hiç işlemi yoktu) · gerekçe: {g}", uid)
            return {"silindi": uid}

    # --- Personel yönetimi -------------------------------------------------------
    def _hesap(self, ka):
        k = self.depo.kullanici_getir(ka)
        if not k:
            raise Bulunamadi(f"{ka} adında bir kullanıcı yok.")
        return k

    def oturum_kullanicisi(self, kim):
        """Her istekte çağrılır: kapatılan ya da rolü değişen hesap hemen etkilenir."""
        k = kim and self.depo.kullanici_getir(kim["kullanici_adi"])
        if not k or not k.get("aktif", True):
            return None
        return {"kullanici_adi": k["kullanici_adi"], "ad": k["ad"], "rol": k["rol"], "uretici_id": k["uretici_id"]}

    def personel_listesi(self, kim):
        yetki_kontrol(kim, "personel_yonet")
        simdi = self.saat.simdi()
        return [{**k, "kilitli": kimlik.kilitli_mi(k, simdi)} for k in self.depo.personel()]

    def personel_ekle(self, kim, kullanici_adi, ad, rol, parola):
        yetki_kontrol(kim, "personel_yonet")
        ka = str(kullanici_adi or "").strip()
        h = kimlik.kullanici_adi_hatasi(ka)
        if h:
            raise KuralHatasi(h)
        if rol not in kimlik.PERSONEL:
            raise KuralHatasi("Rol kantarcı, eksper, muhasebe ya da yönetici olmalı.")
        ad = uretici.ad_temizle(ad)
        if uretici.ad_hatasi(ad):
            raise KuralHatasi(uretici.ad_hatasi(ad))
        h = kimlik.parola_hatasi(parola)
        if h:
            raise KuralHatasi(h)
        with self.depo.islem():
            self.kullanici_olustur(ka, ad, rol, parola)
            self._kaydet(kim, f"Personel eklendi: {ka} · {ad} · {kimlik.ROLLER[rol]}", ka)
        return self._hesap(ka)

    def ilk_yonetici(self, kullanici_adi, ad, parola):
        """Kurulum: hiç etkin yönetici yokken komut satırından ilk yönetici hesabını açar.
        Sonraki bütün personel, bu yöneticinin Personel ekranından eklenir."""
        if self.depo.aktif_yonetici_sayisi() > 0:
            raise KuralHatasi("Zaten etkin bir yönetici var; yeni personeli Personel ekranından ekleyin.")
        ka = str(kullanici_adi or "").strip()
        h = kimlik.kullanici_adi_hatasi(ka)
        if h:
            raise KuralHatasi(h)
        ad = uretici.ad_temizle(ad)
        if uretici.ad_hatasi(ad):
            raise KuralHatasi(uretici.ad_hatasi(ad))
        h = kimlik.parola_hatasi(parola)
        if h:
            raise KuralHatasi(h)
        with self.depo.islem():
            self.kullanici_olustur(ka, ad, "yonetici", parola)
            self._kaydet(None, f"İlk kurulum: yönetici hesabı açıldı: {ka} · {ad}", ka)
        return self._hesap(ka)

    def _son_yonetici_mi(self, k):
        return k["rol"] == "yonetici" and k.get("aktif", True) and self.depo.aktif_yonetici_sayisi() <= 1

    def personel_guncelle(self, kim, ka, ad=None, rol=None, aktif=None):
        yetki_kontrol(kim, "personel_yonet")
        with self.depo.islem():
            k = self._hesap(ka)
            if k["rol"] == "uretici":
                raise KuralHatasi("Üretici hesabı Üreticiler sayfasından yönetilir.")
            alanlar, parca = {}, []
            if ad is not None and uretici.ad_temizle(ad) != k["ad"]:
                ad = uretici.ad_temizle(ad)
                if uretici.ad_hatasi(ad):
                    raise KuralHatasi(uretici.ad_hatasi(ad))
                alanlar["ad"] = ad; parca.append(f"ad {k['ad']} → {ad}")
            if rol is not None and rol != k["rol"]:
                if rol not in kimlik.PERSONEL:
                    raise KuralHatasi("Rol kantarcı, eksper, muhasebe ya da yönetici olmalı.")
                if ka == kim["kullanici_adi"]:
                    raise KuralHatasi("Kendi rolünüzü değiştiremezsiniz.")
                if self._son_yonetici_mi(k):
                    raise KuralHatasi("Son etkin yöneticinin rolü değiştirilemez.")
                alanlar["rol"] = rol; parca.append(f"rol {kimlik.ROLLER[k['rol']]} → {kimlik.ROLLER[rol]}")
            if aktif is not None and aktif != k.get("aktif", True):
                if not isinstance(aktif, bool):
                    raise KuralHatasi("Durum etkin ya da pasif olmalı.")
                if not aktif and ka == kim["kullanici_adi"]:
                    raise KuralHatasi("Kendi hesabınızı kapatamazsınız.")
                if not aktif and self._son_yonetici_mi(k):
                    raise KuralHatasi("Son etkin yönetici kapatılamaz.")
                alanlar["aktif"] = aktif; parca.append("hesap açıldı" if aktif else "hesap kapatıldı")
            if not alanlar:
                raise KuralHatasi("Değişen bir bilgi yok.")
            self.depo.kullanici_guncelle(ka, **alanlar)
            self._kaydet(kim, f"Personel {ka}: " + "; ".join(parca), ka)
        return self._hesap(ka)

    def parola_sifirla(self, kim, ka, yeni=None):
        """Yönetici personelin ya da üreticinin parolasını sıfırlar; kilit de açılır.
        Yeni parola verilmezse üretilir ve yalnızca bu yanıtta bir kez gösterilir."""
        yetki_kontrol(kim, "personel_yonet")
        if ka == kim["kullanici_adi"]:
            raise KuralHatasi("Kendi parolanızı Parolamı değiştir bölümünden değiştirin.")
        yeni = yeni or kimlik.yeni_parola()
        h = kimlik.parola_hatasi(yeni)
        if h:
            raise KuralHatasi(h)
        with self.depo.islem():
            k = self._hesap(ka)
            tuz, ozet = kimlik.yeni_ozet(yeni, self.guvenlik["pbkdf2_tur"])
            self.depo.kullanici_guncelle(ka, tuz=tuz, ozet=ozet, hatali=0, kilit_bitis=None)
            self._kaydet(kim, f"{ka} · {k['ad']} parolası sıfırlandı", k["uretici_id"] or ka)
        return {"kullaniciAdi": ka, "yeniParola": yeni}

    def kilit_ac(self, kim, ka):
        yetki_kontrol(kim, "personel_yonet")
        with self.depo.islem():
            k = self._hesap(ka)
            self.depo.kullanici_guncelle(ka, hatali=0, kilit_bitis=None)
            self._kaydet(kim, f"{ka} · {k['ad']} hesap kilidi açıldı", k["uretici_id"] or ka)
        return {"kullaniciAdi": ka}

    def parola_degistir(self, kim, eski, yeni):
        if not kim:
            raise kimlik.YetkiHatasi("Bu işlem için giriş yapmalısınız.")
        k = self._hesap(kim["kullanici_adi"])
        if not kimlik.parola_dogru_mu(eski or "", k["tuz"], k["ozet"], self.guvenlik["pbkdf2_tur"]):
            raise KuralHatasi("Şu anki parolanız yanlış.")
        if yeni == eski:
            raise KuralHatasi("Yeni parola eskisiyle aynı olamaz.")
        h = kimlik.parola_hatasi(yeni, (self.depo.uretici_getir(k["uretici_id"]) or {}).get("tc", "") if k["uretici_id"] else "")
        if h:
            raise KuralHatasi(h)
        with self.depo.islem():
            tuz, ozet = kimlik.yeni_ozet(yeni, self.guvenlik["pbkdf2_tur"])
            self.depo.kullanici_guncelle(k["kullanici_adi"], tuz=tuz, ozet=ozet)
            self._kaydet(kim, f"{k['kullanici_adi']} kendi parolasını değiştirdi", k["uretici_id"] or k["kullanici_adi"])
        return {"tamam": True}

    # --- M2 Tartım ---------------------------------------------------------------
    def _elle(self, gerekce):
        return self._gerekce(gerekce, "Elle girilen ağırlık") if str(gerekce or "").strip() else None

    def _aktif_uretici(self, uid):
        u = self._uretici(uid)
        if not u.get("aktif", True):
            raise KuralHatasi(f"{uid} · {u['ad']} pasif. Yeni tartım ve avans için önce yönetici kaydı yeniden açmalı.")
        return u

    def tartim_baslat(self, kim, uid, dolu_kg, teslim_eden="", elle_gerekce=""):
        yetki_kontrol(kim, "tartim")
        kurallar = self.ayar()
        dolu = tartim.dolu_dogrula(dolu_kg, kurallar)
        teslim_eden = uretici.ad_temizle(teslim_eden) or None
        if teslim_eden and uretici.ad_hatasi(teslim_eden):
            raise KuralHatasi("Teslim eden kişi: " + uretici.ad_hatasi(teslim_eden))
        elle = self._elle(elle_gerekce)
        with self.depo.islem():
            u = self._aktif_uretici(uid)
            tid = f"T-{self.depo.sonraki_no('teslimat'):04d}"
            self.depo.teslimat_ekle({"id": tid, "uretici_id": u["id"], "durum": D.TARTILIYOR, "dolu": dolu,
                                     "kurallar": kurallar, "an_dolu": self.saat.simdi(), "teslim_eden": teslim_eden,
                                     "elle_gerekce": f"Dolu tartım: {elle}" if elle else None})
            self._kaydet(kim, f"{tid} · dolu tartım {sayi(dolu)} kg · {u['ad']}"
                         + (f" · teslim eden {teslim_eden}" if teslim_eden else "")
                         + (f" · ELLE GİRİLDİ: {elle}" if elle else ""), tid)
            return self.depo.teslimat_getir(tid)

    def tartim_tamamla(self, kim, tid, bos_kg, cuval, elle_gerekce=""):
        yetki_kontrol(kim, "tartim")
        elle = self._elle(elle_gerekce)
        with self.depo.islem():
            t = self._teslimat(tid)
            D.gecis_kontrol(t, "bos_tartim")
            bos, net = tartim.net_hesapla(t["dolu"], bos_kg, cuval, t["kurallar"])
            t.update(bos=bos, cuval=cuval, net=net, durum=D.TARTILDI, an_bos=self.saat.simdi())
            if elle:
                t["elle_gerekce"] = " · ".join(x for x in (t.get("elle_gerekce"), f"Boş tartım: {elle}") if x)
            self.depo.teslimat_kaydet(t)
            self._kaydet(kim, f"{tid} · Tartıldı · {cuval} çuval · net {sayi(net)} kg"
                         + (f" · ELLE GİRİLDİ: {elle}" if elle else ""), tid)
            return t

    # --- M3 + M4 -------------------------------------------------------------------
    def _fiyatla(self, t, f, an):
        t["fiyat_id"] = f["id"]
        t["fiyat"] = f[t["sinif"]]
        t["tutar"] = F.tutar(t["kg"], t["fiyat"])
        t["an_fiyat"] = an
        t["durum"] = D.FIYATLANDI

    def _gun_fiyati(self, t):
        """Tartım anındaki fiyat; yoksa aynı gün sonra girilen ilk fiyat (B-35)."""
        an = F.fiyatlama_ani(t)
        return F.teslimat_fiyati(self.depo.gunun_fiyatlari(an.date()), an)

    def _itiraz_fiyati(self, t):
        """İtiraz sonucunda teslimat kendi fiyat kaydıyla (düzeltilmişse düzeltilmiş hâliyle) fiyatlanır."""
        return (self.depo.fiyat_getir(t["fiyat_id"]) if t.get("fiyat_id") else None) or self._gun_fiyati(t)

    def _kalite_uygula(self, t, nem, citlak, yabanci):
        """Nem, çıtlak ve yabancı madde ölçümünü teslimata işler. Döner: ret nedeni ya da None."""
        kalite.yabanci_dogrula(yabanci)
        d = kalite.degerlendir(t["net"], nem, citlak, t["kurallar"])
        if d["ret"]:
            t.update(nem=nem, citlak=citlak, yabanci=yabanci, sinif=None, nem_dusum=None, yabanci_dusum=None,
                     kg=0.0, durum=D.REDDEDILDI, tutar=None, fiyat=None, ret_nedeni=d["ret"])
            return d["ret"]
        yd = kalite.yabanci_dusumu(t["net"], yabanci)
        kg = r1(d["kg"] - yd)
        if not kg > 0:
            raise KuralHatasi("Düşümlerden sonra satılabilir ağırlık kalmıyor; çuvallar ayrılıp geri verilmeli.")
        t.update(nem=nem, citlak=citlak, yabanci=yabanci, sinif=d["sinif"], nem_dusum=d["nemDusum"],
                 yabanci_dusum=yd, kg=kg, ret_nedeni=None)
        return None

    def kalite_gir(self, kim, tid, nem, citlak, yabanci=0):
        yetki_kontrol(kim, "kalite")
        with self.depo.islem():
            t = self._teslimat(tid)
            D.gecis_kontrol(t, "kalite")
            t["an_kalite"] = self.saat.simdi()
            ret = self._kalite_uygula(t, nem, citlak, yabanci)
            if ret:
                self._kaydet(kim, f"{tid} · Reddedildi · {ret}", tid)
            else:
                f = self._gun_fiyati(t)
                if f:
                    self._fiyatla(t, f, F.fiyatlama_ani(t))
                else:
                    t["durum"] = D.FIYAT_BEKLIYOR
                msg = (f"{tid} · {t['sinif']} sınıfı, nem düşümü {sayi(t['nem_dusum'])} kg"
                       + (f", yabancı madde düşümü {sayi(t['yabanci_dusum'])} kg" if t["yabanci_dusum"] else "")
                       + f" · {t['durum']}")
                self._kaydet(kim, msg + (f" · {tl(t['tutar'])}" if t.get("tutar") else ""), tid)
            self.depo.teslimat_kaydet(t)
            return t

    def fiyat_gir(self, kim, fiyatlar, gun=None):
        """Günün fiyatı. gun verilirse (geçmiş bir gün) o gün hiç fiyat girilmemişse o güne
        fiyat girilir; yalnızca o gün tartılıp fiyat bekleyen teslimatlar bu fiyatı alır (B-35)."""
        yetki_kontrol(kim, "fiyat")
        F.fiyat_dogrula(fiyatlar)
        simdi = self.saat.simdi()
        if gun in (None, "", simdi.date().isoformat(), simdi.date()):
            gun, an = simdi.date(), simdi
        else:
            try:
                gun = gun if hasattr(gun, "year") else date.fromisoformat(str(gun))
            except ValueError:
                raise KuralHatasi("Gün YYYY-AA-GG biçiminde olmalı.")
            if gun > simdi.date():
                raise KuralHatasi("Gelecek bir gün için fiyat girilemez.")
            if self.depo.gunun_fiyatlari(gun):
                raise KuralHatasi("O gün için fiyat zaten girilmiş; yanlışsa fiyat düzeltmeyi kullanın.")
            an = datetime.combine(gun, time.min)
        with self.depo.islem():
            f = self.depo.fiyat_ekle({"gun": gun, "an": an, "giren": kim["ad"],
                                      "A": fiyatlar["A"], "B": fiyatlar["B"], "C": fiyatlar["C"]})
            self._kaydet(kim, f"Günlük fiyat · A {tl(f['A'])} · B {tl(f['B'])} · C {tl(f['C'])} /kg"
                         + ("" if gun == simdi.date() else f" · {gun.isoformat()} günü için sonradan girildi"))
            for t in self.depo.teslimatlar(durum=D.FIYAT_BEKLIYOR):
                if F.fiyatlama_ani(t).date() != gun:
                    continue  # başka günün teslimatı bu fiyatı almaz (B-35)
                self._fiyatla(t, f, F.fiyatlama_ani(t))
                self.depo.teslimat_kaydet(t)
                self._kaydet(kim, f"{t['id']} · Bekleyen teslimat fiyatlandı · {tl(t['tutar'])}", t["id"])
            return f

    def fiyat_duzelt(self, kim, fid, fiyatlar, gerekce):
        """B-36: yanlış girilmiş fiyatı yönetici gerekçesiyle düzeltir. Bu fiyatla fiyatlanmış ve
        ödemesi henüz hazırlanmamış teslimatlar yeniden hesaplanır; ödemesi hazırlanmış ya da
        ödenmiş olanlar değişmez."""
        yetki_kontrol(kim, "fiyat")
        F.fiyat_dogrula(fiyatlar)
        g = self._gerekce(gerekce, "Fiyat düzeltme")
        with self.depo.islem():
            eski = self.depo.fiyat_getir(fid)
            if not eski:
                raise Bulunamadi(f"{fid} numaralı fiyat bulunamadı.")
            self.depo.fiyat_guncelle(fid, fiyatlar["A"], fiyatlar["B"], fiyatlar["C"])
            yeni = self.depo.fiyat_getir(fid)
            degisen = []
            for t in self.depo.teslimatlar():
                if t.get("fiyat_id") == fid and t["durum"] in (D.FIYATLANDI, D.ITIRAZDA):
                    durum = t["durum"]
                    self._fiyatla(t, yeni, t["an_fiyat"])
                    t["durum"] = durum
                    self.depo.teslimat_kaydet(t)
                    degisen.append(t["id"])
                    self._kaydet(kim, f"{t['id']} · Fiyat düzeltmesiyle yeniden hesaplandı · {tl(t['tutar'])}", t["id"])
            self._kaydet(kim, f"Fiyat #{fid} düzeltildi · A {tl(eski['A'])}→{tl(yeni['A'])} · "
                         f"B {tl(eski['B'])}→{tl(yeni['B'])} · C {tl(eski['C'])}→{tl(yeni['C'])} · "
                         f"{len(degisen)} teslimat yeniden hesaplandı · gerekçe: {g}")
            return {**yeni, "yenidenHesaplanan": degisen}

    def fiyat_durumu(self, kim):
        """Fiyat ekranı için: son fiyatlar ve fiyatı girilmemiş günlerde bekleyen teslimatlar."""
        yetki_kontrol(kim, "personel_okur")
        bugun = self.saat.simdi().date()
        bekleyen = {}
        for t in self.depo.teslimatlar(durum=D.FIYAT_BEKLIYOR):
            gun = F.fiyatlama_ani(t).date()
            if gun < bugun:
                bekleyen.setdefault(gun.isoformat(), []).append(t["id"])
        kullanim = {}
        for t in self.depo.teslimatlar():
            if t.get("fiyat_id"):
                k = kullanim.setdefault(t["fiyat_id"], {"acik": 0, "kapali": 0})
                k["acik" if t["durum"] in (D.FIYATLANDI, D.ITIRAZDA) else "kapali"] += 1
        return {"fiyatlar": [{**f, **kullanim.get(f["id"], {"acik": 0, "kapali": 0})} for f in self.depo.fiyatlar()],
                "bekleyenGunler": [{"gun": g, "teslimatlar": ids} for g, ids in sorted(bekleyen.items())]}

    def bugunun_fiyati(self):
        an = self.saat.simdi()
        return F.gecerli_fiyat(self.depo.gunun_fiyatlari(an.date()), an)

    # --- M5 iptal ve itiraz ------------------------------------------------------------
    def iptal(self, kim, tid, neden=""):
        """Tartım sürerken kantarcı ya da yönetici iptal eder. Tartımdan sonra, ödeme
        hazırlanana kadar yalnızca yönetici, gerekçe yazarak iptal eder (B-39)."""
        with self.depo.islem():
            t = self._teslimat(tid)
            if t["durum"] == D.TARTILIYOR:
                yetki_kontrol(kim, "iptal")
                g = " ".join(str(neden or "").split()) or None
            else:
                D.gecis_kontrol(t, "iptal")
                yetki_kontrol(kim, "iptal_sonra")
                g = self._gerekce(neden, "Tartımdan sonra iptal")
            t.update(durum=D.IPTAL, iptal_nedeni=g)
            self.depo.teslimat_kaydet(t)
            self._kaydet(kim, f"{tid} · İptal edildi" + (f" · {g}" if g else ""), tid)
            return t

    def satis_reddet(self, kim, tid, neden=""):
        """Üretici fiyatı ya da sınıfı kabul etmez ve satmaktan vazgeçer. Ödeme hazırlanana kadar,
        yalnızca kendi teslimatı için, gerekçe yazarak. Teslimat iptal olur; mal stoktan düşer ve
        üreticiye geri verilir, hakedişe sayılmaz."""
        if not kim or kim["rol"] != "uretici":
            raise kimlik.YetkiHatasi("Satışı yalnızca malın sahibi üretici reddedebilir.")
        g = self._gerekce(neden, "Satış reddi")
        with self.depo.islem():
            t = self._teslimat(tid)
            if t["uretici_id"] != kim.get("uretici_id"):
                raise kimlik.YetkiHatasi("Yalnızca kendi teslimatınızın satışını reddedebilirsiniz.")
            D.gecis_kontrol(t, "satis_ret")
            t.update(durum=D.IPTAL, iptal_nedeni=f"Üretici satışı reddetti: {g}")
            self.depo.teslimat_kaydet(t)
            self._kaydet(kim, f"{tid} · Satış üretici tarafından reddedildi, mal geri verilecek · {g}", tid)
            return t

    URETICI_ITIRAZ_ETIKETI = "üretici itirazı"

    def _uretici_itirazi(self, kim, tid, not_):
        """B-14: üretici kendi teslimatının kalite sonucuna dökümünden itiraz eder. Ödeme hazırlanana
        kadar ve teslimat başına bir kez; gerekçe zorunlu. Yeni numuneyi eksper ölçer."""
        g = self._gerekce(not_, "İtiraz")
        with self.depo.islem():
            t = self._teslimat(tid)
            if t["uretici_id"] != kim.get("uretici_id"):
                raise kimlik.YetkiHatasi("Yalnızca kendi teslimatınıza itiraz edebilirsiniz.")
            if t["durum"] not in (D.FIYAT_BEKLIYOR, D.FIYATLANDI):
                raise KuralHatasi("İtiraz, kalite sonucu girilmiş ve ödemesi hazırlanmamış teslimata açılabilir.")
            if any(self.URETICI_ITIRAZ_ETIKETI in d["mesaj"] for d in self.depo.denetim(ref=tid, limit=500)):
                raise KuralHatasi("Bu teslimata daha önce itiraz ettiniz. Yeniden itiraz için kantara başvurun.")
            D.gecis_kontrol(t, "itiraz")
            t.update(durum=D.ITIRAZDA, itiraz_notu=f"Üretici: {g}")
            self.depo.teslimat_kaydet(t)
            self._kaydet(kim, f"{tid} · İtirazda · {self.URETICI_ITIRAZ_ETIKETI}: {g}", tid)
            return t

    def itiraz(self, kim, tid, not_=""):
        if kim and kim["rol"] == "uretici":
            return self._uretici_itirazi(kim, tid, not_)
        yetki_kontrol(kim, "itiraz")
        with self.depo.islem():
            t = self._teslimat(tid)
            D.gecis_kontrol(t, "itiraz")
            t.update(durum=D.ITIRAZDA, itiraz_notu=(not_ or "").strip() or None)
            self.depo.teslimat_kaydet(t)
            self._kaydet(kim, f"{tid} · İtirazda" + (f" · {t['itiraz_notu']}" if t["itiraz_notu"] else ""), tid)
            return t

    def itiraz_sonucu(self, kim, tid, nem, citlak, yabanci=None):
        yetki_kontrol(kim, "itiraz")
        with self.depo.islem():
            t = self._teslimat(tid)
            D.gecis_kontrol(t, "itiraz_sonucu")
            if not self._kalite_uygula(t, nem, citlak, yabanci if yabanci is not None else (t.get("yabanci") or 0)):
                f = self._itiraz_fiyati(t)
                if f:
                    self._fiyatla(t, f, t.get("an_fiyat") or F.fiyatlama_ani(t))
                else:
                    t.update(durum=D.FIYAT_BEKLIYOR, fiyat=None, tutar=None)
            self.depo.teslimat_kaydet(t)
            self._kaydet(kim, f"{tid} · İtiraz sonucu · {t['durum']}" + (f" · {t['sinif']} sınıfı" if t["sinif"] else ""), tid)
            return t

    DUZELTILEBILIR = ("dolu", "bos", "cuval", "nem", "citlak", "yabanci")

    def duzeltme(self, kim, tid, degisiklik, gerekce):
        """B-16: ödeme hazırlanmadan önce yönetici tartım ya da kalite değerini gerekçesiyle düzeltir.
        Eski değerler iz kaydında kalır. Fiyat, teslimatın kendi fiyat kaydından yeniden okunur."""
        yetki_kontrol(kim, "duzeltme")
        g = self._gerekce(gerekce, "Düzeltme")
        alanlar = {k: v for k, v in (degisiklik or {}).items() if k in self.DUZELTILEBILIR and v is not None}
        if not alanlar:
            raise KuralHatasi("Düzeltilecek bir değer girin (dolu, boş, çuval, nem, çıtlak ya da yabancı madde).")
        with self.depo.islem():
            t = self._teslimat(tid)
            D.gecis_kontrol(t, "duzeltme")
            kalite_var = t["durum"] in (D.FIYAT_BEKLIYOR, D.FIYATLANDI)
            if not kalite_var and set(alanlar) & {"nem", "citlak", "yabanci"}:
                raise KuralHatasi("Kalite değerleri henüz girilmedi; önce kalite girişi yapılmalı.")
            eski = {k: t.get(k) for k in alanlar}
            dolu = tartim.dolu_dogrula(alanlar.get("dolu", t["dolu"]), t["kurallar"])
            bos, net = tartim.net_hesapla(dolu, alanlar.get("bos", t["bos"]), alanlar.get("cuval", t["cuval"]),
                                          t["kurallar"])
            t.update(dolu=dolu, bos=bos, cuval=alanlar.get("cuval", t["cuval"]), net=net)
            if kalite_var:
                onceki = t["durum"]
                ret = self._kalite_uygula(t, alanlar.get("nem", t["nem"]), alanlar.get("citlak", t["citlak"]),
                                          alanlar.get("yabanci", t.get("yabanci") or 0))
                if not ret and onceki == D.FIYATLANDI:
                    self._fiyatla(t, self._itiraz_fiyati(t), t["an_fiyat"])
                elif not ret:
                    t["durum"] = D.FIYAT_BEKLIYOR
            self.depo.teslimat_kaydet(t)
            ozet = ", ".join(f"{k} {sayi(eski[k]) if eski[k] is not None else '—'}→{sayi(t.get(k))}" for k in alanlar)
            self._kaydet(kim, f"{tid} · Düzeltildi · {ozet} · {t['durum']}"
                         + (f" · {tl(t['tutar'])}" if t.get("tutar") else "") + f" · gerekçe: {g}", tid)
            return t

    def teslimat(self, kim, tid):
        t = self._teslimat(tid)
        self._okuma(kim, t["uretici_id"])
        return t

    def teslimatlar(self, kim, uretici_id=None, durum=None):
        if kim and kim["rol"] == "uretici":
            uretici_id = kim["uretici_id"]
        else:
            yetki_kontrol(kim, "personel_okur")
        return self.depo.teslimatlar(uretici_id=uretici_id, durum=durum)

    def denetim(self, kim, ref=None, limit=200):
        if ref and ref.startswith("T-"):
            self.teslimat(kim, ref)
        else:
            yetki_kontrol(kim, "personel_okur")
        return self.depo.denetim(ref, limit)

    # --- M6 Hakediş ve avans -------------------------------------------------------------
    def _odenmemis(self, uid):
        return self.depo.teslimatlar(uretici_id=uid, durum=D.ODENMEMIS)

    def bakiye(self, kim, uid):
        self._okuma(kim, uid)
        u = self._uretici(uid)
        ts = self._odenmemis(uid)
        h = odeme.odeme_hesapla(ts, 0, u["mustahsil"], self._guncel_kesintiler())
        acik_avans = self.depo.acik_avans(uid)
        bekleyen = self.depo.bekleyen_avans(uid)
        hak = h["brut"] - h["kesinti"]
        oran = self.ayar()["avans_oran"]
        return {"odenmemisBrut": h["brut"], "odenmemisHakedis": hak, "acikAvans": acik_avans,
                "bekleyenAvans": bekleyen,
                "avansTavani": max(0, hak * oran // 100 - acik_avans - bekleyen), "avansOran": oran}

    def avans_talep(self, kim, uid, tutar):
        """B-41: avans da iki kişiden geçer. Muhasebe (ya da yönetici) talep eder, başka bir
        yönetici onaylar. Bekleyen talepler tavandan düşülür."""
        yetki_kontrol(kim, "avans")
        with self.depo.islem():
            u = self._aktif_uretici(uid)
            b = self.bakiye(kim, uid)
            hesap.avans_kontrol(tutar, b["odenmemisHakedis"], b["acikAvans"] + b["bekleyenAvans"],
                                {"avans_oran": b["avansOran"]})
            talep = self.depo.avans_talep_ekle({"uretici_id": uid, "tutar": tutar, "an": self.saat.simdi(),
                                                "talep_eden": kim["ad"]})
            self._kaydet(kim, f"{uid} · {u['ad']} · avans talebi #{talep['id']} {tl(tutar)}, yönetici onayı bekliyor", uid)
            return talep

    def _avans_talebi(self, talep_id):
        t = self.depo.avans_talep_getir(talep_id)
        if not t:
            raise Bulunamadi(f"{talep_id} numaralı avans talebi bulunamadı.")
        if t["durum"] != "Bekliyor":
            raise KuralHatasi(f"Avans talebi #{talep_id} “{t['durum']}” durumunda; yalnızca bekleyen talep karara bağlanır.")
        return t

    def avans_onayla(self, kim, talep_id):
        yetki_kontrol(kim, "avans_onay")
        with self.depo.islem():
            t = self._avans_talebi(talep_id)
            if t["talep_eden"] == kim["ad"]:
                raise KuralHatasi("Avansı talep eden kişi onaylayamaz (dört göz ilkesi).")
            uid = t["uretici_id"]
            b = self.bakiye(kim, uid)
            hesap.avans_kontrol(t["tutar"], b["odenmemisHakedis"], b["acikAvans"] + b["bekleyenAvans"] - t["tutar"],
                                {"avans_oran": b["avansOran"]})
            an = self.saat.simdi()
            self.depo.avans_ekle(uid, t["tutar"], an, f"Avans #{talep_id}", kim["ad"])
            t.update(durum="Onaylandı", onaylayan=kim["ad"], an_karar=an)
            self.depo.avans_talep_karar(t)
            self._kaydet(kim, f"{uid} · avans talebi #{talep_id} onaylandı · {tl(t['tutar'])}", uid)
            return self.depo.avans_talep_getir(talep_id)

    def avans_reddet(self, kim, talep_id, neden=""):
        yetki_kontrol(kim, "avans_onay")
        g = self._gerekce(neden, "Avans reddi")
        with self.depo.islem():
            t = self._avans_talebi(talep_id)
            t.update(durum="Reddedildi", onaylayan=kim["ad"], an_karar=self.saat.simdi(), ret_nedeni=g)
            if t["talep_eden"] == kim["ad"]:
                t["onaylayan"] = None  # talep eden kendi talebini geri çekiyor
            self.depo.avans_talep_karar(t)
            self._kaydet(kim, f"{t['uretici_id']} · avans talebi #{talep_id} reddedildi · {g}", t["uretici_id"])
            return self.depo.avans_talep_getir(talep_id)

    def avans_talepleri(self, kim, durum=None):
        yetki_kontrol(kim, "personel_okur")
        return self.depo.avans_talepleri(durum=durum)

    # --- M7 + M8 Ödeme: muhasebe hazırlar, yönetici onaylar (dört göz) -----------------
    def odeme_onizle(self, kim, uid):
        self._okuma(kim, uid)
        u = self._uretici(uid)
        ts = self.depo.teslimatlar(uretici_id=uid, durum=D.FIYATLANDI)
        return odeme.odeme_hesapla(ts, self.depo.acik_avans(uid), u["mustahsil"], self._guncel_kesintiler())

    def odeme_hazirla(self, kim, uid):
        yetki_kontrol(kim, "odeme_hazirla")
        with self.depo.islem():
            u = self._uretici(uid)
            ts = self.depo.teslimatlar(uretici_id=uid, durum=D.FIYATLANDI)
            if not ts:
                raise KuralHatasi("Bu üreticinin ödenecek (Fiyatlandı) teslimatı yok.")
            for t in ts:
                D.gecis_kontrol(t, "odeme_hazirla")
            p = odeme.odeme_hesapla(ts, self.depo.acik_avans(uid), u["mustahsil"], self._guncel_kesintiler())
            p.update(no=f"M-{self.depo.sonraki_no('odeme'):04d}", uid=uid, durum="Hazırlandı",
                     an=self.saat.simdi(), hazirlayan=kim["ad"])
            self.depo.odeme_ekle(p)
            for t in ts:
                t.update(durum=D.ODEME_HAZIR, odeme_no=p["no"])
                self.depo.teslimat_kaydet(t)
            self._kaydet(kim, f"{p['no']} · {u['ad']} · ödeme hazırlandı · {tl(p['net'])}, yönetici onayı bekliyor", uid)
            return self.depo.odeme_getir(p["no"])

    def _odeme(self, no):
        o = self.depo.odeme_getir(no)
        if not o:
            raise Bulunamadi(f"{no} numaralı ödeme bulunamadı.")
        return o

    def odeme_onayla(self, kim, no):
        yetki_kontrol(kim, "odeme_onay")
        with self.depo.islem():
            o = self._odeme(no)
            if o["durum"] != "Hazırlandı":
                raise KuralHatasi(f"{no} “{o['durum']}” durumunda; yalnızca hazırlanmış ödeme onaylanır.")
            if o["hazirlayan"] == kim["ad"]:
                raise KuralHatasi("Ödemeyi hazırlayan kişi onaylayamaz (dört göz ilkesi).")
            u = self._uretici(o["uid"])
            ts = [self._teslimat(tid) for tid in o["teslimatlar"]]
            for t in ts:
                D.gecis_kontrol(t, "odeme_onay")
            # avans ve yasal kesinti oranları onay anında yeniden hesaplanır (B-37)
            p = odeme.odeme_hesapla(ts, self.depo.acik_avans(o["uid"]), u["mustahsil"], self._guncel_kesintiler())
            o.update(durum="Onaylandı", onaylayan=kim["ad"], an_karar=self.saat.simdi(),
                     kesinti=p["kesinti"], kesintiler=p["kesintiler"], mahsup=p["mahsup"], net=p["net"])
            self.depo.odeme_karar(o)
            for t in ts:
                t["durum"] = D.ODENDI
                self.depo.teslimat_kaydet(t)
            if p["mahsup"]:
                self.depo.avans_ekle(o["uid"], -p["mahsup"], o["an_karar"], f"Mahsup {no}", kim["ad"])
            self.banka.odeme_talimati(o, u)
            self._kaydet(kim, f"{no} · {u['ad']} · ödeme onaylandı, bankaya gönderildi · {tl(o['net'])}", o["uid"])
            return self.depo.odeme_getir(no)

    def odeme_reddet(self, kim, no, neden=""):
        """Yönetici hazırlanan ödemeyi reddeder (B-40). Üretici de kendi ödemesini, yönetici onaylamadan
        önce, gerekçe yazarak reddedebilir; teslimatlar yeniden "Fiyatlandı" olur."""
        uretici_mi = bool(kim and kim["rol"] == "uretici")
        if not uretici_mi:
            yetki_kontrol(kim, "odeme_onay")
        neden = self._gerekce(neden, "Ödeme reddi")  # B-40: muhasebe neyi düzelteceğini bilsin
        if uretici_mi:
            neden = f"Üretici reddetti: {neden}"
        with self.depo.islem():
            o = self._odeme(no)
            if uretici_mi and o["uid"] != kim.get("uretici_id"):
                raise kimlik.YetkiHatasi("Yalnızca kendi ödemenizi reddedebilirsiniz.")
            if o["durum"] != "Hazırlandı":
                raise KuralHatasi(f"{no} “{o['durum']}” durumunda; yalnızca hazırlanmış ödeme reddedilir.")
            for tid in o["teslimatlar"]:
                t = self._teslimat(tid)
                D.gecis_kontrol(t, "odeme_ret")
                t.update(durum=D.FIYATLANDI, odeme_no=None)
                self.depo.teslimat_kaydet(t)
            o.update(durum="Reddedildi", onaylayan=kim["ad"], an_karar=self.saat.simdi(),
                     ret_nedeni=(neden or "").strip() or None)
            self.depo.odeme_karar(o)
            self._kaydet(kim, f"{no} · ödeme reddedildi" + (f" · {o['ret_nedeni']}" if o["ret_nedeni"] else ""), o["uid"])
            return self.depo.odeme_getir(no)

    def odemeler(self, kim, uid=None, durum=None):
        if kim and kim["rol"] == "uretici":
            uid = kim["uretici_id"]
        else:
            yetki_kontrol(kim, "personel_okur")
        return self.depo.odemeler(uid, durum)

    def odeme_getir(self, kim, no):
        o = self._odeme(no)
        self._okuma(kim, o["uid"])
        return o

    # --- M9 + M10 -------------------------------------------------------------------------
    def stok(self, sinif):
        stok_rapor.sinif_kontrol(sinif)
        return stok_rapor.stok_hesapla(self.depo.teslimatlar(), self.depo.stok_cikislar(), sinif)

    def stok_cikis(self, kim, sinif, kg, aciklama=""):
        yetki_kontrol(kim, "stok_cikis")
        with self.depo.islem():
            stok_rapor.stok_cikis_kontrol(sinif, kg, self.stok(sinif) if sinif in F.SINIFLAR else 0)
            c = {"sinif": sinif, "kg": r1(kg), "aciklama": aciklama or "Satış", "an": self.saat.simdi(), "yapan": kim["ad"]}
            self.depo.stok_cikis_ekle(c)
            self._kaydet(kim, f"Stok çıkışı · {sinif} sınıfı {sayi(c['kg'])} kg · {c['aciklama']}")
            return {"sinif": sinif, "kg": self.stok(sinif)}

    def gun_sonu_raporu(self, kim, gun):
        yetki_kontrol(kim, "personel_okur")
        ts = [t for t in self.depo.teslimatlar() if stok_rapor.rapor_gunu(t) == gun]
        r = stok_rapor.gun_sonu_raporu(ts)
        ods = [o for o in self.depo.odemeler(durum="Onaylandı") if o["an_karar"].date() == gun]
        r.update(gun=gun.isoformat(), odemeNet=sum(o["net"] for o in ods),
                 kesinti=sum(o["kesinti"] for o in ods), odemeSayisi=len(ods),
                 bekleyenOdeme=len(self.depo.odemeler(durum="Hazırlandı")))
        return r

    # --- Üretici dökümü ve herkese açık bilgiler ----------------------------------------------
    def dokum(self, kim):
        if not kim or kim["rol"] != "uretici":
            raise kimlik.YetkiHatasi("Döküm yalnızca üretici girişiyle görülür.")
        uid = kim["uretici_id"]
        return {"uretici": self._uretici(uid), "teslimatlar": self.depo.teslimatlar(uretici_id=uid),
                "odemeler": self.depo.odemeler(uid), "bakiye": self.bakiye(kim, uid),
                "avansTalepleri": self.depo.avans_talepleri(uretici_id=uid),
                "avanslar": self.depo.avans_hareketleri(uid)}

    def ozet(self):
        kabul = [t for t in self.depo.teslimatlar() if t["durum"] in D.KABUL]
        return {"teslimat": len(kabul), "kg": r1(sum(t["kg"] for t in kabul)),
                "uretici": len(self.depo.ureticiler()), "bugununFiyati": self.bugunun_fiyati(),
                "sonFiyat": self.depo.son_fiyat()}

    def hesap_onizle(self, dolu_kg, bos_kg, cuval, nem, citlak, mustahsil=True):
        """Kaydetmeden bir fişi bugünün kuralları ve fiyatıyla hesaplar (tanıtım sayfası)."""
        a = self.ayar()
        dolu = tartim.dolu_dogrula(dolu_kg, a)
        _, net = tartim.net_hesapla(dolu, bos_kg, cuval, a)
        d = kalite.degerlendir(net, nem, citlak, a)
        f = self.bugunun_fiyati() or self.depo.son_fiyat()
        sonuc = {"brut": r1(dolu - bos_kg), "dara": r1(cuval * a["dara_cuval"]), "net": net, **d, "fiyat": None}
        if d["ret"] or not f:
            return sonuc
        t = {"id": "örnek", "tutar": F.tutar(d["kg"], f[d["sinif"]]), "kurallar": a}
        p = odeme.odeme_hesapla([t], 0, bool(mustahsil), a["kesintiler"])
        sonuc.update(fiyat=f[d["sinif"]], tutar=t["tutar"], kesintiler=p["kesintiler"],
                     kesinti=p["kesinti"], hakedis=p["net"])
        return sonuc
