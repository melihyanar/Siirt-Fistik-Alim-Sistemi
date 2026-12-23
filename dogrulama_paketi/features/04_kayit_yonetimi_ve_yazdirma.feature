# language: tr
# Kaynak: B-42, kayıt yönetimi · Testler: test_kayit_yonetimi.py

Özellik: Kayıt düzeltme, pasife alma, silme ve personel yönetimi
  Kayıtlar düzeltilir ama iz bırakır; para kaydı olan hiçbir şey silinmez.

  Senaryo: Telefonu kantarcı da düzeltir, IBAN'ı yalnızca yönetici değiştirir
    Diyelim ki U-001'in telefonu yanlış yazılmış
    O zaman kantarcı telefonu düzeltebilir
    Ama IBAN değişikliğini yalnızca yönetici, gerekçe yazarak yapar
    Ve üreticinin kimliği görülmeden IBAN değişmez

  Senaryo: Onay bekleyen ödeme varken IBAN değişmez
    Diyelim ki U-004 için ödeme hazırlandı ve onay bekliyor
    Eğer ki yönetici IBAN'ı değiştirmeye çalışırsa
    O zaman istek reddedilir ve para eski hesaba gitmez

  Senaryo: Pasif üreticiye tartım ve avans yapılmaz, açık ödemesi sürer
    Diyelim ki U-002 kooperatiften ayrıldı ve pasife alındı
    O zaman kantarda seçilemez ve avans talep edilemez
    Ama fiyatlanmış teslimatlarının ödemesi yapılabilir

  Senaryo: Yalnızca işlemi olmayan kayıt silinir
    Diyelim ki aynı üretici yanlışlıkla iki kez kaydedildi ve ikinci kaydın hiç teslimatı yok
    O zaman yönetici gerekçe yazarak ikinci kaydı siler
    Ama teslimatı olan üreticinin kaydı silinemez; pasife alınır

  Senaryo: Kapatılan personel hesabı hemen dışarı düşer
    Diyelim ki eksper oturum açmış
    Eğer ki yönetici eksperin hesabını kapatırsa
    O zaman eksperin sonraki isteği reddedilir
    Ve eksper yeniden giriş yapamaz

  Senaryo: Kimse kendi hesabını kapatamaz, kendi rolünü değiştiremez
    Diyelim ki tek yönetici Elif Doğan
    O zaman kendi hesabını kapatamaz ve rolünü değiştiremez

  Senaryo: Parola sıfırlanınca kilit açılır
    Diyelim ki kantarcı 5 kez yanlış parola girdi ve hesabı kilitlendi
    Eğer ki yönetici parolasını sıfırlarsa
    O zaman kantarcı yeni parolayla hemen girebilir
