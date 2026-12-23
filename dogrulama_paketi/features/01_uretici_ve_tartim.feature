# language: tr
# Kaynak: H1–H2 gereksinimleri · Testler: tests/test_kabul_kriterleri.py (Üretici kaydı, Tartım)
# Sayılar örnek kurallardır; müşteri cevaplarıyla teyit edilmelidir.

Özellik: Üretici kaydı ve kantar tartımı
  Kantarcı üreticiyi kaydeder, aracı dolu ve boş tartar,
  böylece ödeme doğru kişiye ve tartışmasız bir net ağırlık üzerinden yapılır.

  Senaryo: Geçerli bilgilerle üretici kaydedilir ve ilk parola verilir
    Diyelim ki "Mehmet Yıldız" kayıtlı değil
    Eğer ki kantarcı geçerli bir T.C. no ve geçerli bir TR IBAN ile kayıt yaparsa
    O zaman üretici "U-" ile başlayan bir numara alır
    Ve üreticinin döküm sayfası için ilk parolası bir kez gösterilir

  Senaryo: Aynı T.C. no ikinci kez kaydedilemez
    Diyelim ki bir T.C. no ile kayıtlı bir üretici var
    Eğer ki aynı T.C. no ile yeni kayıt istenirse
    O zaman istek reddedilir
    Ve üretici sayısı değişmez

  Senaryo: Kontrol hanesi tutmayan T.C. no ve IBAN reddedilir
    Eğer ki T.C. no'nun son hanesi yanlışsa ya da IBAN mod-97 kontrolünden geçmezse
    O zaman kayıt reddedilir

  Senaryo taslağı: Kurallara uymayan kayıt reddedilir ve üretici sayısı değişmez
    Eğer ki kantarcı <alan> alanına "<değer>" yazarak kayıt yaparsa
    O zaman kayıt reddedilir
    Ve hangi kuralın tutmadığını söyleyen bir mesaj döner

    Örnekler:
      | alan     | değer                 | neden                                   |
      | ad soyad | Mehmet                | tek kelime                              |
      | ad soyad | Ali <b>Veli</b>       | izin verilmeyen karakter                |
      | ad soyad | 81 karakterlik bir ad | en çok 80 karakter                      |
      | T.C. no  | 0 ile başlayan 11 hane | T.C. no 0 ile başlamaz                 |
      | IBAN     | 10. karakteri 1 olan  | banka kodundan sonraki hane 0 olmalı    |
      | telefon  | 555 123               | 10 haneli Türkiye numarası değil        |
      | telefon  | 0655 123 45 67        | ilk hane 2, 3, 4 ya da 5 olmalı         |

  Senaryo taslağı: Telefon tek biçimde saklanır
    Eğer ki kantarcı telefon alanına "<yazılan>" yazarak kayıt yaparsa
    O zaman üreticinin telefonu "0555 123 45 67" olarak saklanır

    Örnekler:
      | yazılan           |
      | 05551234567       |
      | +90 555 123 45 67 |
      | (0555) 123-45-67  |

  Senaryo: Telefon boş bırakılabilir, IBAN boşluklu ve küçük harfle yazılabilir
    Eğer ki kantarcı telefonu boş bırakır ve IBAN'ı "tr12 0001 ..." biçiminde yazarsa
    O zaman kayıt kabul edilir
    Ve IBAN boşluksuz ve büyük harfle saklanır

  Senaryo: Üretici kendini kaydeder ve seçtiği parolayla girer
    Diyelim ki "Zeynep Arslan" kayıtlı değil
    Eğer ki giriş sayfasındaki "Kayıt ol" ile geçerli bilgiler ve "Fistik2026" parolasıyla kaydolursa
    O zaman "U-" ile başlayan bir numara alır ve bu parolayla giriş yapabilir
    Ve personel ekranlarında "Kendi kaydı" diye işaretli görünür

  Senaryo taslağı: Kendi kaydında zayıf parola reddedilir
    Eğer ki üretici "<parola>" parolasıyla kaydolmak isterse
    O zaman kayıt reddedilir ve üretici sayısı değişmez

    Örnekler:
      | parola       | neden                        |
      | Fistik1      | 8 karakterden kısa           |
      | fistikfistik | rakam yok                    |
      | 12345678     | harf yok                     |

  Senaryo: Kısa sürede çok fazla kendi kaydı yavaşlatılır
    Diyelim ki son 10 dakikada 10 kendi kaydı yapıldı
    Eğer ki 11. kayıt denenirse
    O zaman "birkaç dakika sonra yeniden deneyin" mesajı döner
    Ve 10 dakika geçince kayıt yeniden yapılabilir

  Senaryo: Çuval başına 0,5 kg dara düşülür
    Diyelim ki araç dolu 2.000 kg, boş 1.000 kg tartıldı
    Eğer ki 20 çuval girilirse
    O zaman net 990,0 kg olur

  Senaryo: Boş tartım dolu tartımdan büyük olamaz
    Eğer ki dolu 1.000 kg, boş 1.200 kg girilirse
    O zaman tartım reddedilir

  Taslak Senaryo: Kantar en fazla 30.000 kg tartar
    Eğer ki dolu tartım <kg> kg girilirse
    O zaman sonuç <sonuc> olur

    Örnekler:
      | kg     | sonuc  |
      | 30000  | kabul  |
      | 30001  | ret    |
