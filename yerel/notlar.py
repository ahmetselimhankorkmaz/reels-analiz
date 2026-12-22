"""Obsidian notları: oluşturma ve durum satırı."""
import datetime

# Sistem yalnız kendi verdiği durumları değiştirir; elle yazılan duruma dokunmaz.
SISTEM_DURUMLARI = {None, 'gelen', 'indirilemedi', 'editör kontrolü'}


def baglanti(kod):
    return f'https://www.instagram.com/reel/{kod}/'


def bugun():
    return datetime.date.today().isoformat()


def oku(yol):
    return yol.read_text(encoding='utf8')


def ekle(yol, metin):
    with yol.open('a', encoding='utf8') as d:
        d.write(metin)


def olustur(yol, kod, inceleme_notu):
    alinti = ''.join(f'> {s}\n' for s in inceleme_notu.splitlines())
    yol.write_text(f'# Reels {kod}\n{baglanti(kod)}\n\nİnceleme notu\n{alinti}\n## Editör kararı\nBekliyor\n', encoding='utf8')
    durum_yaz(yol, 'gelen', kod)


def durum_yaz(yol, deger, kod):
    metin = oku(yol)
    if metin.startswith('---\n') and '\n---\n' in metin[4:]:
        bas, govde = metin[4:].split('\n---\n', 1)
        satirlar = bas.split('\n')
        simdiki = next((s.split(':', 1)[1].strip() for s in satirlar if s.startswith('durum:')), None)
        if simdiki not in SISTEM_DURUMLARI or simdiki == deger:
            return
        satirlar = [s for s in satirlar if not s.startswith('durum:')] + [f'durum: {deger}']
        yol.write_text('---\n' + '\n'.join(satirlar) + '\n---\n' + govde, encoding='utf8')
    else:
        bas = f'---\ntitle: Reels {kod}\ntype: reels\ndurum: {deger}\nkaynak: {baglanti(kod)}\neklendi: {bugun()}\ntags: [reels]\n---\n'
        yol.write_text(bas + metin, encoding='utf8')
