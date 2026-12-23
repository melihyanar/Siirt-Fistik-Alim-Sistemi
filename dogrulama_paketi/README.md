# Doğrulama paketi · Siirt Fıstığı Alım ve Üretici Ödeme Sistemi

BMH-405 dönem projesi. Testler sistemi dışarıdan, HTTP arayüzü (ya da aynı arayüzün
süreç içi kopyası) üzerinden sınar; içerideki fonksiyonları doğrudan çağırmaz.

## Ne var

| Dosya | İçerik |
| --- | --- |
| `features/*.feature` | Kabul kriterleri, Türkçe Gherkin (Diyelim ki / Eğer ki / O zaman) |
| `tests/test_kabul_kriterleri.py` | Kabul kriterlerinden türetilen testler, sınır değerleri dahil (30.000 kg, nem %15, çıtlak 85/75) |
| `tests/test_durum_gecisleri.py` | Durum makinesinin her izinli geçişi için olumlu, her yasak geçiş için olumsuz test. "?" hücreleri (müşteriye sorulacaklar) test edilmez, listelenir |
| `tests/test_yetki.py` | Rol × işlem matrisi, giriş yapmadan erişim, üretici yalıtımı, 5 hatalı denemede kilit |
| `tests/test_spesifikasyon_ornekleri.py` | Spesifikasyondaki örneklerin birebir sayı ve mesajlarla testi (K1.2, K2.1–K2.3, K5.1, K5.2) |
| `tests/test_izlenebilirlik.py` | Her kabul kriterinin (K1.1 … K8.2) hangi testlerle doğrulandığı tablosu; tablodaki her testin var olduğunu ve boş kriter kalmadığını denetler |
| `tests/test_degismezler.py` | D-1 … D-7 değişmezleri, 20 rastgele tohum × 45 işlem; "dokunulmayanlar" kontrolleri |
| `sistem/baglanti.py` | Testlerin sistemle konuştuğu tek yer. Arayüz değişirse yalnızca bu dosya değişir |
| `sistem/mutantlar.py` | Gerçek kodu bilerek bozan 77 sürüm |
| `mutasyon.py` | Paketi her bozuk sürüme karşı çalıştırır, yakalananları sayar |

## Çalıştırma

```
pip install pytest
python -m pytest -q tests                                  # sunucu açmadan, süreç içinde
HEDEF=http://127.0.0.1:8000 python -m pytest -q tests      # --test-modu ile açılmış sunucuya karşı
python mutasyon.py                                         # 77 bozuk sürüm denemesi
```

Ya da proje kökünde `python hepsini_test_et.py`: birim testleri, sonra sunucuyu test modunda açıp bu paketi ona karşı çalıştırır.

Son sonuç: 292 kabul testi geçiyor (süreç içi ve gerçek HTTP sunucusu), 77 bozuk sürümün 77'si yakalanıyor.

## Varsayımlar

- **Kurallar teyit edilmedi.** A/B/C sınıfları, nem %7 / %15, 0,5 kg dara, 30.000 kg, kesinti oranları (stopaj %2, Bağ-Kur %1, borsa %0,2) ve %50 avans tavanı örnek değerlerdir. Müşteri cevabı farklıysa `fistik_sunucu/fistik/ayarlar.py` ile testlerdeki beklenen değerler birlikte güncellenir.
- **Test saati.** Fiyat ve rapor testleri saati ayarlar (`/test/saat`, `/test/saat-ileri`, `/test/sifirla`). Bu uç noktalar yalnızca `--test-modu` ile açılan sunucuda vardır.
- **Para kuruş cinsinden tamsayıdır** (ADR-002).
- **Testleri kodu yazan kaynak yazdı.** Hafta derslerindeki uyarı geçerli: bu testler kodun varsayımlarını doğrulayabilir. Gizli kabul testlerine hazırlık için kuralları müşteri cevaplarıyla karşılaştırın.
