"""Telefonun konuştuğu küçük sunucu: bağlantıyı kuyruğa alır, videoyu indirip özel havuza koyar.

Havuz, Hugging Face'te özel bir dataset'tir:
  in/<kod>.json     kuyruğa alınan video ve inceleme notu
  video/<kod>.mp4   indirilen video
  out/<kod>.txt     indirme sonucu (ok / failed)
"""
import hashlib
import hmac
import html
import json
import os
import tempfile
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
from huggingface_hub import HfApi

from ortak import gecerli_kod, indir, kodu_bul

HAVUZ = os.environ['POOL']
ANAHTAR = os.environ['POOL_KEY']
PIN = os.environ.get('APP_PIN', '').strip()
CEREZ = hmac.new(f'{ANAHTAR}|{PIN}'.encode(), b'giris', hashlib.sha256).hexdigest()

api = HfApi(token=ANAHTAR)
depo = {'repo_id': HAVUZ, 'repo_type': 'dataset'}
kilit = threading.Lock()
yanlis = {'sayi': 0, 'bitis': 0.0}


def kaydet(veri, ad):
    api.upload_file(path_or_fileobj=veri, path_in_repo=ad, **depo)


def kuyrugu_isle():
    """Bekleyen her videoyu bir kez indirmeyi dener."""
    dosyalar = set(api.list_repo_files(**depo))
    for ad in sorted(dosyalar):
        kod = Path(ad).stem
        if not (ad.startswith('in/') and ad.endswith('.json') and gecerli_kod(kod)):
            continue
        if f'out/{kod}.txt' in dosyalar:
            continue
        with tempfile.TemporaryDirectory() as klasor:
            yol = Path(klasor) / 'video.mp4'
            tamam = indir(kod, yol)
            with kilit:
                if tamam:
                    kaydet(str(yol), f'video/{kod}.mp4')
                kaydet(b'ok' if tamam else b'failed', f'out/{kod}.txt')


def isci():
    while True:
        try:
            kuyrugu_isle()
        except Exception as e:
            print('isci:', type(e).__name__, flush=True)
        time.sleep(45)


def pin_dogru(verilen):
    """PIN tanımlı değilse kimse giremez. 5 yanlış denemede 10 dakika kilitlenir."""
    if not PIN or time.time() < yanlis['bitis']:
        return False
    if hmac.compare_digest(str(verilen or '').strip().encode(), PIN.encode()):
        yanlis['sayi'] = 0
        return True
    yanlis['sayi'] += 1
    if yanlis['sayi'] >= 5:
        yanlis.update(sayi=0, bitis=time.time() + 600)
    return False


def kuyruga_ekle(url, inceleme_notu):
    try:
        kod = kodu_bul(str(url or ''))
    except ValueError:
        return 'Instagram /reel/ bağlantısını kontrol et.'
    ad = f'in/{kod}.json'
    with kilit:
        if api.file_exists(filename=ad, **depo):
            return 'Zaten havuzda. İlk not korundu.'
        kaydet(json.dumps({'note': str(inceleme_notu or '')[:800]}).encode(), ad)
    return 'Kuyruğa eklendi ✓'


def durumlar():
    dosyalar = set(api.list_repo_files(**depo))
    for ad in sorted(dosyalar):
        if ad.startswith('in/'):
            kod = Path(ad).stem
            yield kod, ('Video kaydedildi' if f'video/{kod}.mp4' in dosyalar
                        else 'İndirilemedi' if f'out/{kod}.txt' in dosyalar else 'Bekliyor')


BAS = """<!doctype html><html lang=tr><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>
<title>Reels havuzu</title><style>
body{max-width:500px;margin:8vh auto;padding:18px;background:#edf4ff;color:#142954;font:17px system-ui}
input,textarea,button{display:block;width:100%;box-sizing:border-box;border:0;border-radius:12px;padding:15px;margin:12px 0;font:inherit}
button{background:#173772;color:#fff}p{border-bottom:1px solid #ccd;padding-bottom:10px}</style><h1>Reels havuzu</h1>"""


def giris_sayfasi(mesaj=''):
    return (BAS + "<form method=post action='giris'><input name=pin type=password inputmode=numeric required aria-label=PIN placeholder=PIN>"
            f"<button>Giriş</button></form><strong>{html.escape(mesaj)}</strong>")


def ana_sayfa(mesaj=''):
    liste = ''.join(f'<p>{html.escape(k)} · {d}</p>' for k, d in durumlar())
    return (BAS + "<form method=post><input name=url type=url required aria-label='Reels bağlantısı' placeholder='Reels bağlantısını yapıştır'>"
            "<textarea name=note maxlength=800 aria-label='İnceleme notu' placeholder='Neyi inceleyelim?'></textarea><button>Havuza ekle</button></form>"
            f"<strong>{html.escape(mesaj)}</strong><h3>Kuyruk · <a href='./'>Yenile</a></h3>{liste}")


@asynccontextmanager
async def yasam(_):
    threading.Thread(target=isci, daemon=True).start()
    yield

app = FastAPI(lifespan=yasam, docs_url=None, redoc_url=None, openapi_url=None)


def girisli(istek):
    return hmac.compare_digest(istek.cookies.get('oturum', '').encode(), CEREZ.encode())


@app.get('/', response_class=HTMLResponse)
def goster(request: Request):
    return ana_sayfa() if girisli(request) else giris_sayfasi()


@app.post('/', response_class=HTMLResponse)
async def formdan_ekle(request: Request):
    if not girisli(request):
        return HTMLResponse(giris_sayfasi(), status_code=403)
    f = await request.form()
    return ana_sayfa(kuyruga_ekle(f.get('url'), f.get('note')))


@app.post('/giris')
async def giris(request: Request):
    f = await request.form()
    if not pin_dogru(f.get('pin')):
        return HTMLResponse(giris_sayfasi('PIN hatalı.'), status_code=403)
    yanit = RedirectResponse('./', status_code=303)
    yanit.set_cookie('oturum', CEREZ, max_age=60 * 60 * 24 * 180, secure=True, httponly=True, samesite='lax')
    return yanit


@app.post('/ekle')
async def kestirmeden_ekle(request: Request):
    """iPhone Kestirmesi buraya url, note ve pin gönderir."""
    try:
        d = await request.json()
    except Exception:
        d = dict(await request.form())
    if not isinstance(d, dict) or not pin_dogru(d.get('pin')):
        return PlainTextResponse('PIN hatalı', status_code=403)
    return PlainTextResponse(kuyruga_ekle(d.get('url'), d.get('note')))
