# language: tr
# Kaynak: H5–H6 · Testler: test_kabul_kriterleri.py (Avans, Ödeme, Stok, düzeltme), test_yetki.py

Özellik: Avans, dört gözle ödeme, stok ve rapor
  Muhasebe ödemeyi hazırlar, yönetici onaylar; hiçbir üretici
  hakedişinden fazla para almaz ve her işlem kimin yaptığıyla kaydedilir.

  Senaryo: Avans ödenmemiş hakedişin en fazla yarısıdır
    Diyelim ki üreticinin ödenmemiş hakedişi 100.000,00 TL, açık avansı yok
    Eğer ki 50.000,01 TL avans istenirse
    O zaman istek reddedilir
    Ve 50.000,00 TL avans talep edilebilir

  Senaryo: Avans talebi onaylanmadan verilmez
    Diyelim ki muhasebe 10.000,00 TL avans talebi oluşturdu
    O zaman açık avans değişmez ve talep "Bekliyor" görünür
    Eğer ki muhasebe kendi talebini onaylamaya çalışırsa
    O zaman istek reddedilir
    Ve yönetici onaylayınca açık avans 10.000,00 TL olur

  Senaryo: Ödeme hazırlanmadan önce yönetici düzeltir ya da iptal eder
    Diyelim ki teslimat "Fiyatlandı" durumunda
    Eğer ki kantarcı iptal etmeye çalışırsa
    O zaman istek reddedilir
    Ve yönetici gerekçe yazarak boş tartımı düzeltebilir ya da teslimatı iptal edebilir
    Ama ödemesi hazırlanmış teslimat düzeltilemez

  Senaryo: Hazırlanan ödeme yönetici onayı bekler
    Eğer ki muhasebe ödemeyi hazırlarsa
    O zaman teslimatlar "Ödeme hazırlandı" olur
    Ve ödeme yönetici onaylayana kadar bankaya gitmez

  Senaryo: Hazırlayan kişi onaylayamaz
    Diyelim ki ödemeyi muhasebe hazırladı
    Eğer ki aynı kişi onaylamaya çalışırsa
    O zaman istek reddedilir

  Senaryo: Onaylanan ödeme avansı mahsup eder
    Diyelim ki üreticinin 10.000,00 TL açık avansı var
    Eğer ki yönetici ödemeyi onaylarsa
    O zaman net ödeme avans kadar azalır, açık avans sıfırlanır
    Ve teslimatlar "Ödendi" olur

  Senaryo: Reddedilen ödemenin teslimatları yeniden ödenebilir
    Eğer ki yönetici ödemeyi gerekçeyle reddederse
    O zaman teslimatlar yeniden "Fiyatlandı" olur

  Senaryo: Aynı teslimat ikinci kez ödenemez
    Diyelim ki bir teslimat ödendi
    O zaman o teslimat yeni bir ödemeye girmez

  Senaryo: Stok çıkışı stoktan fazla olamaz
    Diyelim ki A sınıfı stok 970,2 kg
    Eğer ki 1.000 kg çıkış istenirse
    O zaman istek reddedilir

  Senaryo: Gece yarısını geçen teslimat tartıldığı güne yazılır
    Diyelim ki teslimat 5 Ekim 23:50'de tartıldı, 6 Ekim 00:10'da kalite girildi
    O zaman teslimat 5 Ekim raporunda görünür
    Ve 6 Ekim raporunda görünmez

  Senaryo: Üretici yalnızca kendi kayıtlarını görür
    Diyelim ki U-001 olarak giriş yapıldı
    Eğer ki U-002'nin teslimatı istenirse
    O zaman istek reddedilir

  Senaryo: Art arda 5 hatalı parola hesabı 5 dakika kilitler
    Eğer ki 5 kez yanlış parola girilirse
    O zaman 4. dakikada doğru parola da kabul edilmez
    Ve 5. dakikadan sonra doğru parola kabul edilir

  Senaryo: Üretici fiyatı kabul etmeyip satışı reddeder
    Diyelim ki üreticinin teslimatı "Fiyatlandı" ve ödemesi hazırlanmadı
    Eğer ki üretici gerekçe yazarak satışı reddederse
    O zaman teslimat "İptal edildi" olur, stoktan ve hakedişten düşer
    Ama ödemesi hazırlanmış teslimatın satışı reddedilemez
    Ve başka üreticinin satışı reddedilemez

  Senaryo: Üretici onay bekleyen ödemesini reddeder
    Diyelim ki üretici için ödeme hazırlandı ve yönetici onayı bekliyor
    Eğer ki üretici gerekçe yazarak ödemeyi reddederse
    O zaman ödeme "Reddedildi" olur ve teslimatlar yeniden "Fiyatlandı" olur
    Ama onaylanmış ödeme ya da başkasının ödemesi reddedilemez
