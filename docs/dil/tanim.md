# Koştur dil tanımı

Sürüm 0.1 (taslak). Dili insan için anlatır. Bağlayıcı kurallar [spec.md](spec.md) içindedir (Türkçesi: [spec_tr.md](spec_tr.md)); çelişirse `spec.md` geçerlidir.
Fiillerin ayrıntısı: [fiiller.md](fiiller.md) · Hatalar: [hatalar.md](hatalar.md) · Örnekler: [ornekler.md](ornekler.md)

## 1. Dil ne işe yarar?

Koştur, AI'ın yazdığı ve programlama bilmeyen birinin okuyup onayladığı bir otomasyon dilidir.
Tablolarla çalışır: açar, satırları süzer, hesaplar, birleştirir, kaydeder. Excel, CSV, e-posta ve maskeleme gibi
işleri kütüphaneler getirir: [kutuphaneler.md](kutuphaneler.md).

Üç temel fikir:

1. **Her adım bir fiille başlar** ve o anki tablonun üzerinde çalışır.
2. **Veri yerinde değişmez.** Her adım yeni bir tablo üretir, kaynak dosyaya dokunulmaz.
3. **Dışarıya etkisi olan her şey görünürdür.** İzinler `Use`, onaylar `Ask me` satırında yazar.

Değişken, döngü ve fonksiyon yoktur.

## 2. Görev dosyası

Uzantı `.task`, kodlama UTF-8. Bir dosya bir görevdir.

```task
Late invoice reminders

Import   excel, email
When     every weekday at 09:00
Use      faturalar.xlsx, musteriler.xlsx, Email

Do
  Open   faturalar.xlsx
  Keep   Ödendi is no
  Keep   Son Ödeme before today
  Match  with musteriler.xlsx by Müşteri Kodu
  Email  once per Fatura No
    to       E-posta
    subject  "Ödeme hatırlatması"
    body     "Sayın {Müşteri}, {Tutar} TL ödemeniz gecikti."

Ask me   before Email
Problem  E-posta is empty: skip and tell me
```

| Bölüm | Kişinin sorusu | Zorunlu mu? |
|---|---|---|
| ilk satır | Bu görevin adı ne? | evet |
| `Import` | Hangi hazır parçaları kullanıyor? | dosya, e-posta ya da başka bir parça varsa |
| `When` | Ne zaman çalışacak? | hayır; zamanlamayı `kostur zamanla` kurar (bölüm 9) |
| `Use` | Nelere dokunabilir? | dosya ya da e-posta kullanılıyorsa |
| `Do` | Ne yapacak? | evet |
| `Ask me` | Bana nerede soracak? | `Email` varsa |
| `Problem` | Gönderirken bir bilgi boşsa? | hayır |

- Bölümler yukarıdaki sırayla yazılır. `Problem` birden çok kez, diğerleri en çok bir kez geçer.
- `Use`, okunan ve yazılan bütün dosyaları ve gerekiyorsa `Email` kelimesini içerir.
- `Ask me before` ardından `Email`, `Save` ya da ikisi virgülle yazılır.
- `Problem` için tek kalıp vardır: `<column> is empty: skip and tell me`.
- `When` dört biçimde yazılır: `every day at 09:00`, `every weekday at 09:00` (pazartesi-cuma), `every Monday at 09:00`,
  `every month on day 1 at 09:00`. Ayın günü en çok 28 olabilir, çünkü 29-31 her ayda yoktur.

## 3. Yazım kuralları

- Satır başına bir adım. Kütüphaneden gelen adımların bilgileri altına `alan  değer` olarak yazılır. Bölüm adları satır başında, adımlar girintili yazılır.
- Fiiller ve bölüm adları büyük harfle başlar (`Keep`), diğer dil kelimeleri küçüktür (`before`).
- Kelimeler arasındaki fazladan boşluk önemsizdir; hizalamak serbesttir.
- `#` ile başlayan satır yorumdur. Adımın sonuna yorum yazılamaz.
- Dosyalar görev dosyasının klasöründe ya da onun alt klasörlerinde durur.

### Adlar

