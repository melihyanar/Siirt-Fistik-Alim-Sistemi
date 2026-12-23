# Siirt Fıstığı Alım ve Üretici Ödeme Sistemi

BMH-405 Yazılım Mühendisliği dönem projesi. Kantar tartımından banka ödemesine kadar
fıstık alımını yöneten web uygulaması. Yalnızca Python ile çalışır, ek paket gerekmez.

## Çalıştırma (kendi bilgisayarınızda)

1. Python 3.9 ya da üstünü kurun (python.org). Windows'ta kurulumda **"Add python.exe to PATH"** kutusunu işaretleyin.
2. **Windows:** `BASLAT_Windows.bat` dosyasına çift tıklayın.
   **Mac:** `BASLAT_Mac.command` dosyasına çift tıklayın (ilk seferde sağ tık → Aç).
3. Tarayıcıda http://127.0.0.1:8765 açılır. Siyah pencere açık kaldıkça site çalışır.

Aynı Wi-Fi'deki telefondan açmak için: `python -m fistik --ornek-veri --host 0.0.0.0`,
sonra telefonda `http://<bilgisayarın-IP-adresi>:8765`.

Baştan başlamak için `fistik_sunucu/fistik.db` dosyasını silin.

### Gerçek kullanım (örnek veri olmadan)

Örnek veri olmadan hiç hesap yoktur. İlk yönetici hesabını bir kez komut satırından açın,
sonra sunucuyu başlatıp bu hesapla girin; diğer personeli Personel ekranından ekleyin:

```
cd fistik_sunucu
python -m fistik --ilk-yonetici      # kullanıcı adı, ad soyad ve parola sorar
python -m fistik                     # örnek verisiz başlatır
```

Windows'ta aynı işi `ILK_YONETICIYI_OLUSTUR_Windows.bat` yapar. Etkin bir yönetici varken bu komut ikinci bir yönetici açmaz.

## Gösterim hesapları (yalnızca `--ornek-veri` ile)

| Rol | Kullanıcı | Parola | Ne yapar |
| --- | --- | --- | --- |
| Kantarcı | `kantarci` | `Kantar-2026` | Üretici kaydı, dolu ve boş tartım, tartılırken iptal |
| Eksper | `eksper` | `Eksper-2026` | Nem ve çıtlak ölçümü, itiraz |
| Muhasebe | `muhasebe` | `Muhasebe-2026` | Avans talebi, ödeme hazırlama, stok çıkışı |
| Yönetici | `yonetici` | `Yonetici-2026` | Fiyat ve fiyat düzeltme, kurallar, avans ve ödeme onayı, fiş düzeltme ve iptal |
| Üretici | `U-001` … `U-016` | `Uretici-2026` | Kendi fişleri, ödemeleri, avansı |

Giriş sayfasında bu hesaplara dokununca bilgiler kendiliğinden dolar. Panelin sağ üstündeki
**+1 saat / +1 gün** düğmeleri gösterim saatini ileri alır (fiyat kilidini göstermek için).

## Sitede neler var

