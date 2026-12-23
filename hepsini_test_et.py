"""Tek komutla: çekirdek birim testleri + sunucuyu test modunda başlatıp
kara kutu doğrulama paketini ona karşı çalıştırır.

    python hepsini_test_et.py
"""
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

KOK = Path(__file__).resolve().parent


def bos_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    py = sys.executable
    print("1/2 Çekirdek birim testleri")
    r1 = subprocess.run([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=KOK / "fistik_sunucu")

    port = bos_port()
    srv = subprocess.Popen([py, "-m", "fistik", "--port", str(port), "--db", ":memory:", "--test-modu"],
                           cwd=KOK / "fistik_sunucu", stdout=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/saglik", timeout=1)
                break
            except OSError:
                time.sleep(0.1)
        print(f"\n2/2 Kara kutu doğrulama paketi → http://127.0.0.1:{port}")
        r2 = subprocess.run([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                            cwd=KOK / "dogrulama_paketi", env=dict(os.environ, HEDEF=f"http://127.0.0.1:{port}"))
    finally:
        srv.terminate()
    sys.exit(r1.returncode or r2.returncode)


if __name__ == "__main__":
    main()
