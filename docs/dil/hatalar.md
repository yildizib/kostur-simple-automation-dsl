# Hata rehberi

Hata mesajını hem kişi hem AI okur. Bu yüzden her mesaj satırı, sorunu ve mümkünse çözümü söyler:

```
Satır 9: 'Müsteri' sütunu yok. 'Müşteri' mi demek istediniz? Olanlar: Müşteri, Tutar, E-posta
```

Her mesajın sonunda bir kod bulunur (`[K301]`). Bütün kodlar: [spec_tr.md](spec_tr.md), bölüm 15.
Aşağıda en sık görülenler var.

## İş başlamadan bulunanlar (`kontrol`)

| Mesaj | Nedeni | Çözümü |
|---|---|---|
| `'Delete' diye bir adım yok.` | çekirdekte ya da import edilen kütüphanelerde olmayan kelime | listeden bir fiil seçin |
| `'Email' tanınmıyor. Import email ekleyin.` | kütüphane import edilmemiş | `Import` satırına ekleyin |
| `'.xlsx' tanınmıyor. Import excel ekleyin.` | dosya türünün kütüphanesi yok | `Import` satırına ekleyin |
| `When satırı anlaşılmadı: ...` | zaman, dört kalıptan birine uymuyor | iletideki kalıplardan birini yazın, örneğin `every Monday at 09:00` |
| `Email için 'subject' eksik.` | alan yazılmamış | eksik alanı adımın altına ekleyin |
| `Total şöyle yazılır: Total <column> by <column>` | kalıba uymayan satır | gösterilen kalıbı kullanın |
| `'X' sütunu yok.` | ad yanlış ya da `Total` sonrası sütun düştü | `kostur sutunlar` ile adı alın; `by` listesine ekleyin |
| `'X' sütununda tarih var, ama sayı ile karşılaştırılıyor.` | yanlış işleç ya da değer | tarihte `before`/`after`, sayıda `over`/`under` |
| `'X' sütununda karışık tipler var.` | Excel'de sayı ile metin bir arada | söylenen satırı Excel'de düzeltin |
| `'1.250,50' görevde böyle yazılmaz. 1250.50 yazın.` | Türkçe sayı biçimi | ondalık için nokta |
| `'X' için izin yok. Use satırına ekleyin.` | dosya ya da `Email` izinli değil | kişi onaylarsa `Use` içine ekleyin |
| `Email için onay satırı gerekli.` | `Ask me` eksik | `Ask me before Email` |
| `'X' görevin okuduğu dosya, üzerine yazılamaz.` | `Save` kaynağa yazıyor | başka bir dosya adı verin |
| `'X' sütunu zaten var.` | `Add` ya da `Choose` var olan adı kullanıyor | yeni bir ad verin |
| `Choose son satırı otherwise olmalı.` | varsayılan değer yok | `"..." otherwise` ekleyin |
| `'Step' yalnızca .lib dosyasında kullanılır.` | kütüphane kelimesi görevde | tanımı bir `.lib` dosyasına taşıyın |
| `Satır 12 (tahsilat.lib, satır 8): ...` | hata kütüphanenin içinde | önce çağrıdaki alanlara, sonra `.lib` dosyasına bakın |

## Hesap sırasında bulunanlar

Bunlar veriye bağlıdır. Hiçbir dosya yazılmadan ve e-posta hazırlanmadan görev durur.

| Mesaj | Çözümü |
|---|---|
| `musteriler.xlsx içinde 'M2' iki kez geçiyor.` | Excel'deki çift kaydı düzeltin |
| `'Müşteri' için 'Demir Ltd' iki satırda var.` (`once per`) | önce `Total ... by Müşteri, E-posta` ile birleştirin |
| `Bazı satırlarda 'E-posta' boş.` | `Problem E-posta is empty: skip and tell me` |
| `Excel'de 17. satırda #N/A var.` | hücreyi Excel'de düzeltin |
| `17. satırda sıfıra bölünüyor.` | önce `Remove <column> is 0` |

## Gerçek gönderim (`smtp`)

| Mesaj | Ne oldu? | Çözümü |
|---|---|---|
| `Email gönderilemez: ayar dosyası yok. ...` | hiçbir şey yapılmadı | görev klasörüne `eposta.toml` koyun: [kutuphaneler.md](kutuphaneler.md) |
| `Email gönderilemez: ... için şifre bulunamadı. ...` | hiçbir şey yapılmadı | iletideki komutla şifreyi Anahtar Zinciri'ne ekleyin |
| `Email durdu: ... bağlantı koptu, ulaşıp ulaşmadığı bilinmiyor ...` | önceki kayıtlar gönderildi | yeniden çalıştırmadan önce son kişiye ulaşıp ulaşmadığına bakın |

## Sonradan onay ve zamanlama

Bu hataların hiçbirinde onay bekleyen içerik uygulanmaz.

| Kod | Ne oldu? | Çözümü |
|---|---|---|
| K510 | görev ya da kullandığı kütüphane hazırlıktan sonra değişti | `kostur hazirla` ile yeniden hazırlayın |
| K511 | bekleyenleri saklayan dosya okunamıyor | `kostur hazirla` ile yeniden hazırlayın |
| K512 | aynı klasörde başka bir `kostur` çalışıyor | bitmesini bekleyin; açık kalmış bir onay sorusu olabilir |
| K503 (`zamanla`) | sistem zamanlamayı kabul etmedi | iletideki nedeni giderip yeniden deneyin |

## Bildirimler

Görevi durdurmaz, sonda `!` ile listelenir:

- `musteriler.xlsx içinde bulunamadı: M5`
- `'E-posta' boş, atlandı: <kayıt>`
- `sunucu <adres> adresini kabul etmedi: ...` (`smtp`; sonraki çalışmada yeniden denenir)
- `2 kayda daha önce gönderilmiş, tekrar gönderilmedi`
