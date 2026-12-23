"""Gösterim ve test için personel hesapları ve örnek veriler.

Tüm kişiler, T.C. kimlik numaraları ve IBAN'lar uydurmadır. Gerçek kullanımda
--ornek-veri ve --test-modu seçeneklerini AÇMAYIN: bu parolalar herkesçe bilinir."""

PERSONEL = [
    # kullanıcı adı, parola, ad, rol
    ("kantarci", "Kantar-2026", "Emre Yılmaz", "kantarci"),
    ("eksper", "Eksper-2026", "Selin Aydın", "eksper"),
    ("muhasebe", "Muhasebe-2026", "Burak Koç", "muhasebe"),
    ("yonetici", "Yonetici-2026", "Elif Doğan", "yonetici"),
]
URETICI_PAROLA = "Uretici-2026"

# Ad (birden fazla ön ad, hepsi farklı soyadlı), T.C.'nin ilk 9 hanesi, banka kodu, telefon, müstahsil mi.
# Sıra önemlidir: ilk dördü aşağıdaki örnek işlemlerde kullanılır.
URETICILER = [
    ("İsmail Muhammed Sait Aktaş", "284019375", 10, "0555 010 20 30", True),
    ("Fatma Zehra Demirci", "351907264", 62, "0555 010 20 31", True),
    ("Abdulkadir Hasan Kayalı", "193846572", 111, "0555 010 20 32", True),
    ("Siirt Tarım Ltd.", "460275839", 46, "0484 010 20 33", False),
    ("Mehmet Emin Yıldırım", "275318406", 12, "0532 410 11 01", True),
    ("Ayşe Nur Bozkurt", "362947150", 15, "0533 410 11 02", True),
    ("Muhammed Ali Erdem", "418259367", 64, "0535 410 11 03", True),
    ("Halil İbrahim Öztürk", "529316748", 67, "0536 410 11 04", True),
    ("Hatice Kübra Şahin", "136482597", 10, "0537 410 11 05", True),
    ("Abdullah Bahattin Tekin", "247593618", 12, "0538 410 11 06", True),
    ("Zeynep Sena Arslan", "358614729", 62, "0539 410 11 07", True),
    ("Ahmet Faruk Çelik", "469725831", 15, "0541 410 11 08", True),
    ("Mustafa Kemal Güneşli", "571836942", 64, "0542 410 11 09", True),
    ("Emine Gül Karataş", "182947356", 46, "0543 410 11 10", True),
    ("Yusuf Ziya Aydemir", "293158467", 67, "0544 410 11 11", True),
    ("Kurtalan Fıstık Kooperatifi", "314269578", 10, "0484 410 11 12", False),
]


def _tc(dokuz):
    d = [int(c) for c in dokuz]
    d10 = ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10
    return dokuz + str(d10) + str((sum(d) + d10) % 10)


def _iban(yirmiiki):
    sayi = "".join(str(ord(c) - 55) if c.isalpha() else c for c in yirmiiki + "TR00")
    return f"TR{98 - int(sayi) % 97:02d}{yirmiiki}"


def personel_tohumla(servis):
    for ka, parola, ad, rol in PERSONEL:
        if not servis.depo.kullanici_getir(ka):
            servis.kullanici_olustur(ka, ad, rol, parola)


_PAROLA_ONBELLEK = {}  # parola özeti → örnek parola mı (her özet bir kez hesaplanır)


def gosterim_hesaplari(servis=None):
    """Giriş sayfasındaki kısayollar. Üreticiler veritabanından okunur: etkin olan ve parolası hâlâ
    gösterim parolası olan her üretici listelenir (kim kaydetmiş olursa olsun)."""
    hesaplar = [{"kullaniciAdi": ka, "parola": p, "ad": ad, "rol": rol} for ka, p, ad, rol in PERSONEL]
    if servis is None:
        hesaplar.append({"kullaniciAdi": "U-001", "parola": URETICI_PAROLA, "ad": URETICILER[0][0], "rol": "uretici"})
        return hesaplar
    from .cekirdek import kimlik
    tur = servis.guvenlik["pbkdf2_tur"]
    for u in servis.depo.ureticiler():
        k = servis.depo.kullanici_getir(u["id"])
        if not (u.get("aktif", True) and k and k.get("aktif", True)):
            continue
        if k["ozet"] not in _PAROLA_ONBELLEK:
            _PAROLA_ONBELLEK[k["ozet"]] = kimlik.parola_dogru_mu(URETICI_PAROLA, k["tuz"], k["ozet"], tur)
        if _PAROLA_ONBELLEK[k["ozet"]]:
            hesaplar.append({"kullaniciAdi": u["id"], "parola": URETICI_PAROLA, "ad": u["ad"], "rol": "uretici",
                             "mustahsil": u["mustahsil"]})
    return hesaplar


ESKI_ORNEK_ADLAR = {"Mehmet Yıldız", "Ayşe Demir", "Hasan Kaya"}  # önceki sürümün örnek üreticileri


