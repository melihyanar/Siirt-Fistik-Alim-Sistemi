"""Portlar: çekirdeğin dış dünyadan beklediği arayüzler (hexagonal, ADR-001).
Bağdaştırıcılar bu sınıfları uygular; çekirdek hiçbir bağdaştırıcıyı tanımaz."""
from abc import ABC, abstractmethod


class Saat(ABC):
    @abstractmethod
    def simdi(self): ...


class Banka(ABC):
    """M12: bankaya ödeme talimatı gönderir."""
    @abstractmethod
    def odeme_talimati(self, odeme, uretici): ...


class Depo(ABC):
    """M13: kalıcılık. Her yazma işlemi `islem()` içinde yapılır; denetim kaydı da aynı işlemde yazılır.
    Tam yöntem listesi için baglastiricilar/sqlite_depo.py'ye bakın."""

    @abstractmethod
    def islem(self): ...
    @abstractmethod
    def sifirla(self): ...
    @abstractmethod
    def sonraki_no(self, ad): ...
    @abstractmethod
    def teslimat_getir(self, tid): ...
    @abstractmethod
    def teslimat_kaydet(self, t): ...
    @abstractmethod
    def teslimatlar(self, uretici_id=None, durum=None): ...
    @abstractmethod
    def denetim_ekle(self, an, mesaj, ref, kullanici=None): ...
