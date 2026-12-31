# Fiil referansı

13 fiil vardır. Her biri o anki tabloyu alır, yeni bir tablo bırakır.
Genel kurallar: [tanim.md](tanim.md) · Kesin davranış: [spec.md](spec.md), bölüm 11

| Fiil | İşi | Excel'deki benzeri |
|---|---|---|
| [Open](#open) | dosyayı ya da adlandırılmış sonucu açar | dosya aç |
| [Call](#call) | sonuca ad verir | ayrı sayfa |
| [Match](#match) | başka tablodan sütun getirir | DÜŞEYARA |
| [Keep](#keep-ve-remove) | koşula uyan satırları tutar | filtre |
| [Remove](#keep-ve-remove) | koşula uyan satırları çıkarır | ters filtre |
| [Add](#add) | her satıra yeni sütun ekler | formülü aşağı çekmek |
| [Choose](#choose) | duruma göre değer yazar | iç içe EĞER |
| [Sort](#sort) | sıralar | sırala |
| [Total](#total) | gruplayıp toplar | özet tablo |
| [Count](#count) | gruplayıp sayar | özet tablo |
| [Show](#show) | tabloyu ekranda gösterir | - |
| [Save](#save) | yeni dosyaya kaydeder | farklı kaydet |
| [Email](#email) | her satır için e-posta hazırlar | adres mektup birleştirme |

## Open

```
Open <dosya>
Open <verilen ad>
```

- O anki tablonun yerine geçer. `Do` içindeki ilk adım `Open` olmalıdır.
- `.xlsx` ve `.csv` açılır. Dosya `Use` satırında yazmalıdır.
- `Call it` ile verilen adlar `Use` içine yazılmaz.

## Call

```
Call it <ad>
```

- O anki tabloya ad verir, tablo değişmez. Sonra `Open <ad>` ile oradan devam edilir.
- Aynı ad iki kez verilemez.

## Match

```
Match with <dosya ya da ad> by <sütun>
```

- `<sütun>` iki tabloda da aynı adla bulunmalıdır. Diğer tablonun geri kalan sütunları eklenir.
- Satır sayısı değişmez. Karşılığı olmayan satırın yeni sütunları boş kalır ve bildirilir.
- Diğer tabloda anahtar iki kez geçiyorsa hatadır, çünkü hangisinin alınacağı belli değildir.
- İki tabloda da bulunan başka bir sütun varsa ilk tablodaki korunur ve bu bildirilir.
- Anahtarlar birebir karşılaştırılır; büyük/küçük harf önemlidir. Boş anahtar hiçbir şeyle eşleşmez.

## Keep ve Remove

```
Keep <koşul>
Remove <koşul>
```

```
Keep   Son Ödeme before today
Keep   durum is acil or durum is uyarı
Remove Tutar under 100
```

- "100 ve üzeri" için `Remove Tutar under 100` yazılır, çünkü `over 100` 100'ü almaz.
  Bu satır tutarı boş olanları çıkarmaz; gerekiyorsa `Remove Tutar is empty` ekleyin.
- "Ve" için alt alta iki `Keep` yazılır.

## Add

```
Add <yeni sütun>: <hesap>
Add <yeni sütun>: "<metin>"
```

```
Add gecikme: today - Son Ödeme
Add net: (Tutar - İndirim) * 1.20
Add mesaj: "Sayın {Müşteri}, {Tutar} TL ödemeniz gecikti."
```

- Var olan bir sütunun adı kullanılamaz; değerler değişmez, yeni sütun eklenir.

## Choose

```
Choose <yeni sütun>
  "<metin>" when <koşul>
  "<metin>" otherwise
```

- Seçenekler yukarıdan aşağıya denenir, ilk uyan kazanır. En dar koşul en üste yazılır.
- `otherwise` zorunludur ve sonda durur.

## Sort

```
Sort by <sütun>
Sort by <sütun>, highest first
```

- Varsayılan küçükten büyüğedir; tarihlerde `highest first` en yeniyi başa alır.
- Boş hücreler her iki yönde de sona gider.

## Total

```
Total <sayı sütunu> by <sütun>, <sütun>
```

- Her grup için bir satır kalır. Sonuçta **yalnızca `by` sütunları ve toplam** bulunur.
  Sonraki adımda gereken her sütun (örneğin `E-posta`) `by` listesine yazılır.
- Toplam, toplanan sütunla aynı adı taşır. Boş hücreler toplama katılmaz.
- Anahtarı boş olan satırlar kendi grubunu oluşturur.

## Count

```
Count by <sütun>, <sütun>
```

- Her grup için bir satır kalır. Sonuç sütununun adı `count` olur.

## Show

```
Show
```

- O anki tabloyu ekrana yazar. Tablo değişmez, onay istemez.

## Save

```
Save as <dosya>
```

- `.xlsx` ya da `.csv` yazar. Dosya `Use` satırında olmalıdır.
- Görevin okuduğu bir dosyaya yazamaz. Var olan başka bir dosyanın üzerine yazacaksa sorar.
- Kaydedilen dosya aynı görevde yeniden açılamaz; bunun için `Call it` kullanın.

## Email

```
Email <metin sütunu> to <adres sütunu>
Email <metin sütunu> to <adres sütunu>, once per <sütun>
Email <metin sütunu> to <adres sütunu>, once per <sütun> every <n> days
```

- Tablodaki **her satır** için bir e-posta hazırlanır. `Use` içinde `Email`, sonda `Ask me before Email` gerekir.
- `once per <sütun>`: aynı değere bir daha gönderilmez. `every 7 days` eklenirse 7 gün sonra yeniden gönderilir.
  Zamanlanmış bir görevde bu olmazsa aynı kişi her çalışmada e-posta alır.
- Aynı çalıştırmada aynı değer iki satırda varsa görev durur. Satırları önce `Total` ile birleştirin.
- Metni ya da `once per` değeri boş olan ve adresi geçersiz olan satır atlanır ve bildirilir. Adresi boş satır varsa `Problem` satırı gerekir, yoksa görev durur.
- 0.1'de konu satırı yoktur; konu olarak görevin adı kullanılır.
- 0.1'de gerçek gönderim yoktur, `giden.csv` dosyasına yazılır.
