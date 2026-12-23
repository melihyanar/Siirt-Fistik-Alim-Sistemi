"""Saat ve banka bağdaştırıcıları.

M12 Banka bağdaştırıcısı · Gizlediği karar: bankanın ödeme talimatı biçimi.
Gerçek banka entegrasyonu kapsam dışıdır; onaylanan ödemelerin talimatları
bir CSV dosyasına yazılır (bankalar çoğu zaman toplu ödeme dosyası kabul eder)."""
import csv
import os
import threading
from datetime import datetime, timedelta

from ..uygulama.portlar import Banka, Saat


class SistemSaati(Saat):
    def simdi(self):
        return datetime.now().replace(microsecond=0)


class TestSaati(Saat):
    """Yalnızca test ve gösterim modunda: ileri alınabilir ya da belli bir ana ayarlanabilir."""

    def __init__(self, baslangic=None):
        self._baslangic = baslangic
        self.sifirla()

    def sifirla(self):
        self._an = self._baslangic or datetime(2026, 10, 5, 8, 0)

    def ayarla(self, saat, dakika, gun=None):
        self._an = self._an.replace(hour=saat, minute=dakika, day=gun or self._an.day)

    def ileri(self, dakika):
        self._an += timedelta(minutes=dakika)

    def gercek(self):
        self._an = datetime.now().replace(microsecond=0)

    def simdi(self):
        return self._an


class DosyaBankasi(Banka):
    def __init__(self, yol="odeme_talimatlari.csv"):
        self.yol = yol
        self._kilit = threading.Lock()

    def odeme_talimati(self, odeme, uretici):
        if self.yol is None:
            return
        with self._kilit:
            yeni = not os.path.exists(self.yol)
            with open(self.yol, "a", newline="", encoding="utf-8") as f:
                w = csv.writer(f, delimiter=";")
                if yeni:
                    w.writerow(["odeme_no", "tarih", "alici", "iban", "tutar_tl", "aciklama"])
                w.writerow([odeme["no"], odeme["an_karar"].isoformat(), uretici["ad"], uretici["iban"],
                            f"{odeme['net'] / 100:.2f}", f"Fıstık bedeli {', '.join(odeme['teslimatlar'])}"])
