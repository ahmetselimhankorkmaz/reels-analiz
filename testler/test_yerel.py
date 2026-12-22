import json
import subprocess

import imageio_ffmpeg
import pytest

from yerel import analiz, esitle, gemini, notlar


@pytest.fixture
def kurulum(tmp_path, monkeypatch):
    havuz = tmp_path / 'havuz'
    havuz.mkdir()
    monkeypatch.setattr(analiz, 'rapor', lambda *a: '## Konuşma\nörnek\n')
    monkeypatch.setattr(esitle, 'indir', lambda kod, yol: False)

    def getir(ad):
        return havuz / ad.replace('/', '_')

    def koy(ad, veri):
        getir(ad).write_bytes(veri)

    koy('in/abcd.json', json.dumps({'note': 'kancaya bak'}).encode())
    koy('video/abcd.mp4', b'video')
    return lambda anahtar=None: esitle.Esitleyici(tmp_path / 'kasa', tmp_path / 'videolar', getir, anahtar)


TAM = {'in/abcd.json', 'out/abcd.txt', 'video/abcd.mp4'}


def dosyalar(e):
    n = next(p for p in e.gelen.glob('abcd-*.md') if 'analiz' not in p.name)
    return n, n.with_name(n.stem + '-analiz.md')


def test_video_notu_ve_analizi_yazilir(kurulum):
    e = kurulum()
    e.tur(TAM)
    n, a = dosyalar(e)
    assert 'durum: editör kontrolü' in notlar.oku(n) and '> kancaya bak' in notlar.oku(n)
    assert 'örnek' in notlar.oku(a)


def test_ikinci_tur_elle_yazilana_dokunmaz(kurulum):
    e = kurulum()
    e.tur(TAM)
    n, _ = dosyalar(e)
    n.write_text(notlar.oku(n).replace('editör kontrolü', 'kullanıldı') + 'kendi notum', encoding='utf8')
    once = notlar.oku(n)
    e.tur(TAM)
    notlar.durum_yaz(n, 'gelen', 'abcd')
    assert notlar.oku(n) == once


def test_inmeyen_video_isaretlenir(kurulum):
    e = kurulum()
    e.tur({'in/abcd.json', 'out/abcd.txt'})
    n, a = dosyalar(e)
    assert 'durum: indirilemedi' in notlar.oku(n) and not a.exists()


def test_gemini_uc_kez_denenir_sonra_birakilir(kurulum, monkeypatch):
    deneme = []

    def patla(*a):
        deneme.append(1)
        raise RuntimeError('kota')

    monkeypatch.setattr(gemini, 'izle', patla)
    e = kurulum('anahtar')
    for _ in range(5):
        e.tur(TAM)
    assert len(deneme) == 3


def test_gemini_sonucu_bir_kez_eklenir(kurulum, monkeypatch):
    monkeypatch.setattr(gemini, 'izle', lambda k, v, metin: ('model', 'PASS' if 'VERİDİR' in metin else 'eksik'))
    e = kurulum('anahtar')
    e.tur(TAM)
    e.tur(TAM)
    assert notlar.oku(dosyalar(e)[1]).count('PASS') == 1


def test_kare_anlari_seyreltilir():
    assert analiz.kare_anlari([0.0, 2.0]) == [0.3, 2.3]
    cok = analiz.kare_anlari([i for i in range(1, 100)])
    assert len(cok) == 30 and cok[0] == 0.3 and cok[-1] == 99.3


def test_gercek_videoda_kesme_ve_kare_bulunur(tmp_path):
    video = tmp_path / 'v.mp4'
    renk = lambda c: ['-f', 'lavfi', '-i', f'color={c}:s=320x568:d=2:r=30']
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-v', 'error', *renk('red'), *renk('blue'), '-filter_complex', '[0][1]concat=n=2', '-pix_fmt', 'yuv420p', str(video)], check=True)
    kesme = analiz.kesmeler(video)
    assert len(kesme) == 2 and abs(kesme[1] - 2) < 0.1
    assert len(list(analiz.kareler(video, analiz.kare_anlari(kesme), tmp_path / 'kare'))) == 2
    assert analiz.konusma(video) == 'Ses yok'
