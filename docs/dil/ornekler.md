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

When     every weekday at 09:00
Use      faturalar.xlsx, musteriler.xlsx, Email

Do
  Open   faturalar.xlsx
  Keep   Ödendi is no
  Keep   Son Ödeme before today
  Match  with musteriler.xlsx by Müşteri Kodu
  Add    mesaj: "Sayın {Müşteri}, {Fatura No} numaralı {Tutar} TL faturanızın vadesi geçti."
  Email  mesaj to E-posta, once per Fatura No

Ask me   before Email
Problem  E-posta is empty: skip and tell me
```

## 3. Birleşik iş: haftalık tahsilat takibi

> "Gecikenleri aciliyetine göre ayır, raporla. 30 günü geçenlere haftada en çok bir kez yaz."

```task
Weekly collection follow-up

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
  Add    mesaj: "Sayın {Müşteri}, 30 günden fazla gecikmiş {Tutar} TL ödemeniz var."
  Email  mesaj to E-posta, once per Müşteri every 7 days

Ask me   before Email
Problem  E-posta is empty: skip and tell me
```

Dikkat edilecek üç yer:

- `Total` satırında `E-posta` da var; olmasaydı `Email` adımı adresi bulamazdı.
- Mesaj "30 günden fazla gecikmiş" diyor, çünkü `Keep` daha yeni gecikmeleri eledi. "Toplam gecikmiş
  borcunuz" yazsaydı görev hatasız çalışır ama müşteriye yanlış bilgi giderdi.
- Müşteri kartı bulunmayan fatura rapora girer, e-postası atlanır ve bildirilir.
