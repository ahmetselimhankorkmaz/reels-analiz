"""Anahtarları Windows hesabına bağlı şifreler (DPAPI). Dosya başka bilgisayarda açılamaz."""
import ctypes
import sys
from pathlib import Path

KLASOR = Path(__file__).resolve().parent.parent


def _cevir(islev, ham):
    if sys.platform != 'win32':
        raise RuntimeError('Anahtar saklama yalnız Windows için yazıldı.')
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [('size', wintypes.DWORD), ('data', ctypes.c_void_p)]

    tampon = ctypes.create_string_buffer(ham, len(ham))
    kaynak, hedef = Blob(len(ham), ctypes.addressof(tampon)), Blob()
    f = getattr(ctypes.windll.crypt32, islev)
    if not f(ctypes.byref(kaynak), None, None, None, None, 1, ctypes.byref(hedef)):
        raise ctypes.WinError()
    return ctypes.string_at(hedef.data, hedef.size)


def sakla(ad, deger):
    (KLASOR / f'{ad}.bin').write_bytes(_cevir('CryptProtectData', deger.encode()))


def oku(ad):
    yol = KLASOR / f'{ad}.bin'
    return _cevir('CryptUnprotectData', yol.read_bytes()).decode() if yol.exists() else None
