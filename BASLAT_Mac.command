#!/bin/sh
cd "$(dirname "$0")/fistik_sunucu" || exit 1
(sleep 1; open http://127.0.0.1:8765 2>/dev/null || xdg-open http://127.0.0.1:8765) &
python3 -m fistik --ornek-veri
