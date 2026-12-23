"""Çekirdeğin ortak parçaları: hatalar ve yuvarlama."""
import math


class KuralHatasi(Exception):
    """Bir işlemin ön koşulu sağlanmadı. Hiçbir şey değişmez."""


class Bulunamadi(KuralHatasi):
    """İstenen kayıt yok."""


def r1(x):
    """Bir ondalığa, yarım yukarı yuvarlar (ağırlıklar)."""
    return math.floor(x * 10 + 0.5) / 10


def kurus(x):
    """Kuruşa, yarım yukarı yuvarlar (ADR-002: para kuruş cinsinden tamsayıdır)."""
    return int(math.floor(x + 0.5))


def sayi(x):
    """Türkçe yazım: 3250.0 → '3.250', 1989.4 → '1.989,4'."""
    m = f"{x:,.1f}" if isinstance(x, float) and x != int(x) else f"{int(x):,}"
    return m.replace(",", "X").replace(".", ",").replace("X", ".")


def tl(kurus_tutar):
    """Kuruş → '40.782,70 TL'."""
    m = f"{kurus_tutar / 100:,.2f}"
    return m.replace(",", "X").replace(".", ",").replace("X", ".") + " TL"
