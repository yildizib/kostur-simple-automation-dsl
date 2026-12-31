# Product

Status: accepted (2026-12-31)

## User

Programlama bilmeyen, işini Excel, Word ve e-postayla yürüten kişi (muhasebe, satış, sipariş takibi).
Görevi AI yazar; kişi okur, dener ve onaylar. Öncelik gelen belgeyi işleyen değil, tablodan belge ve mesaj üreten kullanıcıdadır.

## Problem

Müşteriye özel mektup, hatırlatma ve bilgilendirmeler Excel'den elle kopyalanarak hazırlanıyor. AI'ın yazdığı
Python betiğini ise bu kişi okuyup denetleyemiyor. Koştur görevi okunabilir; dosya yazma, gönderme ve onay noktaları görevin içinde görünür.

0.1.0 bu işi yarım yapıyor: satırları tek metinde birleştiremiyor,
satır başına Word belgesi üretemiyor ve e-postaya dosya ekleyemiyor.

## First release

0.2.0: bir Excel'deki sipariş kalemlerinden her müşteriye kendi Word belgesini üretmek ve onaydan sonra e-postaya ekleyip göndermek.
Bunun için önce satırları birleştiren `Join`, sonra satır başına Word belgesi ve e-posta eki gerekir.

Aynı sürümde, bu sırayla: `turkce` ve `txt`; `pdf` ve `xml` okuma; OCR.

## Out of scope

- OCR sonucunu kişi kontrol etmeden göndermek.
- Genel amaçlı programlama: değişken, döngü ve fonksiyon.
- Onaysız gönderim. Zamanlanan görev yalnızca hazırlar.
- Windows zamanlayıcısı ve PyPI yayını; ikisi de ayrı karar ister.

## Success measure

0.2.0 başarılıdır, eğer:

1. Tek bir görev, yüzlerce satırlık bir Excel'den her müşteriye kendi Word belgesini hazırlar ve onaydan sonra e-postasına ekler.
   Müşteri başına kalem sayısında sınır yoktur.
2. Her belgedeki kalemler ve genel toplam Excel'le birebir tutar; hiçbir belge başka müşteriye gitmez. Bunu otomatik testler kanıtlar.
3. Onay verilmeden hiçbir e-posta gitmez, aynı e-posta iki kez gönderilmez.
4. Programlama bilmeyen bir kişi görevi okuyup kime ne gideceğini doğru anlatır. Bunu geliştirici elle dener.
5. Tutar yazıyla yazılır, `.txt` okunup yazılır; metin içeren PDF ve e-fatura XML dosyası tablo olarak açılır; taranmış belgenin sonucu
   kişinin kontrolüne sunulur.

## Critical core

- Gönderim: onay, `once per` ve gönderim geçmişi. Hata, yanlış kişiye ya da iki kez e-posta demektir.
- Hesap ve eşleme: `Total`, `Match` ve yeni `Join`. Hata, müşteriye yanlış tutar ya da başkasının kalemini gösterir.
- Belge ile alıcının eşleşmesi: bir müşterinin belgesi başka müşteriye eklenmemelidir.