- **Ana sayfa:** günün A/B/C fiyatları, canlı fiş hesaplayıcı, kesintiler ve kurallar.
- **Panel:** rolüne göre menü. Özet (bekleyen işler), Kantar (büyük tartı ekranı), Kalite (canlı sınıf önizlemesi), Teslimatlar (fiş ve işlem geçmişi), Üreticiler, Üretici kaydı (kantarcı ve yönetici; ad soyad, T.C. no, IBAN ve telefon yazarken denetlenir, kurallar listede tek tek işaretlenir), Ödemeler (hazırla → onayla), Fiyat ve kurallar, Depo ve rapor, Personel (yönetici: ekle, düzenle, kapat, parola sıfırla), İşlem günlüğü. Üretici kartında bilgileri düzelt, pasife al, kaydı sil, parola sıfırla. Herkes için Parolamı değiştir.
- **Üretici dökümü:** fişler, ödemeler, avans; her fişin altında **Kalite sonucuna itiraz et** (ödeme hazırlanana kadar, fiş başına bir kez, gerekçeyle) ve **Satışı reddet** (fiyatı ya da sınıfı kabul etmezse; fiş iptal olur, mal geri verilir); onay bekleyen ödemesinde **Ödemeyi reddet**.
- **Yazdırma (A4):** kantar fişi, ödeme dökümü (imza alanlarıyla), üretici hesap dökümü, gün sonu raporu. Tarayıcının yazdır penceresi açılır; PDF olarak da kaydedilebilir.
- **Üretici dökümü:** üreticinin kendi kantar fişleri ve ödeme makbuzları.
- **Kayıt ol:** giriş sayfasındaki Üretici sekmesinden üretici kendini kaydeder ve parolasını kendisi seçer. Bu kayıtlar personel ekranlarında "Kendi kaydı" diye işaretlenir; kimlik ilk teslimatta kantarda görülür. Art arda çok kayıt denemesi (10 dakikada 10'dan fazla) geri çevrilir.

## Kurallar (örnek; müşteriyle teyit edilecek)

| Kural | Değer |
| --- | --- |
| Dara | Çuval başına 0,5 kg |
| Kantar sınırı | 30.000 kg |
| Nem | %7 üstündeki fazlalık ağırlıktan düşülür; %15 üstü alınmaz |
| Sınıf | Çıtlak ≥ %85 → A, ≥ %75 → B, altı → C |
| Fiyat | Dolu tartım anındaki günlük fiyat; yoksa "Fiyat bekliyor" ve o günün fiyatı girilince fiyatlanır. Geçmiş güne fiyat yalnızca o gün fiyatsız kaldıysa girilir; yanlış fiyat gerekçeyle düzeltilir, ödenmemiş teslimatlar yeniden hesaplanır |
| Yabancı madde | Eksper % olarak girer; net ağırlıktan o oranda düşülür |
| Kesintiler (brütten ayrı ayrı) | Stopaj %2 ve Bağ-Kur %1 (yalnızca müstahsil), borsa tescil payı %0,2 (herkes); yasal oranlar ödeme günündeki orandır |
| Avans | Ödenmemiş hakedişin en fazla %50'si, eksi açık ve onay bekleyen avans; talep eden onaylayamaz |
| Ödeme | Muhasebe hazırlar, yönetici onaylar; hazırlayan onaylayamaz |
| Kural değişikliği | Dara, nem ve sınıf kuralları yalnızca sonraki tartımlara uygulanır |
| Düzeltme ve iptal | Ödeme hazırlanana kadar yalnızca yönetici, gerekçe yazarak; eski değerler günlükte kalır |
| Elle tartım | Kantar arızalıysa gerekçeyle girilir, fişte "Ağırlık elle girildi" yazar |
| IBAN | Kantarcı ve eksper maskeli görür; değişikliği yalnızca yönetici, kimlik görülerek ve gerekçeyle yapar; onay bekleyen ödeme varken değişmez |
| Kayıt silme | Yalnızca hiç işlemi olmayan üretici kaydı silinir; diğerleri pasife alınır (yeni tartım ve avans yok). Personel hesabı silinmez, kapatılır |

Örnek fiş: 2.000 / 1.000 kg, 20 çuval, nem %9, çıtlak %88, A 400 TL, müstahsil → hakediş **375.661,44 TL**.

## Güvenlik

Parolalar tuzlanmış PBKDF2-SHA256 özeti olarak saklanır. 5 hatalı denemede hesap 5 dakika kilitlenir.
Oturum çerezi HttpOnly ve SameSite=Strict'tir. Her işlem rol yetkisiyle kontrol edilir ve
yapan kişinin adıyla, veritabanı tetikleyicileriyle korunan silinemez bir günlüğe yazılır.
Gösterim parolaları herkese açıktır; gerçek kullanımda `--ornek-veri` kullanmayın.

**Sınırlar:** Sunucu HTTPS değil, düz HTTP konuşur. Varsayılan olarak yalnızca aynı bilgisayardan
(127.0.0.1) erişilir; `--host 0.0.0.0` ile telefona açıldığında parolalar yerel ağda şifresiz gider.
Gerçek kurulumda önüne HTTPS sağlayan bir ters vekil (ör. Caddy, nginx) konmalıdır.
Veritabanı tek dosyadır (`fistik.db`); sunucu kapalıyken bu dosyanın kopyası alınarak yedeklenir.

## Testler

```
pip install pytest
python hepsini_test_et.py              # 27 birim + 292 kabul testi, gerçek sunucuya karşı
cd dogrulama_paketi && python mutasyon.py   # 77 bozuk sürüm, 77'si yakalanıyor
```

## Klasörler

```
fistik_sunucu/fistik/cekirdek/       iş kuralları (saf Python, dış bağımlılık yok)
fistik_sunucu/fistik/uygulama/       servis: yetki, işlem, kayıt
fistik_sunucu/fistik/baglastiricilar/ SQLite, HTTP API, saat, banka CSV
fistik_sunucu/arayuz/index.html      web sitesi (tek dosya)
fistik_sunucu/tests/                 birim testleri
dogrulama_paketi/                    kabul testleri, Gherkin, bozuk sürümler
```

## HTTP API (özet)

Herkese açık: `GET /saglik`, `GET /ayarlar`, `GET /ozet`, `GET /fiyatlar/bugun`, `POST /hesap-onizleme`, `POST /giris`, `POST /cikis`.
Girişli: `/ureticiler`, `/teslimatlar` (+ `/bos-tartim`, `/kalite`, `/iptal`, `/itiraz`, `/itiraz-sonucu`, `/denetim`),
`/fiyatlar` (+ `gun`, `/{n}/duzeltme`), `/teslimatlar/{id}/duzeltme`, `/avans-talepleri` (+ `/{n}/onay`, `/{n}/ret`), `/ayarlar`, `/ureticiler/{id}/avans`, `/ureticiler/{id}/odemeler`, `/odemeler/{no}/onay`, `/odemeler/{no}/ret`,
`/ureticiler/{id}/duzenle`, `/pasif`, `/etkin`, `/sil`, `/parola-sifirla`, `/personel` (+ `/{ad}/duzenle`, `/parola-sifirla`, `/kilit-ac`), `/parola`,
`/stok`, `/raporlar/gunluk/{gün}`, `/denetim`, `/dokum`. Para alanları kuruş cinsinden tamsayıdır.
