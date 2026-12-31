---
name: writing-kostur-tasks
description: Use when writing, editing, explaining or fixing a Koştur automation task (.task file), or a Koştur library (.lib file), when a user describes a recurring Excel, CSV, e-mail or data masking job to automate with Koştur, or when `kostur kontrol` reports an error ("sütunu yok", "izin yok", "diye bir adım yok", "tanınmıyor"). Koştur görevi yazma, düzeltme, açıklama.
---

# Koştur görevi yazma

Koştur'da görevi AI yazar, programlama bilmeyen biri okuyup onaylar. Doğru çalışan ama kişinin
okuyunca anlayamadığı görev başarısızdır. Bu sayfada ya da import edilen bir kütüphanede olmayan adım dilde yoktur; uydurma.

## Çalışma sırası

1. **Sütunları öğren:** `kostur sutunlar dosya.xlsx`. Komut yoksa kişiden başlık satırını iste.
   Ad ve tip yeterlidir, müşteri verisini isteme. Çıktıdaki `boş hücre` sayısı, o satırlara ne olacağını kararlaştırman gerektiğini gösterir.
   Yabancı dosyada `kostur sutunlar dosya.csv --format en-us` dene; tarih `metin`, sayı `karışık` görünüyorsa biçim yanlıştır.
2. **Görevi yaz.** Sütun adlarını başlıktaki gibi, harfi harfine kullan.
3. **Kontrol et:** `kostur kontrol gorev.task`, sonra `kostur dene gorev.task`. İkisi de dosya yazmaz, e-posta göndermez.
   Hata iletisi satırı ve çoğu zaman çözümü söyler. `dene` satır sayılarını gösterir; üretilen değerlere bakmak için geçici bir `Show` ekle, sonra sil.
4. **Kişiye sun:** görev metni, dene sonucundaki satır sayıları ve bildirimler, varsayımların.
   `When` yazdıysan şunları söyle: zamanlamayı kişi `kostur zamanla gorev.task` ile kurar (macOS ve Linux); görev o saatte yalnızca
   hazırlanır, hiçbir şey göndermez; kişi `kostur onayla gorev.task` ile onaylar; bilgisayar kapalıysa macOS'ta o çalışma
   kaçırılır, Linux'ta sonraki oturum açılışında yapılır.

`kostur calistir`, `onayla` ve `zamanla` komutlarını kişi verir. `kostur` kurulu değilse görevin denenmediğini açıkça söyle.

## Şablon

```task
Weekly collection follow-up

Import   excel, email
When     every Monday at 09:00
Use      faturalar.xlsx, musteriler.xlsx, tahsilat.xlsx, Email

Do
  Open   faturalar.xlsx
  Keep   Ödendi is no
  Keep   Son Ödeme before today
  Add    gecikme: today - Son Ödeme
  Match  with musteriler.xlsx by Müşteri Kodu
  Choose durum
    "acil"        when gecikme over 60
    "uyarı"       when gecikme over 30
    "hatırlatma"  otherwise
  Call   it geciken faturalar

  Sort   by gecikme, highest first
  Save   as tahsilat.xlsx

  Open   geciken faturalar
  Keep   durum is acil or durum is uyarı
  Total  Tutar by Müşteri, E-posta
  Email  once per E-posta every 7 days
    to       E-posta
    subject  "Ödeme hatırlatması"
    body     "Sayın {Müşteri}, 30 günden fazla gecikmiş {Tutar} TL ödemeniz var."

Ask me   before Email
Problem  E-posta is empty: skip and tell me
```

Bölüm sırası sabittir: `Import`, `When`, `Use`, `Do`, `Ask me`, `Problem`. `Ask me` ve `Problem` bütün adımlardan **sonra**, dosyanın sonunda yazılır.
`Use`, görevde adı geçen her dosyayı (`Save` ile yazılacak olan dahil) ve gerekiyorsa `Email` kelimesini içerir; `giden.csv` yazılmaz, onu kütüphane oluşturur.
`When` ve `Problem` isteğe bağlıdır. Kütüphanenin içinden gönderilen e-posta da `Use` ve `Ask me` satırında yazmalıdır. `Email` varsa `Ask me before Email` zorunludur.
`Problem` için tek kalıp şablondakidir. `When` kalıpları yalnızca şunlardır: `every day at 09:00`, `every weekday at 09:00`, `every Monday at 09:00`, `every month on day 1 at 09:00` (gün 1-28).

## Fiiller

