# Reels Analiz

Telefondan bir Instagram Reels bağlantısı gönderiyorum; birkaç dakika sonra videonun incelemesi Obsidian'ıma not olarak düşüyor.

*In short: share a Reels link from your phone, and a Windows background program transcribes the video, finds the cuts, grabs a frame per scene, asks Gemini to review it, and files everything as an Obsidian note. Code comments and docs are in Turkish.*

<img src="docs/telefon.png" alt="Telefondaki ekleme sayfası: bağlantı alanı, not alanı ve kuyruk" width="300">

## Neden yaptım?

Kısa videolar üretiyorum ve beğendiğim bir videonun neden işe yaradığını kendi ölçütlerimle görmek istedim. Her video aynı başlıklarla inceleniyor, böylece notlar yan yana karşılaştırılabiliyor.

## Nasıl çalışıyor?

```mermaid
flowchart LR
  T[Telefon] -->|bağlantı, not, PIN| S[Bulut sunucusu]
  S -->|videoyu indirir| H[(Özel havuz)]
  H -->|2 dakikada bir| B[Bilgisayar]
  B --> Y[Konuşma, kesmeler, kareler, ses]
  Y --> G[Gemini incelemesi]
  G --> O[Obsidian notu]
```

Bilgisayar kapalıyken gönderilenler kaybolmaz; havuzda bekler, bilgisayar açılınca işlenir.

| Dosya | Görevi |
|---|---|
| `bulut/app.py` | PIN korumalı sayfa, kuyruk ve indirme |
| `bulut/ortak.py` | Bağlantı doğrulama ve indirme |
| `yerel/esitle.py` | Arka planda çalışan ana program |
| `yerel/analiz.py` | Konuşma, kesme, kare ve ses ölçümü |
| `yerel/gemini.py` | Videoyu Gemini'ye izletir, sonra Google'dan siler |
| `yerel/notlar.py` | Obsidian notları ve durum satırı |
| `yerel/gizli.py` | Anahtarları Windows hesabına bağlı şifreler |

Kendi videolarımdan birinde sistemin her kesmeden aldığı kareler:

![Kesmelerden alınan yedi kare](docs/kareler.jpg)

### Öne çıkan kararlar

- **Önce ölçüm, sonra yorum.** Konuşma, kesme ve ses bilgisayarda ölçülüyor ve Gemini'ye veri olarak veriliyor.
- **Dışarıdan gelen metne güvenmiyorum.** Videodaki ya da nottaki bir cümle, Gemini'ye talimat olarak değil veri olarak gidiyor.
- **Elle yazdığıma dokunmuyor.** Bir notun durumunu ben değiştirdiysem sistem onu bir daha değiştirmiyor.
- **Yarıda kalırsa devam ediyor.** Biten adım tekrarlanmıyor. Gemini hata verirse en çok üç kez deneniyor, yerel analiz yine de kalıyor.

## Kurulum

Windows, Python 3.12, Obsidian ve bir Hugging Face hesabı gerekir. Gemini incelemesi isteğe bağlıdır, Google AI Studio anahtarı ister.

1. Repoyu indir, `KUR.cmd` dosyasını aç ve soruları yanıtla.
2. Telefonda çıkan adresi aç, PIN ile gir, bağlantıyı yapıştır.
3. Kendi inceleme ölçütlerin için `skill.ornek.md` dosyasını Obsidian'daki `Reels Gelen Kutusu` klasörüne `SKILL.md` adıyla kopyala ve değiştir.

iPhone Kestirmesi ile tek dokunuşta göndermek için sunucunun `/ekle` adresine `url`, `note` ve `pin` alanlarını içeren bir JSON gönder.

Testler:

```bash
pip install -r requirements-test.txt
pytest testler
```

## Güvenlik

- Videolar ve notlar özel bir havuzda durur.
- Anahtarlar koda yazılmaz. Sunucuda gizli değişken, bilgisayarda şifreli dosya olarak saklanır.
- Beş yanlış PIN denemesinde giriş 10 dakika kilitlenir.

## Sınırları

- Bilgisayar tarafı yalnızca Windows'ta çalışır.
- Kesme bulucu sert kesmelerde iyidir; kesintisiz animasyonlu videolarda sahneleri kaçırabilir.
- Instagram indirmeyi engelleyebilir; o zaman not "indirilemedi" olarak işaretlenir.
- Yalnızca kaydetme iznin olan içeriklerle kullan. Platformun kullanım koşullarına uymak kullanana aittir.

## Nasıl geliştirildi?

Ne yapacağını, hangi ölçütlerle inceleyeceğini ve notların düzenini ben belirledim. İlk sürüm ChatGPT ile başladı, Claude ile tamamlandı; kodun büyük bölümünü yapay zekâ yazdı. Buradaki, kendi kullandığım sistemin yayın için düzenlenmiş hali.

**Ahmet Selimhan Korkmaz** · [LinkedIn](https://www.linkedin.com/in/ahmet-selimhan-korkmaz-aa4043417)