def ornek_guncelle(servis):
    """Önceki sürümün örnek verisiyle açılmış veritabanını sıfırlamadan yükseltir: eski örnek
    üreticilere yeni adlarını verir, eksik örnek üreticileri ekler ve onlara birer teslimat açar.
    Kişinin kendi girdiği kayıtlara dokunmaz. Döner: eklenen üretici sayısı."""
    try:
        k = {ka: servis.giris(ka, p) for ka, p, _, _ in PERSONEL}
    except Exception:
        return 0  # gösterim parolaları değiştirilmiş: dokunma
    kan, eks, yon = k["kantarci"], k["eksper"], k["yonetici"]
    depo = servis.depo
    var = {u["tc"]: u for u in depo.ureticiler()}
    adlar = {u["ad"] for u in var.values()}
    yeni = []
    for ad, b, banka, tel, must in URETICILER:
        u = var.get(_tc(b))
        if u:
            if u["ad"] != ad and u["ad"] in ESKI_ORNEK_ADLAR:
                with depo.islem():
                    depo.uretici_guncelle(u["id"], ad=ad)
                    depo.kullanici_guncelle(u["id"], ad=ad)
                    depo.denetim_ekle(servis.saat.simdi(), f"{u['id']} · örnek veri yükseltildi: {u['ad']} → {ad}", u["id"], "Sistem")
            continue
        if ad in adlar:
            continue
        yeni.append(servis.uretici_kaydet(kan, ad, _tc(b), _iban(f"{banka:05d}0{int(b) * 7919 % 10**16:016d}"), tel,
                                          must, URETICI_PAROLA)["id"])
    if not yeni:
        return 0
    if not servis.bugunun_fiyati():
        servis.fiyat_gir(yon, {"A": 40000, "B": 35000, "C": 28000})
    for uid, (dolu, bos, cuval, nem, citlak) in zip(yeni, ORNEK_TESLIMATLAR):
        t = servis.tartim_baslat(kan, uid, dolu)["id"]
        servis.tartim_tamamla(kan, t, bos, cuval)
        servis.kalite_gir(eks, t, nem, citlak)
    return len(yeni)


# U-005 … U-012'nin örnek teslimatları: dolu, boş, çuval, nem, çıtlak
ORNEK_TESLIMATLAR = [(1850, 1120, 14, 6.8, 87), (2420, 1210, 24, 8.2, 81), (3180, 1240, 38, 7.4, 92), (1560, 1090, 9, 9.6, 73),
                     (2900, 1300, 31, 7.0, 85), (2050, 1150, 18, 10.4, 77), (3620, 1410, 44, 6.2, 89), (1730, 1100, 12, 8.8, 84)]


def yukle(servis):
    """Veritabanı boşsa örnek bir sezon günü yükler; önceki sürümün örnek verisi varsa yükseltir."""
    personel_tohumla(servis)
    if servis.depo.ureticiler():
        n = ornek_guncelle(servis)
        if n:
            print(f"Örnek veriler yükseltildi: {n} yeni örnek üretici eklendi.")
        return False
    k = {ka: servis.giris(ka, p) for ka, p, _, _ in PERSONEL}
    kan, eks, muh, yon = k["kantarci"], k["eksper"], k["muhasebe"], k["yonetici"]
    u = [servis.uretici_kaydet(kan, ad, _tc(b), _iban(f"{banka:05d}0{int(b) * 7919 % 10**16:016d}"), tel, must,
                               URETICI_PAROLA)["id"]
         for ad, b, banka, tel, must in URETICILER]
    servis.fiyat_gir(yon, {"A": 40000, "B": 35000, "C": 28000})

    def teslimat(uid, dolu, bos, cuval, nem, citlak, yabanci=0, teslim_eden=""):
        t = servis.tartim_baslat(kan, uid, dolu, teslim_eden)["id"]
        if bos is None:
            return t
        servis.tartim_tamamla(kan, t, bos, cuval)
        if nem is not None:
            servis.kalite_gir(eks, t, nem, citlak, yabanci)
        return t

    teslimat(u[0], 2240, 1220, 20, 9.0, 88)       # A, nem düşümü
    teslimat(u[1], 2610, 1180, 28, 7.0, 79, 1.5, "Ali Osman Demirci")  # B, yabancı madde, oğlu getirdi
    teslimat(u[3], 4350, 1650, 54, 6.5, 91)       # A, müstahsil değil
    teslimat(u[0], 1900, 1160, 15, 16.2, 86)      # nem %15 üstü: ret
    for i, (dolu, bos, cuval, nem, citlak) in zip(range(4, 12), ORNEK_TESLIMATLAR):
        teslimat(u[i], dolu, bos, cuval, nem, citlak)
    servis.odeme_hazirla(muh, u[0])
    servis.odeme_onayla(yon, "M-0001")
    talep = servis.avans_talep(muh, u[1], 10_000_000)       # avans: muhasebe talep eder,
    servis.avans_onayla(yon, talep["id"])                   # yönetici onaylar (B-41)
    servis.odeme_hazirla(muh, u[3])                # yönetici onayı bekliyor
    servis.avans_talep(muh, u[1], 2_000_000)       # yönetici onayı bekleyen avans talebi
    teslimat(u[2], 2950, 1190, 32, None, None)     # numune bekliyor
    teslimat(u[1], 2700, None, None, None, None)   # boş tartım bekliyor
    return True