| Kalıp | Not |
|---|---|
| `Open <file \| given-name>` | ilk adım; o anki tablonun yerine geçer |
| `Call it <given-name>` | sonra `Open <given-name>` ile dönülür |
| `Match with <file \| given-name> by <column>` | sütun iki tabloda aynı adda olmalı; diğer tabloda anahtar tekrar edemez. Adlar farklıysa önce kopyala: `Add No: [Tedarikçi No]`, sonra `by No`. Karşılığı olmayan satır kalır, gelen sütunları boş olur |
| `Keep <condition>` / `Remove <condition>` | satır süzer |
| `Add <new-column>: <expression \| "template">` | var olan sütun adı kullanılamaz. Satır tutarı: `Add tutar: Adet * Birim Fiyat` |
| `Choose <new-column>` + seçenek satırları | ilk uyan kazanır; `otherwise` sonda ve zorunlu |
| `Sort by <column>[, highest first]` | yazılmazsa küçükten büyüğe, eskiden yeniye; boşlar sonda |
| `Total <column> by <column>, ...` | yalnızca `by` sütunları ve toplam kalır; `by` değeri boş satırlar da bir grup olur |
| `Count by <column>, ...` | yalnızca `by` sütunları ve `count` kalır |
| `Show` | ekrana yazar |
| `Save as <file>` | `.xlsx` / `.csv`; okunan dosyaya yazamaz |
| `Only <column>, ...` | yalnızca bu sütunlar kalır |

## Kütüphaneler

`Import` olmadan dosya bile açılamaz. Geçen **her** uzantının kütüphanesi yazılır: `.csv` okuyup `.xlsx` kaydeden görev `Import csv, excel` ister. Kütüphane adımı, altındaki `alan  değer` satırlarıyla yazılır; bütün alanlar zorunludur.

| Import | Getirdiği |
|---|---|
| `excel` | `.xlsx` |
| `csv` | `.csv` |
| `email` | `Email [once per <column> [every <n> days]]` alanlar: `to`, `subject`, `body`; tablodaki her satıra bir e-posta; göndermez, `giden.csv` dosyasına taslak yazar |
| `smtp` | aynı `Email` adımı, **gerçekten gönderir**; yalnızca kişi gerçek gönderim istediyse yaz, `email` ile birlikte import etme. Şifreyi isteme, hiçbir dosyaya yazma. Kişi görev klasörüne `eposta.toml` koyar: `sunucu`, `port`, `guvenlik` (`starttls`/`ssl`), `kullanici`, `gonderen`; şifreyi `security add-generic-password -s kostur-<sunucu> -a <kullanici> -w` ile ekler |
| `maskeleme` | `Mask` alanlar: `from`, `first`, `last`, `into`; baştaki `first`, sondaki `last` karakter dışında hepsi `*`; sayı sütununda da çalışır |
| `regex` | `Rewrite` (`from`, `pattern`, `with`, `into`): eşleşmeleri değiştirir, `with ""` siler, eşleşme yoksa metin aynen kalır. `Extract` (`from`, `pattern`, `into`): ilk eşleşme, yoksa boş |
| `tr`, `en-us` | verideki sayı, tarih, evet/hayır biçimi; yazılmazsa `tr`. Görevdeki sabitleri değiştirmez; en çok biri import edilir |

Desen hep tırnak içindedir. Telefon gibi elle yazılmış alanların biçimi değişir (`0533 222 33 44`); maskelemeden önce ayırıcıları sil:

```
  Rewrite
    from     Telefon
    pattern  "[^0-9]"
    with     ""
    into     sade telefon
  Mask
    from     sade telefon
    first    0
    last     4
    into     gizli telefon
```

**`once per`:** Kişiyi ad değil, tekil bir sütun belirler (`E-posta`, müşteri kodu); aynı adda iki kişi olabilir. `every` yoksa aynı değere bir daha
**hiç** gönderilmez. Tek sütun alır; "aynı aidat için bir kez" gibi durumlarda önce anahtar yap: `Add aidat: "{Daire} {Son Ödeme}"`.

**Ortalama:** hazır fiil yoktur, toplam ile sayıdan hesaplanır:

```
  Open   odemeler.xlsx
  Count  by Öğrenci No
  Call   it adetler

  Open   odemeler.xlsx
  Total  Tutar by Öğrenci No
  Match  with adetler by Öğrenci No
  Add    ortalama: Tutar / count
```

**Yinelenen satırları atma:** hazır fiil yoktur; `Count by` ile bütün sütunlar yazılır (`Count by Ad, Telefon, Şehir`), sonra `Only` ile `count` atılır.

Görev klasöründeki `lib/` içinde başka kütüphaneler olabilir; yazmadan önce bak. Aynı adımlar birkaç görevde geçiyorsa yeni bir
`.lib` öner:

```lib
Library tahsilat

Step     Overdue
  due    column
  days   number
  late   new column
Do
  Keep   due before today
  Add    late: today - due
  Keep   late over days
```

