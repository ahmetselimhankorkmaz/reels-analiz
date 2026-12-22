"""Arka planda çalışan ana program: havuzu 2 dakikada bir kontrol eder, yeni videoları analiz edip Obsidian'a yazar.

Her adım tekrar çalıştırılabilir: yarıda kalırsa bir sonraki turda kaldığı yerden devam eder.
"""
import json
import logging
import os
import shutil
import socket
import sys
import tempfile
import time
from pathlib import Path

KLASOR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KLASOR))
from bulut.ortak import gecerli_kod, indir  # noqa: E402
from yerel import analiz, gemini, gizli, notlar  # noqa: E402

YEREL = '<!-- reels-analiz -->'
GEMINI = '## Gemini analizi'
INMEDI = 'İndirilemedi'
EN_COK_DENEME = 3


class Esitleyici:
    def __init__(self, kasa, videolar, dosya_getir, gemini_anahtari=None):
        self.kasa, self.videolar = Path(kasa), Path(videolar)
        self.gelen = self.kasa / 'Reels Gelen Kutusu'
        self.kare_koku = self.kasa / 'kaynaklar' / 'reels'
        self.getir = dosya_getir
        self.gemini_anahtari = gemini_anahtari
        self.basarisiz = {}
        for k in (self.gelen, self.videolar):
            k.mkdir(parents=True, exist_ok=True)

    def yonerge(self):
        """Kasada SKILL.md varsa o, yoksa varsayılan yönerge."""
        kendi = self.gelen / 'SKILL.md'
        return notlar.oku(kendi if kendi.exists() else KLASOR / 'skill.ornek.md')

    def gemini_gerekli(self, kod, sonuc):
        return bool(self.gemini_anahtari) and GEMINI not in notlar.oku(sonuc) and self.basarisiz.get(kod, 0) < EN_COK_DENEME

    def videoyu_al(self, kod, video, not_yolu, dosyalar):
        if video.exists():
            return True
        if f'video/{kod}.mp4' in dosyalar:
            gecici = video.with_suffix('.tmp')
            shutil.copyfile(self.getir(f'video/{kod}.mp4'), gecici)
            gecici.replace(video)
            return True
        if INMEDI in notlar.oku(not_yolu).splitlines():
            return False
        # Bulut indiremediyse bir kez de bu bilgisayardan dene.
        with tempfile.TemporaryDirectory(dir=self.videolar) as klasor:
            yol = Path(klasor) / 'v.mp4'
            if indir(kod, yol):
                yol.replace(video)
                return True
        notlar.ekle(not_yolu, f'\n{INMEDI}\n')
        notlar.durum_yaz(not_yolu, 'indirilemedi', kod)
        return False

    def isle(self, dosya, dosyalar):
        kod = Path(dosya).stem
        if not gecerli_kod(kod):
            return
        # Onaltılık ek: Windows büyük/küçük harf ayırmaz, "AbC" ile "abc" çakışmasın.
        ad = f'{kod}-{kod.encode().hex()}'
        not_yolu, sonuc, video = self.gelen / f'{ad}.md', self.gelen / f'{ad}-analiz.md', self.videolar / f'{ad}.mp4'

        if sonuc.exists() and YEREL in notlar.oku(sonuc) and not self.gemini_gerekli(kod, sonuc):
            return
        if not not_yolu.exists():
            notlar.olustur(not_yolu, kod, json.loads(Path(self.getir(dosya)).read_text(encoding='utf8'))['note'])
        if f'out/{kod}.txt' not in dosyalar or not self.videoyu_al(kod, video, not_yolu, dosyalar):
            return
        if video.as_uri() not in notlar.oku(not_yolu):
            notlar.ekle(not_yolu, f'\n[Video kaydedildi]({video.as_uri()}) · [[{sonuc.stem}]]\n')
        if not sonuc.exists():
            bas = f'---\ntitle: Reels {kod} analiz\ntype: reels-analiz\nkaynak: {notlar.baglanti(kod)}\nolusturma: {notlar.bugun()}\n---\n{YEREL}\n'
            sonuc.write_text(bas + analiz.rapor(video, self.kare_koku / ad, self.kasa), encoding='utf8')
            logging.info('Yerel analiz tamam: %s', kod)
        notlar.durum_yaz(not_yolu, 'editör kontrolü', kod)
        if self.gemini_gerekli(kod, sonuc):
            try:
                model, metin = gemini.izle(self.gemini_anahtari, video, gemini.istem(self.yonerge(), notlar.oku(not_yolu), notlar.oku(sonuc)))
                notlar.ekle(sonuc, f'\n{GEMINI} ({model}, {notlar.bugun()})\n{metin}\n')
                logging.info('Gemini analizi tamam: %s', kod)
            except Exception:
                self.basarisiz[kod] = self.basarisiz.get(kod, 0) + 1
                logging.exception('Gemini hatası: %s (%s/%s)', kod, self.basarisiz[kod], EN_COK_DENEME)

    def tur(self, dosyalar):
        for dosya in sorted(dosyalar):
            if dosya.startswith('in/') and dosya.endswith('.json'):
                try:
                    self.isle(dosya, dosyalar)
                except Exception:
                    logging.exception('Kayıt hatası: %s', dosya)


def main():
    from huggingface_hub import HfApi, hf_hub_download
    if sys.stderr is None:  # pythonw konsolsuz çalışır
        sys.stderr = open(os.devnull, 'w')
    if sys.stdout is None:
        sys.stdout = open(os.devnull, 'w')
    logging.basicConfig(filename=KLASOR / 'esitle.log', level=logging.INFO, format='%(asctime)s %(message)s', encoding='utf8')
    bekci = socket.socket()
    try:
        bekci.bind(('127.0.0.1', 48373))  # aynı anda tek kopya çalışsın
    except OSError:
        logging.info('Program zaten çalışıyor.')
        return
    ayar = json.loads((KLASOR / 'config.json').read_text(encoding='utf8'))
    depo = {'repo_id': ayar['havuz'], 'repo_type': 'dataset', 'token': gizli.oku('havuz')}
    e = Esitleyici(ayar['kasa'], Path.home() / 'Videos' / 'Reels', lambda ad: hf_hub_download(filename=ad, **depo), gizli.oku('gemini'))
    while True:
        try:
            e.tur(set(HfApi().list_repo_files(**depo)))
        except Exception:
            logging.exception('Bağlantı hatası')
        time.sleep(120)


if __name__ == '__main__':
    main()
