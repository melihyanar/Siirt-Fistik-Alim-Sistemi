# language: tr
# Kaynak: H3–H4 · Testler: tests/test_kabul_kriterleri.py (Kalite, Fiyat, Kesintiler)

Özellik: Kalite, sınıf, fiyat ve kesintiler
  Eksper nemi ve çıtlak oranını ölçer; fiyat tartım anında kilitlenir,
  böylece üretici fişindeki her kuruşun hangi kuraldan geldiğini görür.

  Senaryo: Nem %7'yi aşarsa fazlası kadar ağırlık düşülür
    Diyelim ki net 990,0 kg
    Eğer ki nem %9 ölçülürse
    O zaman 19,8 kg düşülür ve değerlenen ağırlık 970,2 kg olur

  Taslak Senaryo: Nem ret sınırı
    Eğer ki nem %<nem> ölçülürse
    O zaman teslimat <sonuc>

    Örnekler:
      | nem  | sonuc                         |
      | 15   | alınır                        |
      | 15,1 | "Reddedildi" olur, depoya girmez |

  Taslak Senaryo: Sınıf çıtlak oranına göre belirlenir
    Eğer ki çıtlak oranı %<citlak> ise
    O zaman sınıf <sinif> olur

    Örnekler:
      | citlak | sinif |
      | 85     | A     |
      | 84,9   | B     |
      | 75     | B     |
      | 74,9   | C     |

  Senaryo: Örnek fiş kuruşu kuruşuna
    Diyelim ki A fiyatı 400,00 TL/kg ve üretici müstahsil
    Eğer ki 2.000 / 1.000 kg, 20 çuval, nem %9, çıtlak %88 tartılırsa
    O zaman brüt tutar 388.080,00 TL olur
    Ve stopaj %2, Bağ-Kur %1, borsa payı %0,2 ayrı ayrı brütten düşülür
    Ve hakediş 375.661,44 TL olur

  Senaryo: Fiyat tartım anında kilitlenir
    Diyelim ki dolu tartım saat 09:00'da yapıldı, A fiyatı o an 400,00 TL
    Eğer ki 10:00'da yeni fiyat 420,00 TL açıklanır ve kalite sonra girilirse
    O zaman teslimat 400,00 TL ile fiyatlanır

  Senaryo: Fiyat yoksa teslimat bekler, ilk açıklanan fiyatla fiyatlanır
    Diyelim ki tartım anında açıklanmış fiyat yok
    Eğer ki kalite girilirse
    O zaman teslimat "Fiyat bekliyor" olur
    Ve yönetici o günün fiyatını girince "Fiyatlandı" olur

  Senaryo: Başka günün fiyatı bekleyen teslimata uygulanmaz
    Diyelim ki 23 Aralık'ta tartılan teslimat fiyat bekliyor
    Eğer ki 24 Aralık'ın fiyatı girilirse
    O zaman teslimat hâlâ "Fiyat bekliyor" kalır
    Ve 23 Aralık'a fiyat girilince fiyatlanır

  Senaryo: Yanlış girilen fiyat gerekçeyle düzeltilir
    Diyelim ki A fiyatı yanlışlıkla 40,00 TL girildi
    Eğer ki yönetici "Sıfır eksik" gerekçesiyle 400,00 TL'ye düzeltirse
    O zaman ödenmemiş teslimatlar 400,00 TL ile yeniden hesaplanır
    Ve ödemesi hazırlanmış teslimatlar değişmez

  Senaryo: Yabancı madde net ağırlıktan düşülür
    Diyelim ki net 1.000,0 kg, nem %7, yabancı madde %2
    O zaman 20,0 kg düşülür ve değerlenen ağırlık 980,0 kg olur

  Senaryo: Müstahsil olmayandan yalnızca borsa payı kesilir
    Diyelim ki üretici bir limited şirket
    O zaman fişte yalnızca %0,2 borsa tescil payı görünür

  Senaryo: Yasal kesinti oranı ödeme günündeki orandır
    Diyelim ki stopaj %2 iken bir teslimat tartıldı
    Eğer ki yönetici stopajı %4 yaparsa
    O zaman ödenmemiş teslimatın ödemesinde stopaj %4 olur

  Senaryo: Nem eşiği değişikliği yalnızca sonraki tartımlara uygulanır
    Diyelim ki nem eşiği %7 iken bir teslimat tartıldı
    Eğer ki yönetici eşiği %6 yaparsa
    O zaman o teslimatın kalitesi %7 eşiğiyle hesaplanır

  Senaryo: Tutar ve kesintiler kuruşa yarım yukarı yuvarlanır, aşağı kesilmez
    Diyelim ki A fiyatı 400,03 TL/kg ve değerlenen ağırlık 970,2 kg
    O zaman brüt tutar 388.109,11 TL olur (388.109,106 TL'den)
    Ve borsa payı 776,22 TL olur (776,218 TL'den)

  Senaryo: Üretici kendi fişinin kalite sonucuna itiraz eder
    Diyelim ki üreticinin teslimatı "Fiyatlandı" ve ödemesi hazırlanmadı
    Eğer ki üretici dökümünden gerekçe yazarak itiraz ederse
    O zaman teslimat "İtirazda" olur ve ödemesi hazırlanamaz
    Ve eksper yeni numuneyle sonucu girer
    Ama üretici aynı fişe ikinci kez itiraz edemez
    Ve başka üreticinin fişine itiraz edemez
