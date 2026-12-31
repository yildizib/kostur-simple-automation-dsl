# Örnek görevler

Örneklerde kullanılan sütunlar:

| Dosya | Sütunlar |
|---|---|
| `faturalar.xlsx` | Fatura No (metin), Müşteri Kodu (metin), Tutar (sayı), Son Ödeme (tarih), Ödendi (evet/hayır) |
| `musteriler.xlsx` | Müşteri Kodu (metin), Müşteri (metin), E-posta (metin), Temsilci (metin) |

## 1. Rapor: en çok borcu olanlar

> "Ödenmemiş faturaları müşteri koduna göre topla, büyükten küçüğe sırala, Excel'e kaydet."

```task
Unpaid total by customer

Import   excel
Use      faturalar.xlsx, borclar.xlsx

Do
  Open   faturalar.xlsx
  Keep   Ödendi is no
  Total  Tutar by Müşteri Kodu
  Sort   by Tutar, highest first
  Save   as borclar.xlsx
```

## 2. Hatırlatma: her fatura için bir e-posta

> "Vadesi geçen her fatura için müşteriye bir kez yaz."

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
    subject  "Ödeme hatırlatması: {Fatura No}"
    body     "Sayın {Müşteri}, {Fatura No} numaralı {Tutar} TL faturanızın vadesi geçti."

Ask me   before Email
Problem  E-posta is empty: skip and tell me
```

## 3. Birleşik iş: haftalık tahsilat takibi

> "Gecikenleri aciliyetine göre ayır, raporla. 30 günü geçenlere haftada en çok bir kez yaz."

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

  # yalnızca 30 günü geçenlere yazılır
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

Dikkat edilecek üç yer:

- `Total` satırında `E-posta` da var; olmasaydı `Email` adımı adresi bulamazdı.
- Mesaj "30 günden fazla gecikmiş" diyor, çünkü `Keep` daha yeni gecikmeleri eledi. "Toplam gecikmiş
  borcunuz" yazsaydı görev hatasız çalışır ama müşteriye yanlış bilgi giderdi.
- Müşteri kartı bulunmayan fatura rapora girer, e-postası atlanır ve bildirilir.

## 4. Kendi parçanı yazıp yeniden kullanmak

"Vadesi şu kadar gün geçmiş olanlar" birçok görevde lazım. Bir kez `lib/tahsilat.lib` içine yazılır:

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

Görev yalnızca kullanır:

```task
Invoices over 60 days late

Import   excel, tahsilat
Use      faturalar.xlsx, cok-gecikenler.xlsx

Do
  Open   faturalar.xlsx
  Keep   Ödendi is no
  Overdue
    due    Son Ödeme
    days   60
    late   gecikme
  Sort   by gecikme, highest first
  Save   as cok-gecikenler.xlsx
```

## 5. Maskeleyip paylaşmak

> "Müşteri listesini dışarıya vereceğim, e-postalar görünmesin."

```task
Masked customer list

Import   excel, maskeleme
Use      musteriler.xlsx, paylasim.xlsx

Do
  Open   musteriler.xlsx
  Mask
    from   E-posta
    first  2
    last   4
    into   maskeli e-posta
  Only   Müşteri Kodu, Temsilci, maskeli e-posta
  Save   as paylasim.xlsx
```

`Only` satırı olmasaydı asıl `E-posta` sütunu da dosyada kalırdı.