Parametre tipleri: `text`, `number`, `date`, `yes/no`, `column`, `new column`, `pattern`. `Do` yerine `Native` yalnızca kurulu bir Python
sürücüsüne bağlanır; olmayan bir sürücü adı uydurma, gerekiyorsa kişiye söyle.

## Koşul ve değerler

- İşleçler: `is`, `is not`, `over`, `under`, `before`, `after`, `contains`, `is empty`, `is not empty`.
- Veya: `şehir is Aydın or şehir is İzmir` (iki yanı da tam koşul). Ve: alt alta iki `Keep`.
- `over`, `under`, `before`, `after` sınırı içermez. "100 ve üzeri": `Remove Tutar under 100`. `Choose` içinde "500 ve üstü büyük, 100 ve üstü orta" için
  küçükten başla: önce `"küçük"  when Tutar under 100`, sonra `"orta"  when Tutar under 500`, en sonda `"büyük"  otherwise`. `499.99` gibi yaklaşık sınır yazma.
  `otherwise` boş değeri de alır; sütunda boş hücre varsa ilk seçenek `"bilinmiyor"  when Tutar is empty` olsun.
- Koşulun sağı sabit değerdir. İki sütunu karşılaştırmak için önce farkı `Add` ile hesapla.
- Tarih: `31.12.2026`, `today`, `30 days ago`; ay ve yıl birimi yok (5 yıl: `before 1825 days ago`, yaklaşık olduğunu söyle; 3 yıl 1095 gün).
  Aralık ayı: `Keep Tarih after 30.11.2026` ve `Keep Tarih before 01.01.2027`; yılı varsaydığını söyle. `before today` bugünü içermez.
- Evet/hayır: `yes`, `no`.
- Sayı: `1250.50`. Ondalık nokta, binlik ayırıcı yok.
- Hesap: `+ - * /` ve parantez, iki yanı boşluklu. `tarih - tarih` gün sayısı verir; tarihe sayı eklenmez.
- Metin: `"Sayın {Müşteri}"`; tırnak için `""`, yeni satır için `\n`.
- Adında `by`, `to`, `is`, `or`, virgül ya da iki nokta geçen sütun: `[Paid by]`. Hesapta parantezli adlar da: `[Tutar (TL)]`.
- Dosyalar görevle aynı klasörde ya da alt klasöründe olur; mutlak yol ve `..` yazılamaz.
- Boş hücre yalnızca `is empty` ve `is not <literal>` koşullarına uyar. Boş değerle yapılan hesap ve metin boş olur.
- `#` ile başlayan satır yorumdur.

## Kişiye sunmadan önce bak

Kontrol komutu bunları yakalayamaz, çünkü görev hatasız çalışır:

| Soru | Örnek |
|---|---|
| Mesajdaki cümle, süzülen veriyle hâlâ doğru mu? | `Keep` 30 günden yeni gecikmeleri elediyse "toplam borcunuz" yanlıştır |
| Tekrar çalışınca aynı kişiye yeniden yazar mı? | `once per` ekle |
| Bir kişi birden çok satırda mı? | önce `Total` ile birleştir; aynı adlı iki kişi için ada değil `E-posta` gibi tekil sütuna bak |
| `Total` sonrasında gereken sütun kaldı mı? | `E-posta` sütununu `by` listesine yaz |
| Dosya gereğinden fazla kişisel veri taşıyor mu (TC, maaş, telefon)? Paylaşılan dosyada kaldı mı? | `Mask` asıl sütunu silmez; `Only` ile at. Gizlemeyi `Mask` yapar; `Rewrite` yalnızca ondan önce ayırıcı silmek içindir, çünkü desen tutmazsa veri açık kalır |
| Boş ya da eşleşmeyen satır ne olacak? | varsayımını kişiye söyle. `dene` bildirimlerinde `B01` boş olduğu için atlanan, `B02` diğer tabloda karşılığı bulunmayan satırdır |
| İstek iki türlü okunabiliyor mu? | "toplam borç" yalnızca gecikenler mi, bütün ödenmeyenler mi? Hangisini seçtiğini söyle |

## Dilde karşılığı yoksa

Döngü, değişken, `If`, `and`, en büyük/en küçük, "geçen ay", ek dosya, dosya taşıma, PDF okuma ve web isteği
0.1'de yoktur. Böyle bir istek gelirse eksik kısmı kişiye söyle ve kalan
kısmı yaz. Geriye bir şey kalmıyorsa istenen dosyanın adıyla başka bir sonuç üretme; önce kişiye sor. "Geçen ay" için iki sabit tarih kullanılabilir; her ay değiştirilmesi gerektiğini belirt.

Uzun bir işi tek dosyada büyütmek yerine küçük görevlere böl.
