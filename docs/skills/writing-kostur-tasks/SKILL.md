---
name: writing-kostur-tasks
description: Use when writing, editing, explaining or fixing a Koştur automation task (.task file), or a Koştur library (.lib file), when a user describes a recurring Excel, CSV, e-mail or data masking job to automate with Koştur, or when `kostur kontrol` reports an error ("sütunu yok", "izin yok", "diye bir adım yok", "tanınmıyor"). Koştur görevi yazma, düzeltme, açıklama.
---

# Koştur görevi yazma

Koştur'da görevi AI yazar, programlama bilmeyen biri okuyup onaylar. Doğru çalışan ama kişinin
okuyunca anlayamadığı görev başarısızdır. Çekirdek aşağıdakinden ibarettir: burada ya da import edilen
bir kütüphanede olmayan adım dilde yoktur.

## Çalışma sırası

1. **Sütunları öğren:** `kostur sutunlar dosya.xlsx`. Komut yoksa kişiden başlık satırını iste.
   Ad ve tip yeterlidir, müşteri verisini isteme.
2. **Görevi yaz.** Sütun adlarını başlıktaki gibi, harfi harfine kullan.
3. **Kontrol et:** `kostur kontrol gorev.task`, sonra `kostur dene gorev.task`. İkisi de dosya yazmaz, e-posta göndermez.
4. **Kişiye sun:** görev metni, dene sonucundaki satır sayıları ve bildirimler, varsayımların.

`kostur calistir` komutunu kişi verir. `kostur` kurulu değilse görevin denenmediğini açıkça söyle.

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
  Email  once per Müşteri every 7 days
    to       E-posta
    subject  "Ödeme hatırlatması"
    body     "Sayın {Müşteri}, 30 günden fazla gecikmiş {Tutar} TL ödemeniz var."

Ask me   before Email
Problem  E-posta is empty: skip and tell me
```

Bölümler bu sırayla yazılır. `Use` okunan ve yazılan her dosyayı, gerekiyorsa `Email` kelimesini içerir.
`When` ve `Problem` isteğe bağlıdır. Kütüphanenin içinden gönderilen e-posta da `Use` ve `Ask me` satırında yazmalıdır. `Email` varsa `Ask me before Email` zorunludur.
`Problem` için tek kalıp şablondakidir. `When` 0.1'de okunur ama zamanlayıcı yoktur.

## Fiiller

| Kalıp | Not |
|---|---|
| `Open <file \| given-name>` | ilk adım; o anki tablonun yerine geçer |
| `Call it <given-name>` | sonra `Open <given-name>` ile dönülür |
| `Match with <file \| given-name> by <column>` | sütun iki tabloda aynı adda olmalı; diğer tabloda anahtar tekrar edemez |
| `Keep <condition>` / `Remove <condition>` | satır süzer |
| `Add <new-column>: <expression \| "template">` | var olan sütun adı kullanılamaz |
| `Choose <new-column>` + seçenek satırları | ilk uyan kazanır; `otherwise` sonda ve zorunlu |
| `Sort by <column>[, highest first]` | |
| `Total <column> by <column>, ...` | yalnızca `by` sütunları ve toplam kalır |
| `Count by <column>, ...` | sonuç sütunu `count` |
| `Show` | ekrana yazar |
| `Save as <file>` | `.xlsx` / `.csv`; okunan dosyaya yazamaz |
| `Only <column>, ...` | yalnızca bu sütunlar kalır |

## Kütüphaneler

`Import` olmadan dosya bile açılamaz. Kütüphane adımı, altındaki `alan  değer` satırlarıyla yazılır; bütün alanlar zorunludur.

| Import | Getirdiği |
|---|---|
| `excel` | `.xlsx` |
| `csv` | `.csv` |
| `email` | `Email [once per <column> [every <n> days]]` alanlar: `to`, `subject`, `body`; tablodaki her satıra bir e-posta; göndermez, `giden.csv` dosyasına taslak yazar |
| `smtp` | aynı `Email` adımı, **gerçekten gönderir**; yalnızca kişi gerçek gönderim istediyse yaz, `email` ile birlikte import etme. Ayarlar `eposta.toml` dosyasında; şifreyi isteme, hiçbir dosyaya yazma |
| `maskeleme` | `Mask` alanlar: `from`, `first`, `last`, `into`; baştaki ve sondaki karakterler dışında hepsi `*` |
| `regex` | `Rewrite` (`from`, `pattern`, `with`, `into`), `Extract` (`from`, `pattern`, `into`) |
| `tr`, `en-us` | verideki sayı, tarih, evet/hayır biçimi; yazılmazsa `tr`. Görevdeki sabitleri değiştirmez; en çok biri import edilir |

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
- `over`, `under`, `before`, `after` sınırı içermez. "100 ve üzeri": `Remove Tutar under 100`.
- Koşulun sağı sabit değerdir. İki sütunu karşılaştırmak için önce farkı `Add` ile hesapla.
- Tarih: `31.12.2026`, `today`, `30 days ago`. Evet/hayır: `yes`, `no`.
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
| Bir kişi birden çok satırda mı? | önce `Total` ile birleştir |
| `Total` sonrasında gereken sütun kaldı mı? | `E-posta` sütununu `by` listesine yaz |
| Paylaşılan dosyada kişisel veri kaldı mı? | `Mask` asıl sütunu silmez; `Only` ile at. Maskelemede `Rewrite` kullanma, desen tutmazsa veri açık kalır |
| Boş ya da eşleşmeyen satır ne olacak? | varsayımını kişiye söyle |

## Dilde karşılığı yoksa

Döngü, değişken, `If`, `and`, ortalama, en büyük/en küçük, "geçen ay", ek dosya, dosya taşıma, PDF okuma ve web isteği
0.1'de yoktur. Böyle bir istek gelirse eksik kısmı kişiye söyle ve kalan
kısmı yaz. "Geçen ay" için iki sabit tarih kullanılabilir; her ay değiştirilmesi gerektiğini belirt.

Uzun bir işi tek dosyada büyütmek yerine küçük görevlere böl.