- Sütun adı, dosyadaki başlıkla birebir aynı yazılır: `Son Ödeme`, `E-posta`. Boşluk içerebilir.
- Adın içinde virgül, iki nokta, ` or `, ` by `, ` to `, ` is ` gibi dilin kendi kelimesi ya da işareti
  varsa köşeli parantez kullanılır: `[Paid by]`. Her sütun parantezle yazılabilir.
  Hesapta `Tutar (TL)` gibi adlar da parantez ister: `[Tutar (TL)]`.
- Dosya adında uzantı vardır (`rapor.xlsx`); `Call it` ile verilen adda uzantı olmaz.

### Metinler

- Çift tırnak içinde yazılır. İçine tırnak koymak için `""`, yeni satır için `\n` kullanılır.
- `{Sütun}` yerine o satırdaki değer gelir. Süslü parantezin kendisi için `{{` ve `}}` yazılır.
- Sayılar metinde `12.500,50`, tarihler `31.12.2026`, evet/hayır ise `evet` / `hayır` görünür.

### Kütüphane kelimeleri

`Library`, `Step`, `File` ve `Native` yalnızca `.lib` dosyalarında kullanılır.

## 4. Değerler

Tip yazılmaz, veriden anlaşılır.

| Tip | Görevde yazılışı | Excel ve CSV'de okunuşu |
|---|---|---|
| Sayı | `1000`, `0.20`, `1250.50` | sayı hücresi, `1.250,50`, `1.250` (bin iki yüz elli), `1.25` |
| Tarih | `31.12.2026`, `2026-12-31`, `today`, `30 days ago` | tarih hücresi ve aynı iki biçim |
| Evet/hayır | `yes`, `no`, `evet`, `hayır` | aynı kelimeler |
| Metin | `Aydın` ya da `"Aydın"` | geri kalan her şey |
| Boş | yalnızca `is empty` / `is not empty` | boş hücre |

- Görev dosyasında ondalık ayırıcı yalnızca noktadır, binlik ayırıcı yoktur.
- Veri dosyasındaki yazım bölgeye göre değişir. Tablo Türkiye biçimini gösterir; ABD biçimli veri için `Import en-us` yazılır.
- Sıfırla başlayan rakam dizileri metindir: `001`, `05321234567`. Böylece kodlar ve telefonlar bozulmaz.
- Tırnaklı değer her zaman metindir: `"2026"`. Metin sütununda tırnaksız değer de metin sayılır.
- Değerin içinde virgül ya da ` or ` geçiyorsa tırnak gerekir.

## 5. Koşullar

`Keep`, `Remove` ve `Choose` içinde kullanılır.

| Yazılış | Tipi | Anlamı |
|---|---|---|
| `is`, `is not` | hepsi | eşit, eşit değil |
| `over`, `under` | sayı | büyük, küçük (sınır dahil değil) |
| `before`, `after` | tarih | önce, sonra (o gün dahil değil) |
| `contains` | hepsi | ekranda görünen metin bunu içeriyor |
| `is empty`, `is not empty` | hepsi | hücre boş, dolu |

- **Veya:** `or` ile yazılır ve her iki yanı tam bir koşuldur: `şehir is Aydın or şehir is İzmir`.
- **Ve:** alt alta iki `Keep` yazılır. `and` yoktur.
- `is` ve `contains` büyük/küçük harfe bakmaz; `I`, `İ`, `ı`, `i` aynı sayılır.
- Bir koşulun sağı sabit bir değerdir, başka bir sütun olamaz. İki sütunu karşılaştırmak için önce farkı
  `Add` ile hesaplayın.

**Boş hücreler:** Boş hücre `is empty` ve `is not <literal>` koşullarına uyar, diğerlerine uymaz.

## 6. Hesaplar

`Add` içinde yazılır.

- İşlemler `+ - * /` ve parantez. Çarpma ve bölme önce yapılır. İşlemin iki yanında boşluk olur;
  bu yüzden `E-posta` bir çıkarma değildir.
- Sayılar kendi aralarında hesaplanır. Tarihlerde yalnızca `tarih - tarih` vardır, sonuç gün sayısıdır.
- Değerlerden biri boşsa sonuç boştur, sıfır sayılmaz.
- `{Sütun}` içeren bir metinde o sütun boşsa metnin tamamı boş olur.
- Sıfıra bölme görevi durdurur.

