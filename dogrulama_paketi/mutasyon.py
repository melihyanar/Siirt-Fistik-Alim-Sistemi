"""Hatalı sürüm denemesi: gerçek ürün kodunu bellekte bilerek bozar (sistem/mutantlar.py)
ve test paketini her bozuk sürüme karşı çalıştırır. İyi bir paket her birini
"öldürmeli", yani en az bir test kırmızıya dönmelidir. Hoca da proje notunun
%20'sini aynı fikirle, kendi hatalı sürümleriyle ölçecek.

Çalıştırma:  python mutasyon.py
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sistem.mutantlar import MUTANTLAR  # noqa: E402


def calistir(bozuk):
    ortam = dict(os.environ, BOZUK=bozuk)
    ortam.pop("HEDEF", None)
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests"],
                       cwd=os.path.dirname(os.path.abspath(__file__)), env=ortam, capture_output=True, text=True)
    return r.returncode


if __name__ == "__main__":
    if calistir("") != 0:
        sys.exit("Doğru sürümde test kırmızı; önce onu düzeltin.")
    olen = 0
    for ad, aciklama in MUTANTLAR.items():
        oldu = calistir(ad) != 0
        olen += oldu
        print(f"{'YAKALANDI ' if oldu else 'KAÇTI     '} {ad:22} {aciklama}")
    print(f"\n{olen}/{len(MUTANTLAR)} hatalı sürüm yakalandı.")
