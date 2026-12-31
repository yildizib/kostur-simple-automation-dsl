# Örnekler

Her klasör kendi verisiyle gelir, tek başına çalışır. Proje kökünden:

```
.venv/bin/kostur acikla samples/temel/borc-raporu.task
.venv/bin/kostur dene   samples/temel/borc-raporu.task
```

`dene` hiçbir şeyi değiştirmez. `calistir` dosya yazar. `Import email` kullanan görevler e-posta göndermez, onayınızı alıp `giden.csv` dosyasına taslak ekler. `Import smtp` kullanan `gercek-gonderim.task` ise gerçekten gönderir.

| Klasör | Görev | Ne gösterir |
|---|---|---|
| `temel` | `borc-raporu.task` | süz, topla, sırala, kaydet |
| | `odeme-durumu.task` | `Count` ve `Show`; dosya yazmaz |
| | `azalan-stok.task` | csv, boş hücreler, başı sıfırlı kodlar |
| | `stok-degeri.task` | `Remove`, çarpma, `Import tr` ile bölge biçimini açıkça yazmak |
| `rapor` | `temsilci-raporu.task` | iki dosyayı `Match` ile birleştirme |
| | `aciliyet.task` | `Add`, `Choose`, tabloya ad verip geri dönme |
| `eposta` | `hatirlatma.task` | her fatura için bir kez e-posta |
| | `haftalik-tahsilat.task` | rapor ve e-posta bir arada; haftada en çok bir kez |
| | `gercek-gonderim.task` | aynı hatırlatma, `Import smtp` ile gerçek gönderim (ayar ister) |
| `kutuphane` | `cok-gecikenler.task` | kendi `Step`'ini yazıp kullanmak (`lib/tahsilat.lib`) |
| | `ozet-liste.task` | başka kütüphaneyi kullanan kütüphane (`lib/rapor.lib`) |
| `gizlilik` | `maskeli-liste.task` | `Mask` ve `Only` ile kişisel veriyi çıkarmak |
| | `telefon-gizle.task` | deseni anlamlı adlı bir adımın arkasına saklamak (`lib/gizle.lib`) |
| `bolge` | `abd-siparisleri.task` | ABD sayı ve tarih biçimi, virgüllü csv (`Import en-us`) |

## Hepsini birden denemek

```
.venv/bin/pytest tests/test_samples.py
```

Bütün örnekler geçici bir klasörde kontrol edilir, denenir ve çalıştırılır; ekran çıktısı ve yazılan dosyalar `tests/expected/` içindekilerle
karşılaştırılır. Tarih hep 31.12.2026 sayılır, e-posta gönderilmez. Her çekirdek fiil ve her hazır kütüphane en az bir örnekte geçmek zorundadır.

Dilde bilerek bir şey değiştirdiyseniz ya da yeni örnek eklediyseniz beklenen sonuçları yenileyin ve **farkı okuyun**:

```
KOSTUR_UPDATE=1 .venv/bin/pytest tests/test_samples.py
git diff tests/expected
```

## Sonradan onaylamak

```
.venv/bin/kostur hazirla     samples/eposta/haftalik-tahsilat.task
.venv/bin/kostur bekleyenler samples/eposta
.venv/bin/kostur onayla      samples/eposta/haftalik-tahsilat.task
```

`kostur zamanla` aynı hazırlığı `When` satırındaki saatte yaptırır. Hazırlık e-posta göndermez; ayrıntısı [tanim.md](../docs/dil/tanim.md), bölüm 9.

## Gerçek gönderim

1. `samples/eposta/eposta.toml.ornek` dosyasını aynı klasöre `eposta.toml` adıyla kopyalayıp kendi sunucunuzu yazın. Bu dosya git'e girmez.
2. Şifreyi Anahtar Zinciri'ne ekleyin; komut şifreyi sorar, ekranda göstermez:
   `security add-generic-password -s kostur-smtp.example.com -a rapor@example.com -w`
   (`kostur-` sonrasına `sunucu`, `-a` sonrasına `kullanici` değerini yazın.)
3. Önce `dene`, sonra `calistir`. Onay sorusunda "gerçek gönderim" yazar.

Örnek adresler gerçek değildir; denemek için `musteriler.xlsx` içine kendi adresinizi yazın.

Fatura tarihleri 31.12.2026'ya göre hazırlandı; başka bir gün denerseniz geciken sayısı değişir.
