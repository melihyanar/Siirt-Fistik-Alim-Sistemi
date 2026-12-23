"""M2 Tartım · Gizlediği karar: daranın nasıl hesaplandığı (çuval başına sabit kg)
ve kantarın sınırı."""
from .temel import KuralHatasi, r1, sayi


def _sayi_mi(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def dolu_dogrula(dolu_kg, ayar):
    if not _sayi_mi(dolu_kg) or not dolu_kg > 0:
        raise KuralHatasi("Dolu tartım 0 kg'dan büyük olmalı.")
    if dolu_kg > ayar["kantar_azami_kg"]:
        raise KuralHatasi(f"Kantar tek seferde en fazla {sayi(ayar['kantar_azami_kg'])} kg tartabilir. "
                          "Yükün bir kısmını indirip iki ayrı teslimat olarak tartın.")
    return r1(dolu_kg)


def net_hesapla(dolu_kg, bos_kg, cuval, ayar):
    """net = (dolu - boş) - çuval × dara."""
    if not _sayi_mi(bos_kg) or not bos_kg > 0:
        raise KuralHatasi("Boş tartım 0 kg'dan büyük olmalı.")
    if bos_kg >= dolu_kg:
        raise KuralHatasi("Boş tartım dolu tartımdan büyük olamaz; boş tartım dolu tartımdan küçük olmalı.")
    if not (isinstance(cuval, int) and not isinstance(cuval, bool) and cuval >= 0):
        raise KuralHatasi("Çuval sayısı 0 ya da pozitif bir tam sayı olmalı.")
    net = r1(dolu_kg - bos_kg - cuval * ayar["dara_cuval"])
    if not net > 0:
        raise KuralHatasi("Dara düşülünce net ağırlık 0'dan büyük kalmalı.")
    return r1(bos_kg), net
