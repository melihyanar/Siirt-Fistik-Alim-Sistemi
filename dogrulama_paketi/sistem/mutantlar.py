"""Bilerek bozulmuş sürümler (mutantlar). BOZUK=<ad> ortam değişkeniyle gerçek ürün
kodu bellekte bozulur; mutasyon.py paketin her birini yakalayıp yakalamadığını ölçer.
Hoca da notun %20'sini aynı fikirle, kendi hatalı sürümleriyle ölçecek."""
import importlib

MUTANTLAR = {
    "dara_yok": "Dara düşülmüyor",
    "kantar_siniri_yok": "30.000 kg sınırı kontrol edilmiyor",
    "nem_dusumu_yok": "Nem fazlası ağırlıktan düşülmüyor",
    "nem_red_yok": "%15 üstü nemli fıstık alınıyor",
    "sinif_siniri_kayik": "Tam %85 çıtlak B sınıfına düşüyor",
    "fiyat_kalite_aninda": "Fiyat tartım yerine kalite anında kilitleniyor",
    "fiyat_geriye_doner": "Yeni fiyat, fiyatlanmış teslimatları da değiştiriyor",
    "kesinti_herkese": "Müstahsil olmayana da stopaj ve Bağ-Kur kesiliyor",
    "mahsup_yok": "Avans ödemeden düşülmüyor",
    "avans_tavan_yok": "Avans tavanı kontrol edilmiyor",
    "gecis_kontrolu_yok": "Durum makinesi geçişleri kontrol edilmiyor",
    "yetki_yok": "Roller kontrol edilmiyor",
    "kilit_yok": "Hatalı girişlerde hesap kilitlenmiyor",
    "baskasini_gorur": "Üretici başkasının fişini görebiliyor",
    "baska_ureticiyi_oder": "Ödeme hazırlanırken başka üreticinin teslimatları da alınıyor",
    # --- ikinci dalga: hocanın hatalı sürümlerine benzeyebilecek ince hatalar ---
    "dara_bir_kilo": "Çuval başına 1 kg dara düşülüyor",
    "nem_esikten_itibaren": "Nem tam %7'de de düşüm yapılıyor",
    "nem_15_reddedilir": "Tam %15 nemli fıstık reddediliyor",
    "b_siniri_kayik": "Tam %75 çıtlak C sınıfına düşüyor",
    "tutar_asagi_yuvarlar": "Tutar kuruşa yuvarlanmıyor, aşağı kesiliyor",
    "kesinti_asagi_yuvarlar": "Kesintiler kuruşa yuvarlanmıyor, aşağı kesiliyor",
    "kesinti_zincirleme": "Her kesinti bir öncekinden kalan tutardan hesaplanıyor",
    "borsa_yalniz_mustahsil": "Borsa payı müstahsil olmayandan kesilmiyor",
    "kural_kopyasi_yok": "Nem ve dara kuralı değişikliği önceden tartılmış teslimata da uygulanıyor",
    "fiyat_bekleyen_takilir": "Fiyat bekleyen teslimat yeni fiyatla fiyatlanmıyor",
    "itiraz_guncel_fiyat": "İtiraz sonucu, tartım anı yerine güncel fiyatla fiyatlanıyor",
    "iptal_kantarciya_acik": "Tartılmış teslimatı kantarcı da iptal edebiliyor",
    "iptal_odeme_hazirken": "Ödemesi hazırlanmış teslimat da iptal edilebiliyor",
    "red_depoya_girer": "Reddedilen fıstık stoğa sayılıyor",
    "rapor_kalite_gunune": "Gün sonu raporu tartım yerine kalite gününe göre",
    "mahsup_eksiye_duser": "Avans, ödemeyi eksiye düşürecek kadar mahsup ediliyor",
    "avans_brutten": "Avans tavanı kesinti sonrası yerine brütten hesaplanıyor",
    "stok_siniri_yok": "Stoktan fazla çıkış yapılabiliyor",
    "tc_kontrolu_yok": "T.C. kimlik no kontrol hanesi denetlenmiyor",
    "iban_kontrolu_yok": "IBAN mod-97 kontrolü yapılmıyor",
    "iban_rezerve_hane_yok": "IBAN'da banka kodundan sonraki 0 hanesi denetlenmiyor",
    "ad_tek_kelime": "Tek kelimelik ad soyad kabul ediliyor",
    "ad_karakter_yok": "Ad soyadda < > gibi karakterler kabul ediliyor",
    "telefon_kontrolu_yok": "Telefon numarası denetlenmiyor",
    "telefon_bicimsiz": "Telefon girildiği gibi, biçimlenmeden saklanıyor",
    "kilit_bir_dakika": "Hesap kilidi 5 yerine 1 dakika sürüyor",
    "fiyat_baska_gune": "Bekleyen teslimat ertesi günün fiyatıyla fiyatlanıyor",
    "fiyat_duzeltme_odenmisi_degistirir": "Fiyat düzeltmesi ödenmiş teslimatları da değiştiriyor",
    "kesinti_teslimat_oraniyla": "Yasal kesinti ödeme günü yerine teslimat günündeki oranla kesiliyor",
    "avans_onaysiz": "Avans talebi yönetici onayı beklemeden veriliyor",
    "gerekce_aranmiyor": "İptal, düzeltme ve retlerde gerekçe aranmıyor",
    "duzeltme_odeme_sonrasi": "Ödemesi hazırlanmış teslimat da düzeltilebiliyor",
    "yabanci_dusulmez": "Yabancı madde oranı ağırlıktan düşülmüyor",
    "iban_maskesiz": "Kantarcı ve eksper IBAN'ın tamamını görüyor",
    "kendi_kaydi_isaretsiz": "Kendi kaydını yapan üretici personele işaretli görünmüyor",
    "parola_harf_rakam_yok": "Kendi kaydında yalnızca 8 karakter yetiyor; harf ve rakam aranmıyor",
    "kayit_siniri_yok": "Kısa sürede sınırsız kendi kaydı yapılabiliyor",
    "kantar_siniri_dahil_degil": "Tam 30.000 kg reddediliyor",
    "pasif_tartim_alir": "Pasife alınmış üreticiye tartım ve avans yapılabiliyor",
    "iban_kimliksiz_degisir": "IBAN, kimlik görülmeden değiştirilebiliyor",
    "iban_odeme_beklerken_degisir": "Onay bekleyen ödeme varken IBAN değiştirilebiliyor",
    "islemli_uretici_silinir": "Teslimatı olan üreticinin kaydı silinmeye çalışılıyor",
    "kapali_hesap_girer": "Kapatılan hesap giriş yapabiliyor, açık oturumu sürüyor",
    "rol_degisikligi_gec": "Rol değişikliği açık oturumda geçerli olmuyor",
    "personel_yetkisi_acik": "Muhasebe de personel ekleyip parola sıfırlayabiliyor",
    "parola_sifirlama_kilit_acmaz": "Parola sıfırlanınca hesap kilidi açılmıyor",
    "telefonu_herkes_degil": "Kantarcı üreticinin telefonunu düzeltemiyor",
    # --- dördüncü dalga: girişi denetlenmeyen alanlar, tarih sınırları, onay anı denetimleri ---
    "yabanci_siniri_yok": "Yabancı madde oranı %100 ve üstü ya da eksi girilebiliyor",
    "teslim_eden_denetlenmiyor": "Teslim eden kişinin adı denetlenmeden fişe yazılıyor",
    "gecmis_gune_ikinci_fiyat": "Fiyatı olan geçmiş bir güne ikinci fiyat girilebiliyor",
    "gelecek_gune_fiyat": "Gelecek bir gün için fiyat girilebiliyor",
    "avans_bekleyen_sayilmaz": "Onay bekleyen avans talepleri tavandan düşülmüyor",
    "avans_onayda_tavan_yok": "Avans onaylanırken tavan yeniden denetlenmiyor",
    "duzeltme_yeniden_hesaplamaz": "Düzeltmeden sonra sınıf, ağırlık ve tutar yeniden hesaplanmıyor",
    "iptal_stokta_kalir": "İptal edilen teslimat depo stokunda sayılıyor",
    "cks_kontrolu_yok": "ÇKS numarasının uzunluğu ve karakterleri denetlenmiyor",
    "parola_eski_sorulmaz": "Parola değiştirirken şu anki parola doğrulanmıyor",
    "uretici_baskasina_itiraz": "Üretici başka üreticinin teslimatına itiraz edebiliyor",
    "uretici_itiraz_sinirsiz": "Üretici aynı teslimata defalarca itiraz edebiliyor",
    "baskasinin_satisini_reddeder": "Üretici başka üreticinin satışını reddedebiliyor",
    "satis_ret_odeme_hazirken": "Ödemesi hazırlanmış teslimatın satışı reddedilebiliyor",
    "baskasinin_odemesini_reddeder": "Üretici başka üreticinin ödemesini reddedebiliyor",
}


