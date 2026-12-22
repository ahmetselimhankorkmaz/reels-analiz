"""Bulut ve bilgisayar tarafının birlikte kullandığı iki iş: bağlantıyı doğrulamak, videoyu indirmek."""
import re
import subprocess
import sys

EN_BUYUK_MB = 90
_REEL = re.compile(r'https://(?:(?:www|m)\.)?instagram\.com/reels?/([A-Za-z0-9_-]{4,40})/?(?:[?#]\S*)?', re.I)


def kodu_bul(url):
    """Reels bağlantısındaki kodu döndürür; başka her adreste ValueError verir."""
    m = _REEL.fullmatch(url.strip())
    if not m:
        raise ValueError('Reels bağlantısı değil')
    return m[1]


def gecerli_kod(kod):
    try:
        return kodu_bul(f'https://instagram.com/reel/{kod}') == kod
    except ValueError:
        return False


def indir(kod, yol):
    komut = [sys.executable, '-m', 'yt_dlp', '--ignore-config', '--no-playlist', '--retries', '1',
             '--max-filesize', f'{EN_BUYUK_MB}M', '-f', 'best[ext=mp4]', '-o', str(yol),
             f'https://www.instagram.com/reel/{kod}/']
    try:
        subprocess.run(komut, timeout=100, check=True)
        return yol.exists() and 0 < yol.stat().st_size <= EN_BUYUK_MB * 1024 ** 2
    except (OSError, subprocess.SubprocessError):
        return False
