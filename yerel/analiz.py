"""Bilgisayarda yapılan ölçümler: konuşma, kesmeler, kareler, ses. İnternete hiçbir şey göndermez."""
import shutil
import subprocess
import sys

EN_COK_KARE = 30
_pencere = {'creationflags': 0x08000000} if sys.platform == 'win32' else {}  # siyah pencere açılmasın
_model = None


def _ffmpeg(*secenekler):
    import imageio_ffmpeg
    return subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), *map(str, secenekler)], capture_output=True, **_pencere)


def konusma(video):
    """Konuşmayı zaman kodlu Türkçe metne çevirir (Whisper small, işlemcide)."""
    import numpy as np
    global _model
    pcm = _ffmpeg('-v', 'error', '-i', video, '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', '-').stdout
    if len(pcm) <= 3200:
        return 'Ses yok'
    if _model is None:
        from faster_whisper import WhisperModel
        _model = WhisperModel('small', device='cpu', compute_type='int8')
    bolumler, _ = _model.transcribe(np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0, language='tr')
    return '\n'.join(f'{b.start:.1f}–{b.end:.1f} sn | {b.text.strip()}' for b in bolumler) or 'Konuşma bulunamadı'


def kesmeler(video):
    from scenedetect import ContentDetector, detect
    return [bas.seconds for bas, _ in detect(str(video), ContentDetector())]


def kare_anlari(kesme_listesi, en_cok=EN_COK_KARE):
    """Açılıştan ve her kesmeden hemen sonra bir an; çoksa eşit aralıkla seyreltir."""
    anlar = sorted({0.3} | {round(k + 0.3, 1) for k in kesme_listesi if k > 0.5})
    if len(anlar) > en_cok:
        anlar = [anlar[round(i * (len(anlar) - 1) / (en_cok - 1))] for i in range(en_cok)]
    return anlar


def kareler(video, anlar, klasor):
    if klasor.exists():
        shutil.rmtree(klasor)
    klasor.mkdir(parents=True)
    for i, t in enumerate(anlar, 1):
        yol = klasor / f'{i:02d}-{t:05.1f}s.jpg'
        _ffmpeg('-v', 'error', '-ss', t, '-i', video, '-frames:v', '1', '-vf', 'scale=480:-2', '-q:v', '4', yol)
        if yol.exists():
            yield t, yol


def ses(video):
    cikti = _ffmpeg('-i', video, '-af', 'silencedetect=n=-35dB:d=0.3,volumedetect', '-f', 'null', '-').stderr
    satirlar = cikti.decode(errors='replace').splitlines()
    return '\n'.join(s.split('] ')[-1] for s in satirlar if 'silence_' in s or '_volume:' in s) or 'Ölçülemedi'


def rapor(video, kare_klasoru, kasa):
    """Tüm ölçümleri Obsidian'da okunacak tek metinde toplar."""
    kesme = kesmeler(video)
    resimler = [f'![[{y.relative_to(kasa).as_posix()}|220]] `{t:.1f} sn`' for t, y in kareler(video, kare_anlari(kesme), kare_klasoru)]
    return '\n'.join([
        '## Konuşma', konusma(video),
        '## Sahne başlangıçları', (', '.join(f'{k:.2f}' for k in kesme) + ' sn') if kesme else 'Kesme bulunamadı',
        '## Kareler', '\n'.join(resimler) or 'Kare çıkarılamadı',
        '## Ses', ses(video), ''])