def uygula(ad):
    if not ad:
        return
    if ad not in MUTANTLAR:
        raise ValueError(f"Bilinmeyen mutant: {ad}")
    m = lambda yol: importlib.import_module(f"fistik.{yol}")  # noqa: E731
    tartim, kalite, fiyat, kesinti = m("cekirdek.tartim"), m("cekirdek.kalite"), m("cekirdek.fiyat"), m("cekirdek.kesinti")
    hesap, odeme, durum, kimlik = m("cekirdek.hesap"), m("cekirdek.odeme"), m("cekirdek.durum"), m("cekirdek.kimlik")
    servis, depo = m("uygulama.servis"), m("baglastiricilar.sqlite_depo")

    if ad == "dara_yok":
        asil = tartim.net_hesapla
        tartim.net_hesapla = lambda d, b, c, a: asil(d, b, c, {**a, "dara_cuval": 0})
    elif ad == "kantar_siniri_yok":
        asil = tartim.dolu_dogrula
        tartim.dolu_dogrula = lambda d, a: asil(d, {**a, "kantar_azami_kg": 10**9})
    elif ad == "nem_dusumu_yok":
        kalite.nem_dusumu = lambda net, nem, a: 0.0
    elif ad == "nem_red_yok":
        asil = kalite.degerlendir
        kalite.degerlendir = lambda net, nem, c, a: asil(net, nem, c, {**a, "nem_red": 100})
    elif ad == "sinif_siniri_kayik":
        def sinif(c, a):
            for s in a["siniflar"]:
                if c > s["citlak_min"]:
                    return s["ad"]
            return a["siniflar"][-1]["ad"]
        kalite.sinif = sinif
    elif ad == "fiyat_kalite_aninda":
        fiyat.fiyatlama_ani = lambda t: t["an_kalite"]
    elif ad == "fiyat_geriye_doner":
        asil = servis.AlimServisi.fiyat_gir

        def fiyat_gir(self, kim, f):
            yeni = asil(self, kim, f)
            for t in self.depo.teslimatlar(durum=durum.FIYATLANDI):
                if t["an_dolu"].date() == yeni["an"].date():
                    self._fiyatla(t, yeni, yeni["an"])
                    self.depo.teslimat_kaydet(t)
            return yeni
        servis.AlimServisi.fiyat_gir = fiyat_gir
    elif ad == "kesinti_herkese":
        asil = kesinti.kesintiler
        odeme.kesintiler = lambda brut, k, must: asil(brut, k, True)
    elif ad == "mahsup_yok":
        odeme.mahsup = lambda avans, kalan: 0
    elif ad == "avans_tavan_yok":
        hesap.avans_kontrol = lambda tutar, hak, avans, a: None
    elif ad == "gecis_kontrolu_yok":
        durum.gecis_kontrol = lambda t, o: None
    elif ad == "yetki_yok":
        servis.yetki_kontrol = lambda kim, islem: None
        kimlik.yetki_kontrol = lambda kim, islem: None
    elif ad == "kilit_yok":
        kimlik.hatali_deneme = lambda k, simdi, g: ((k.get("hatali") or 0) + 1, None)
    elif ad == "baskasini_gorur":
        servis.AlimServisi._okuma = lambda self, kim, uid=None: None
    elif ad == "baska_ureticiyi_oder":
        asil = depo.SqliteDepo.teslimatlar

        def teslimatlar(self, uretici_id=None, durum=None):
            if durum == "Fiyatlandı":
                uretici_id = None
            return asil(self, uretici_id, durum)
        depo.SqliteDepo.teslimatlar = teslimatlar

    elif ad == "dara_bir_kilo":
        asil = tartim.net_hesapla
        tartim.net_hesapla = lambda d, b, c, a: asil(d, b, c, {**a, "dara_cuval": 1.0})
    elif ad == "nem_esikten_itibaren":
        from fistik.cekirdek.temel import r1
        kalite.nem_dusumu = lambda net, nem, a: r1(net * (r1(nem - a["nem_esik"]) + 1) / 100) if nem >= a["nem_esik"] else 0.0
    elif ad == "nem_15_reddedilir":
        asil = kalite.degerlendir
        kalite.degerlendir = lambda net, nem, c, a: asil(net, nem, c, {**a, "nem_red": a["nem_red"] - 1e-9})
    elif ad == "b_siniri_kayik":
        def sinif(c, a):
            for s in a["siniflar"]:
                if (c > s["citlak_min"] if s["ad"] == "B" else c >= s["citlak_min"]):
                    return s["ad"]
            return a["siniflar"][-1]["ad"]
        kalite.sinif = sinif
    elif ad == "tutar_asagi_yuvarlar":
        fiyat.tutar = lambda kg, b: int(kg * b)
    elif ad == "kesinti_asagi_yuvarlar":
        kesinti.kurus = lambda x: int(x)
    elif ad == "kesinti_zincirleme":
        from fistik.cekirdek.temel import kurus

        def zincir(brut, k, must):
            kalan, out = brut, []
            for x in k["kesintiler"]:
                if x["kime"] == "herkes" or must:
                    t = kurus(kalan * x["oran"] / 100)
                    out.append({"ad": x["ad"], "oran": x["oran"], "tutar": t})
                    kalan -= t
            return out
        odeme.kesintiler = zincir
    elif ad == "borsa_yalniz_mustahsil":
        asil = kesinti.kesintiler
        odeme.kesintiler = lambda brut, k, must: asil(brut, k, must) if must else []
    elif ad == "kural_kopyasi_yok":
        asil, asil1 = depo.SqliteDepo.teslimatlar, depo.SqliteDepo.teslimat_getir

        def guncelle(self, t):
            g = self.guncel_ayar()
            if t and g:
                t["kurallar"] = g["icerik"]
            return t

        depo.SqliteDepo.teslimatlar = lambda self, *a, **k: [guncelle(self, t) for t in asil(self, *a, **k)]
        depo.SqliteDepo.teslimat_getir = lambda self, tid: guncelle(self, asil1(self, tid))
    elif ad == "fiyat_bekleyen_takilir":
        asil = depo.SqliteDepo.teslimatlar

        def teslimatlar(self, uretici_id=None, durum=None):
            if durum == "Fiyat bekliyor":
                return []
            return asil(self, uretici_id, durum)
        depo.SqliteDepo.teslimatlar = teslimatlar
    elif ad == "itiraz_guncel_fiyat":
        asil = servis.AlimServisi.itiraz_sonucu

        def itiraz_sonucu(self, kim, tid, nem, citlak):
            t = self.depo.teslimat_getir(tid)
            if t and t.get("an_fiyat"):
                t["an_fiyat"] = self.saat.simdi()
                self.depo.teslimat_kaydet(t)
            return asil(self, kim, tid, nem, citlak)
        servis.AlimServisi.itiraz_sonucu = itiraz_sonucu
    elif ad == "iptal_kantarciya_acik":
        kimlik.YETKI["iptal_sonra"] = {"kantarci", "yonetici"}
    elif ad == "iptal_odeme_hazirken":
        durum.IZIN[durum.ODEME_HAZIR] = durum.IZIN[durum.ODEME_HAZIR] | {"iptal"}
    elif ad == "red_depoya_girer":
        srp = m("cekirdek.stok_rapor")
        srp.KABUL = set(durum.KABUL) | {durum.REDDEDILDI}
    elif ad == "rapor_kalite_gunune":
        srp = m("cekirdek.stok_rapor")
        srp.rapor_gunu = lambda t: (t.get("an_kalite") or t["an_dolu"]).date()
    elif ad == "mahsup_eksiye_duser":
        odeme.mahsup = lambda avans, kalan: avans
    elif ad == "avans_brutten":
        asil = servis.AlimServisi.bakiye

        def bakiye(self, kim, uid):
            b = asil(self, kim, uid)
            b["odenmemisHakedis"] = b["odenmemisBrut"]
            b["avansTavani"] = max(0, b["odenmemisBrut"] * b["avansOran"] // 100 - b["acikAvans"])
            return b
        servis.AlimServisi.bakiye = bakiye
    elif ad == "stok_siniri_yok":
        srp = m("cekirdek.stok_rapor")
        asil = srp.stok_cikis_kontrol
        srp.stok_cikis_kontrol = lambda s, kg, mevcut: asil(s, kg, 10**12)
    elif ad == "tc_kontrolu_yok":
        ur = m("cekirdek.uretici")
        ur.tc_gecerli = lambda tc: isinstance(tc, str) and len(tc) == 11 and tc.isdigit()
    elif ad == "iban_kontrolu_yok":
        ur = m("cekirdek.uretici")
        ur.iban_gecerli = lambda i: ur.iban_temizle(i).startswith("TR") and len(ur.iban_temizle(i)) == 26
    elif ad == "iban_rezerve_hane_yok":
        ur = m("cekirdek.uretici")

        def iban(i):
            s = ur.iban_temizle(i)
            return (len(s) == 26 and s.startswith("TR") and s[2:].isdigit()
                    and int(ur._iban_sayi(s[4:] + s[:4])) % 97 == 1)
        ur.iban_gecerli = iban
        ur.iban_hatasi = lambda i: None if iban(i) else "IBAN geçersiz."
    elif ad == "ad_tek_kelime":
        ur = m("cekirdek.uretici")
        asil = ur.ad_hatasi
        ur.ad_hatasi = lambda a: None if len(ur.ad_temizle(a)) >= 3 and ur.ad_temizle(a).isalpha() else asil(a)
    elif ad == "ad_karakter_yok":
        ur = m("cekirdek.uretici")
        ur._AD_ISARET = ur._AD_ISARET + "<>/\\\"{}();"
    elif ad == "telefon_kontrolu_yok":
        ur = m("cekirdek.uretici")
        ur.telefon_hatasi = lambda tel: None
        ur.telefon_temizle = lambda tel: str(tel or "").strip()
    elif ad == "telefon_bicimsiz":
        ur = m("cekirdek.uretici")
        ur.telefon_temizle = lambda tel: str(tel or "").strip()
    elif ad == "kendi_kaydi_isaretsiz":
        servis.AlimServisi.kendi_kaydi_mi = lambda self, uid: False
    elif ad == "parola_harf_rakam_yok":
        asil = kimlik.parola_hatasi
        kimlik.parola_hatasi = lambda p, tc="": asil(p + "a1", tc) if isinstance(p, str) and len(p) >= 8 else asil(p, tc)
    elif ad == "kayit_siniri_yok":
        servis.AlimServisi.KENDI_KAYIT_SINIRI = (10**9, 10)
    elif ad == "fiyat_baska_gune":
        asil = servis.AlimServisi.fiyat_gir

        def fiyat_gir(self, kim, f, gun=None):
            yeni = asil(self, kim, f, gun)
            for t in self.depo.teslimatlar(durum=durum.FIYAT_BEKLIYOR):
                self._fiyatla(t, yeni, t["an_dolu"])
                self.depo.teslimat_kaydet(t)
            return yeni
        servis.AlimServisi.fiyat_gir = fiyat_gir
    elif ad == "fiyat_duzeltme_odenmisi_degistirir":
        asil = servis.AlimServisi.fiyat_duzelt

        def fiyat_duzelt(self, kim, fid, f, g):
            yeni = asil(self, kim, fid, f, g)
            for t in self.depo.teslimatlar(durum=durum.ODENDI):
                if t.get("fiyat_id") == fid:
                    self._fiyatla(t, yeni, t["an_fiyat"])
                    t["durum"] = durum.ODENDI
                    self.depo.teslimat_kaydet(t)
            return yeni
        servis.AlimServisi.fiyat_duzelt = fiyat_duzelt
    elif ad == "kesinti_teslimat_oraniyla":
        odeme.birlesik = lambda eski, guncel: eski
    elif ad == "avans_onaysiz":
        asil = servis.AlimServisi.avans_talep

        def avans_talep(self, kim, uid, tutar):
            talep = asil(self, kim, uid, tutar)
            self.depo.avans_ekle(uid, tutar, self.saat.simdi(), "Avans", kim["ad"])
            return talep
        servis.AlimServisi.avans_talep = avans_talep
    elif ad == "gerekce_aranmiyor":
        servis.AlimServisi._gerekce = staticmethod(lambda metin, ne: " ".join(str(metin or "").split()) or "-")
    elif ad == "duzeltme_odeme_sonrasi":
        durum.IZIN[durum.ODEME_HAZIR] = durum.IZIN[durum.ODEME_HAZIR] | {"duzeltme"}
    elif ad == "yabanci_dusulmez":
        kalite.yabanci_dusumu = lambda net, oran: 0.0
    elif ad == "iban_maskesiz":
        m("baglastiricilar.http_api").IBAN_GOREN = {"kantarci", "eksper", "muhasebe", "yonetici", "uretici"}
    elif ad == "kilit_bir_dakika":
        from datetime import timedelta
        asil = kimlik.hatali_deneme

        def hatali(k, simdi, g):
            n, bitis = asil(k, simdi, g)
            return (n, simdi + timedelta(minutes=1) if bitis else None)
        kimlik.hatali_deneme = hatali
    elif ad == "pasif_tartim_alir":
        servis.AlimServisi._aktif_uretici = lambda self, uid: self._uretici(uid)
    elif ad == "iban_kimliksiz_degisir":
        asil = servis.AlimServisi.uretici_guncelle
        servis.AlimServisi.uretici_guncelle = lambda self, kim, uid, d, g="", kg=False: asil(self, kim, uid, d, g, True)
    elif ad == "iban_odeme_beklerken_degisir":
        asil = servis.AlimServisi.uretici_guncelle

        def guncelle(self, *a, **k):
            eski = self.depo.odemeler
            self.depo.odemeler = lambda uid=None, durum=None: [] if durum == "Hazırlandı" else eski(uid, durum)
            try:
                return asil(self, *a, **k)
            finally:
                del self.depo.odemeler
        servis.AlimServisi.uretici_guncelle = guncelle
    elif ad == "islemli_uretici_silinir":
        m("baglastiricilar.sqlite_depo").SqliteDepo.uretici_kayit_sayisi = lambda self, uid: 0
    elif ad == "kapali_hesap_girer":
        Depo = m("baglastiricilar.sqlite_depo").SqliteDepo
        asil = Depo.kullanici_getir
        Depo.kullanici_getir = lambda self, ka: (lambda k: k and {**k, "aktif": True})(asil(self, ka))
    elif ad == "rol_degisikligi_gec":
        asil = servis.AlimServisi.oturum_kullanicisi
        servis.AlimServisi.oturum_kullanicisi = lambda self, kim: asil(self, kim) and kim
    elif ad == "personel_yetkisi_acik":
        kimlik.YETKI["personel_yonet"] = {"muhasebe", "yonetici"}
    elif ad == "parola_sifirlama_kilit_acmaz":
        Depo = m("baglastiricilar.sqlite_depo").SqliteDepo
        asil = Depo.kullanici_guncelle

        def guncelle(self, ka, **al):
            if "tuz" in al:
                al.pop("hatali", None); al.pop("kilit_bitis", None)
            return asil(self, ka, **al)
        Depo.kullanici_guncelle = guncelle
    elif ad == "telefonu_herkes_degil":
        kimlik.YETKI["uretici_duzenle"] = {"yonetici"}
    elif ad == "yabanci_siniri_yok":
        kalite.yabanci_dogrula = lambda y: None
    elif ad == "teslim_eden_denetlenmiyor":
        asil = servis.AlimServisi.tartim_baslat

        def tartim_baslat(self, kim, uid, dolu, teslim_eden="", elle_gerekce=""):
            t = asil(self, kim, uid, dolu, "", elle_gerekce)
            if teslim_eden:
                t["teslim_eden"] = teslim_eden
                self.depo.teslimat_kaydet(t)
            return t
        servis.AlimServisi.tartim_baslat = tartim_baslat
    elif ad == "gecmis_gune_ikinci_fiyat":
        asil = servis.AlimServisi.fiyat_gir

        def fiyat_gir(self, kim, fiyatlar, gun=None):
            self.depo.gunun_fiyatlari = lambda g: []
            try:
                return asil(self, kim, fiyatlar, gun)
            finally:
                del self.depo.gunun_fiyatlari
        servis.AlimServisi.fiyat_gir = fiyat_gir
    elif ad == "gelecek_gune_fiyat":
        from datetime import datetime as _dt
        asil = servis.AlimServisi.fiyat_gir

        def fiyat_gir(self, kim, fiyatlar, gun=None):
            if not gun:
                return asil(self, kim, fiyatlar, gun)
            self.saat.simdi = lambda: _dt(2099, 1, 1)
            try:
                return asil(self, kim, fiyatlar, gun)
            finally:
                del self.saat.simdi
        servis.AlimServisi.fiyat_gir = fiyat_gir
    elif ad == "avans_bekleyen_sayilmaz":
        depo.SqliteDepo.bekleyen_avans = lambda self, uid: 0
    elif ad == "avans_onayda_tavan_yok":
        asil = servis.AlimServisi.avans_onayla

        def avans_onayla(self, kim, talep_id):
            kontrol = hesap.avans_kontrol
            hesap.avans_kontrol = lambda *a, **k: None
            try:
                return asil(self, kim, talep_id)
            finally:
                hesap.avans_kontrol = kontrol
        servis.AlimServisi.avans_onayla = avans_onayla
    elif ad == "duzeltme_yeniden_hesaplamaz":
        asil = servis.AlimServisi.duzeltme

        def duzeltme(self, kim, tid, degisiklik, gerekce):
            once = dict(self.depo.teslimat_getir(tid) or {})
            t = asil(self, kim, tid, degisiklik, gerekce)
            for k in ("sinif", "nem_dusum", "yabanci_dusum", "kg", "tutar"):
                t[k] = once.get(k)
            if once.get("durum"):
                t["durum"] = once["durum"]
            self.depo.teslimat_kaydet(t)
            return t
        servis.AlimServisi.duzeltme = duzeltme
    elif ad == "iptal_stokta_kalir":
        srp = m("cekirdek.stok_rapor")
        srp.KABUL = set(srp.KABUL) | {durum.IPTAL}
    elif ad == "cks_kontrolu_yok":
        m("cekirdek.uretici").cks_hatasi = lambda c: None
    elif ad == "parola_eski_sorulmaz":
        asil = servis.AlimServisi.parola_degistir

        def parola_degistir(self, kim, eski, yeni):
            dogru = kimlik.parola_dogru_mu
            kimlik.parola_dogru_mu = lambda *a: True
            try:
                return asil(self, kim, eski, yeni)
            finally:
                kimlik.parola_dogru_mu = dogru
        servis.AlimServisi.parola_degistir = parola_degistir
    elif ad == "uretici_baskasina_itiraz":
        asil = servis.AlimServisi._uretici_itirazi

        def itiraz(self, kim, tid, not_):
            t = self.depo.teslimat_getir(tid)
            return asil(self, {**kim, "uretici_id": t["uretici_id"]} if t else kim, tid, not_)
        servis.AlimServisi._uretici_itirazi = itiraz
    elif ad == "uretici_itiraz_sinirsiz":
        asil = servis.AlimServisi._uretici_itirazi

        def itiraz(self, kim, tid, not_):
            self.depo.denetim = lambda ref=None, limit=200: []
            try:
                return asil(self, kim, tid, not_)
            finally:
                del self.depo.denetim
        servis.AlimServisi._uretici_itirazi = itiraz
    elif ad == "baskasinin_satisini_reddeder":
        asil = servis.AlimServisi.satis_reddet

        def satis_reddet(self, kim, tid, neden=""):
            t = self.depo.teslimat_getir(tid)
            return asil(self, {**kim, "uretici_id": t["uretici_id"]} if (t and kim) else kim, tid, neden)
        servis.AlimServisi.satis_reddet = satis_reddet
    elif ad == "satis_ret_odeme_hazirken":
        durum.IZIN[durum.ODEME_HAZIR] = durum.IZIN[durum.ODEME_HAZIR] | {"satis_ret"}
    elif ad == "baskasinin_odemesini_reddeder":
        asil = servis.AlimServisi.odeme_reddet

        def odeme_reddet(self, kim, no, neden=""):
            o = self.depo.odeme_getir(no)
            if kim and kim["rol"] == "uretici" and o:
                kim = {**kim, "uretici_id": o["uid"]}
            return asil(self, kim, no, neden)
        servis.AlimServisi.odeme_reddet = odeme_reddet
    elif ad == "kantar_siniri_dahil_degil":
        asil = tartim.dolu_dogrula
        tartim.dolu_dogrula = lambda d, a: asil(d, {**a, "kantar_azami_kg": a["kantar_azami_kg"] - 0.05})
