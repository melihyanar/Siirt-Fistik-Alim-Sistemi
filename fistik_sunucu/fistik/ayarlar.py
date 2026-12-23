"""Varsayılan kural değerleri.

Kaynak: başka bir grubun yayımladığı sitedeki kurallar (müşteri saati cevaplarına
dayandığı varsayıldı). Müşteri cevaplarıyla TEYİT EDİLMELİDİR.

Yönetici oranları çalışırken değiştirebilir (POST /ayarlar). Her teslimat,
TARTILDIĞI andaki kuralların bir kopyasını kendi kaydında saklar (dara, nem, sınıf);
bu kurallardaki değişiklik yalnızca değişiklikten sonra tartılan fıstığa uygulanır.
Yasal kesintiler ("yasal": True) ise ödeme günündeki oranla kesilir (B-37).
"""

VARSAYILAN = {
    "nem_esik": 7.0,            # % · bu nemin üstündeki fazlası kadar ağırlık düşülür
    "nem_red": 15.0,            # % · bunun üstünde fıstık alınmaz
    "dara_cuval": 0.5,          # kg · çuval başına dara
    "kantar_azami_kg": 30000,   # kg · kantarın tek seferde tartabildiği en fazla ağırlık
    "avans_oran": 50,           # % · ödenmemiş hakedişin en fazla bu kadarı avans verilir
    "siniflar": [               # çıtlak oranına göre, büyükten küçüğe
        {"ad": "A", "citlak_min": 85},
        {"ad": "B", "citlak_min": 75},
        {"ad": "C", "citlak_min": 0},
    ],
    "kesintiler": [             # her biri brütten ayrı hesaplanır
        {"ad": "Gelir vergisi stopajı", "oran": 2.0, "kime": "mustahsil", "yasal": True},
        {"ad": "Bağ-Kur primi", "oran": 1.0, "kime": "mustahsil", "yasal": True},
        {"ad": "Ticaret borsası tescil payı", "oran": 0.2, "kime": "herkes", "yasal": True},
    ],
}

GUVENLIK = {
    "kilit_deneme": 5,       # art arda bu kadar hatalı denemede hesap kilitlenir
    "kilit_dakika": 5,       # kilit süresi
    "pbkdf2_tur": 200_000,   # parola özeti tur sayısı
    "oturum_saat": 8,        # oturum süresi
}
