"""Kurulum: özel havuzu ve sunucuyu oluşturur, anahtarları şifreleyip saklar. KUR.cmd ile çalıştır."""
import getpass
import json
import os
import subprocess
import sys
import webbrowser
from pathlib import Path

from huggingface_hub import HfApi

from yerel import gizli

KLASOR = Path(__file__).resolve().parent
JETONLAR = 'https://huggingface.co/settings/tokens'


def gemini_anahtari():
    anahtar = getpass.getpass('Google AI Studio API anahtarı (istemiyorsan Enter): ').strip()
    if anahtar:
        gizli.sakla('gemini', anahtar)
        print('Gemini anahtarı şifreli kaydedildi.')


def main():
    if '--gemini' in sys.argv:
        return gemini_anahtari()
    kasa = Path(input('Obsidian kasasının yolu: ').strip().strip('"'))
    if not kasa.is_dir():
        sys.exit('Kasa bulunamadı.')
    pin = getpass.getpass('Telefondan girişte kullanacağın PIN (en az 6 karakter): ').strip()
    if len(pin) < 6:
        sys.exit('PIN en az 6 karakter olmalı.')

    webbrowser.open(JETONLAR)
    api = HfApi(token=getpass.getpass('Geçici Write token (kurulumdan sonra sil): ').strip())
    kullanici = api.whoami()['name']
    havuz, sunucu = f'{kullanici}/reels-havuz', f'{kullanici}/reels-sunucu'
    api.create_repo(havuz, repo_type='dataset', private=True, exist_ok=True)
    api.create_repo(sunucu, repo_type='space', space_sdk='docker', private=False, exist_ok=True)
    if not api.repo_info(havuz, repo_type='dataset').private:
        sys.exit('Havuz özel olmalı; kurulum durduruldu.')

    print(f'Şimdi fine-grained bir token oluştur. Yalnız {havuz} için okuma ve yazma izni ver.')
    webbrowser.open(JETONLAR)
    anahtar = getpass.getpass('Havuz anahtarı: ').strip()
    HfApi(token=anahtar).list_repo_files(havuz, repo_type='dataset')  # çalışmıyorsa burada durur

    api.add_space_variable(sunucu, 'POOL', havuz)
    api.add_space_secret(sunucu, 'POOL_KEY', anahtar)
    api.add_space_secret(sunucu, 'APP_PIN', pin)
    api.upload_folder(repo_id=sunucu, repo_type='space', folder_path=KLASOR / 'bulut', allow_patterns=['*.py', 'Dockerfile', 'README.md', 'requirements.txt'])

    gizli.sakla('havuz', anahtar)
    (KLASOR / 'config.json').write_text(json.dumps({'havuz': havuz, 'kasa': str(kasa)}, ensure_ascii=False), encoding='utf8')
    gemini_anahtari()

    # Bilgisayar açılınca arka planda başlasın.
    python, program = KLASOR / 'env/Scripts/pythonw.exe', KLASOR / 'yerel/esitle.py'
    baslangic = Path(os.environ['APPDATA']) / 'Microsoft/Windows/Start Menu/Programs/Startup/ReelsAnaliz.cmd'
    baslangic.write_text(f'@echo off\nstart "" "{python}" "{program}"\n', encoding='mbcs')
    subprocess.Popen([str(python), str(program)])
    print(f'Hazır. Telefonda aç: https://huggingface.co/spaces/{sunucu}\nÇalışma kaydı: esitle.log')


if __name__ == '__main__':
    main()