## 7. Çalışma kuralları

1. **Kontrol önce gelir.** Yazım, sütun, tip ve izin hatalarının hepsi iş başlamadan listelenir.
2. **Önce hesap, sonra etki.** `Save` ve gönderimler, bütün adımlar başarıyla hesaplandıktan sonra sırayla
   uygulanır. Hesapta hata çıkarsa hiçbir dosya yazılmaz.
3. **İzin:** `Use` satırında olmayan dosyaya ya da e-postaya erişilemez. Kütüphane kendine izin veremez.
4. **Onay:** `Email` onaysız çalışmaz. `Save`, var olan bir dosyanın üzerine yazacaksa her zaman sorar.
   Onay sorulamıyorsa cevap "hayır" sayılır.
5. **Kaynak korunur:** `Save`, görevin açtığı ya da eşleştirdiği bir dosyaya yazamaz.
6. **Atlanan her şey söylenir:** boş adres, eşleşmeyen kayıt, daha önce gönderilmiş e-posta.

`Import email` e-postayı göndermez, `giden.csv` dosyasına taslak yazar. Gerçekten göndermek için `Import smtp` yazılır
([kutuphaneler.md](kutuphaneler.md)). Onay sorusu hangisi olduğunu söyler.

## 8. Tabloyu okuma

- Excel için `Import excel`, CSV için `Import csv` gerekir. Excel'de ilk sayfa okunur; CSV'de ayırıcı (`;`, sekme ya da `,`) dosyadan anlaşılır.
- Başlık satırı, ilk 10 satır içinde hücrelerinin hepsi metin olan en dolu satırdır. Üstteki
  "2026 Fatura Listesi" gibi başlıklar atlanır.
- Tamamen boş satırlar atlanır. Aynı adda iki sütun hatadır.

## 9. Zamanlama ve sonradan onay

Görev siz bilgisayarın başında değilken hazırlanabilir, onayı sonra verirsiniz:

| Komut | Ne yapar? |
|---|---|
| `kostur hazirla gorev.task` | hesaplar, soru istemeyen dosyaları yazar, kalan her şeyi onayınız için saklar |
| `kostur bekleyenler` | klasörde bekleyenleri ya da başarısız olan hazırlığı gösterir |
| `kostur onayla gorev.task` | saklanan içeriğin tamamını gösterir, sorar, evet derseniz uygular |
| `kostur zamanla gorev.task` | hazırlığı `When` satırındaki zamanda kendiliğinden yaptırır (macOS ve Linux) |
| `kostur zamanla --liste`, `kostur zamanla --kaldir gorev.task` | zamanlamaları listeler, birini kaldırır |

- **Zamanlanan görev hiçbir zaman kendiliğinden göndermez.** Yalnızca hazırlar ve bir bildirim gösterir. Bildirimde müşteri bilgisi yazmaz.
- Onayladığınız şey hazırlanmış olandır; Excel dosyası sonradan değişse de saklanan içerik gönderilir. Bu yüzden `onayla` hazırlık tarihini gösterir.
- Görev ya da kullandığı `lib/` dosyası sonradan değiştiyse `onayla` uygulamaz, yeniden hazırlamanızı ister.
- Yeni hazırlık öncekinin yerine geçer; onaylanmamış eski içerik birikmez.
- "Hayır" derseniz silinip silinmeyeceği ayrıca sorulur. Silmezseniz beklemeyi sürdürür.
- O saatte bilgisayar uykudaysa hazırlık uyanınca yapılır. **Bilgisayar kapalıysa ya da oturum açık değilse** macOS'ta o çalışma
  kaçırılır, Linux'ta sonraki oturum açılışında bir kez yapılır.
- Görev Masaüstü, Belgeler, İndirilenler ya da iCloud Drive içindeyse macOS arka planda erişime izin vermeyebilir; `zamanla` bunu söyler.
- Linux'ta `systemd` gerekir; masaüstü dağıtımlarının çoğunda vardır. Bildirim için `notify-send` kurulu olmalıdır.

## 10. Gramer

Tam gramer, AST, tip kuralları ve hata kodları: [spec_tr.md](spec_tr.md).
