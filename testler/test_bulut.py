import json

import app as sunucu
import pytest
from fastapi.testclient import TestClient
from ortak import gecerli_kod, kodu_bul

REEL = 'https://www.instagram.com/reel/AbC_12-x/'


class SahteDepo:
    def __init__(self):
        self.d = {}

    def list_repo_files(self, **_):
        return list(self.d)

    def file_exists(self, filename, **_):
        return filename in self.d

    def upload_file(self, path_or_fileobj, path_in_repo, **_):
        self.d[path_in_repo] = path_or_fileobj


@pytest.fixture
def ortam(monkeypatch):
    depo = SahteDepo()
    monkeypatch.setattr(sunucu, 'api', depo)
    monkeypatch.setattr(sunucu, 'yanlis', {'sayi': 0, 'bitis': 0.0})
    return TestClient(sunucu.app, base_url='https://test'), depo


def test_yalniz_reels_baglantisi_kabul_edilir():
    assert kodu_bul(REEL + '?igsh=1') == 'AbC_12-x'
    for kotu in ['http://www.instagram.com/reel/AbC_12/', 'https://instagram.com.kotu.com/reel/AbC_12/', 'https://www.instagram.com/p/AbC_12/', REEL + ' --exec=x']:
        with pytest.raises(ValueError):
            kodu_bul(kotu)
    assert not gecerli_kod('../../gizli')


def test_kestirme_kuyruga_ekler_ve_ilk_notu_korur(ortam):
    istemci, depo = ortam
    assert 'eklendi' in istemci.post('/ekle', json={'url': REEL, 'note': 'kanca', 'pin': '123456'}).text
    assert 'Zaten' in istemci.post('/ekle', json={'url': REEL, 'note': 'başka', 'pin': '123456'}).text
    assert json.loads(depo.d['in/AbC_12-x.json']) == {'note': 'kanca'}


def test_yanlis_pin_reddedilir_ve_besinci_denemede_kilitlenir(ortam):
    istemci, depo = ortam
    for _ in range(5):
        assert istemci.post('/ekle', json={'url': REEL, 'pin': '000000'}).status_code == 403
    assert istemci.post('/ekle', json={'url': REEL, 'pin': '123456'}).status_code == 403
    assert depo.d == {}


def test_giris_yapmadan_liste_gorunmez(ortam):
    istemci, depo = ortam
    depo.d['in/gizli1.json'] = b'{}'
    assert 'gizli1' not in istemci.get('/').text
    istemci.post('/giris', data={'pin': '123456'})
    assert 'gizli1 · Bekliyor' in istemci.get('/').text


def test_isci_sonucu_havuza_yazar(ortam, monkeypatch):
    _, depo = ortam
    depo.d = {'in/iyi_1.json': b'{}', 'in/kotu_1.json': b'{}'}
    monkeypatch.setattr(sunucu, 'indir', lambda kod, yol: kod == 'iyi_1')
    sunucu.kuyrugu_isle()
    assert 'video/iyi_1.mp4' in depo.d and depo.d['out/iyi_1.txt'] == b'ok'
    assert 'video/kotu_1.mp4' not in depo.d and depo.d['out/kotu_1.txt'] == b'failed'
