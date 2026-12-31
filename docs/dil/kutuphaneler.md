# Kütüphaneler

Kütüphane, `Import` ile yeniden kullanılan otomasyon parçasıdır. Kütüphaneleri geliştirici ve AI yazar;
günlük kullanıcı yalnızca import eder. Kesin kurallar: [spec_tr.md](spec_tr.md), bölüm 16 ve 18.

```
görev (.task)  ─▶  kütüphane (.lib)  ─▶  sürücü (Python)
ne isteniyor       parça nasıl işliyor    dilde yapılamayan en alt iş
```

## Hazır kütüphaneler

| Import | Getirdiği | Ne yapar? |
|---|---|---|
| `excel` | `.xlsx` | Excel dosyası açar ve kaydeder |
| `csv` | `.csv` | CSV dosyası açar ve kaydeder |
| `email` | `Email` | her satır için e-posta hazırlar (`giden.csv` dosyasına taslak yazar) |
| `smtp` | `Email` | aynı adım, e-postayı **gerçekten gönderir** |
| `maskeleme` | `Mask` | değerin ortasını `*` ile gizler |
| `regex` | `Rewrite`, `Extract` | desenle değiştirir, desenle parça alır |
| `tr`, `en-us` | `Format` | verideki sayı, tarih ve evet/hayır yazımı; yazılmazsa `tr` |

### Email

```
Email  once per Fatura No every 7 days
  to       E-posta
  subject  "Ödeme hatırlatması"
  body     "Sayın {Müşteri}, {Tutar} TL ödemeniz gecikti."
```

- Tablodaki **her satır** için bir e-posta. `Use` içinde `Email`, sonda `Ask me before Email` gerekir.
- `once per` aynı değere ikinci kez göndermez; `every 7 days` ile 7 gün sonra yeniden gönderir. Zamanlanmış görevde
  bu olmazsa aynı kişi her çalışmada e-posta alır.
- Aynı değer iki satırda varsa görev durur; önce `Total` ile birleştirin.
- Bir alan boş kalıyorsa görev durur. Atlamak için: `Problem E-posta is empty: skip and tell me`.

#### Gerçek gönderim: `smtp`

`Import email` yerine `Import smtp` yazılır; `Email` adımı aynı kalır. İkisi birlikte import edilmez.
Görev klasörüne `eposta.toml` konur:

```toml
sunucu    = "smtp.example.com"
port      = 587
guvenlik  = "starttls"
kullanici = "rapor@example.com"
gonderen  = "Muhasebe <rapor@example.com>"
```

- **Şifre hiçbir dosyaya yazılmaz.** macOS Anahtar Zinciri'ne eklenir (komut şifreyi sorar):
  `security add-generic-password -s kostur-smtp.example.com -a rapor@example.com -w`.
  Başka sistemlerde `KOSTUR_SMTP_SIFRE` ortam değişkeni kullanılır; varsa önce ona bakılır.
- Şifrede yalnızca ASCII karakterler olmalı. İki adımlı doğrulamalı hesaplarda genellikle uygulama şifresi gerekir.
- Bağlantı her zaman şifrelidir. `guvenlik`: `starttls` (587) ya da `ssl` (465).
- Ayar ya da şifre eksikse görev soru sormadan durur, dosya da yazmaz.
- Sunucu bir adresi kabul etmezse o kayıt atlanır ve söylenir; sonraki çalışmada yeniden denenir.
- Bağlantı yarıda koparsa görev durur ve son iletinin kime gittiğini söyler. O ileti ulaşmış olabilir, yeniden çalıştırmadan önce bakın.
- `email` ile yazılan taslaklar gönderilmiş sayılmaz; `smtp`'ye geçince gerçek gönderimi engellemez.

### Mask

```
Mask
  from   Telefon
  first  0
  last   2
  into   maskeli telefon
```

`05321234567` → `*********67`. Değer çok kısaysa tamamı gizlenir. Asıl sütun tabloda kalır, kaydetmeden önce `Only` ile atın.

Maskelenmiş veri anonim veri demek değildir: baştaki ve sondaki karakterler ya da diğer sütunlar kişiyi yine de ele verebilir.
`dene` ve `debug` ekranı da asıl değerleri gösterir.

### Rewrite ve Extract

```
Extract
  from     Açıklama
  pattern  "F-\d{3}"
  into     fatura no
```

Desen tutmazsa `Rewrite` metni **olduğu gibi** bırakır, `Extract` boş bırakır. Bu yüzden maskeleme için `Mask` kullanın.
`Rewrite` yalnızca serbest metnin içindeki bilinen bir kalıbı değiştirmek içindir.

### Bölge biçimi

Veri dosyasındaki `1.250` Türkiye'de bin iki yüz elli, ABD'de bir virgül yirmi beştir. Hangisi olduğunu görevin import satırı söyler:

```
Import   csv, en-us
```

- Metin hücrelerinin okunmasını ve sayının, tarihin ekranda ve mesajlarda görünüşünü değiştirir.
- Görevdeki sabitleri değiştirmez: `1250.50` ve `31.12.2026` her yerde aynı yazılır.
- Bir görevde tek biçim olur. Yeni bölge için Python gerekmez:

```lib
Library de

Format
  decimal    ","
  thousands  "."
  date       "DD.MM.YYYY"
  yes        "ja"
  no         "nein"
```

## Kendi kütüphaneniz

Dosyayı görev klasöründe `lib/` altına koyun: `lib/tahsilat.lib`.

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

- **Tek kural:** Her `Step` o anki tabloyu alır, yeni bir tablo bırakır.
- **Parametreler** gövdede adıyla kullanılır. Hepsi zorunludur.
- **Yeni sütun ekliyorsanız** adını `new column` ile çağırandan alın; yoksa adım iki kez kullanıldığında adlar çakışır.
- **İzin veremezsiniz:** Kütüphane dosya açıyor ya da e-posta gönderiyorsa bu, görevin `Use` ve `Ask me` satırında da yazmalıdır.
- **Kontrol:** `kostur kontrol lib/tahsilat.lib`

| Parametre tipi | Çağıran ne yazar? |
|---|---|
| `column` | var olan bir sütunun adı |
| `new column` | eklenecek sütunun adı |
| `text`, `number`, `date`, `yes/no` | sabit; `Native` adımda ifade de olur |
| `pattern` | tırnak içinde ham desen; `\` ve `{}` olduğu gibi kalır |

Kütüphane başka kütüphaneyi import edebilir. Örneğin regex'i anlamlı bir adın arkasına saklamak için:

```lib
Library fatura

Import   regex

Step     InvoiceNumber
  text     column
  number   new column
Do
  Extract
    from     text
    pattern  "F-\d{3}"
    into     number
```

## Native: Python'a bağlanmak

Dilde yapılamayan iş, kurulu bir Python sürücüsüne bağlanır:

| Yazılışı | Sürücü ne yapar? | Örnek |
|---|---|---|
| `Native read with x, write with x` (`File` altında) | dosyayı ham satırlara çevirir, tabloyu yazar | excel, csv |
| `Native send with x` | her satırı dışarı gönderir | e-posta, SMS |
| `Native calculate with x, gives text` | her satır için bir değer hesaplar | maske, regex |

`.lib` dosyası Python kodu içeremez, yalnızca kurulu sürücünün adını yazar. Sürücü bilgisayara tam erişebilir; yalnızca
güvendiğiniz sürücüleri kurun. İzin, onay, `once per` ve geçmiş çekirdektedir; yeni bir `send` adımı bunları hazır alır.
