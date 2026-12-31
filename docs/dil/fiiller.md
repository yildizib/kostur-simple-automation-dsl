# Fiil referansı

Çekirdekte 13 fiil vardır. Her biri o anki tabloyu alır, yeni bir tablo bırakır.
Genel kurallar: [tanim.md](tanim.md) · Kesin davranış: [spec_tr.md](spec_tr.md), bölüm 11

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
| [Only](#only) | yalnızca sayılan sütunları bırakır | sütun silmek |

## Open

```
Open <file>
Open <given-name>
```

- O anki tablonun yerine geçer. `Do` içindeki ilk adım `Open` olmalıdır.
- Dosya türünü kütüphane tanıtır: `.xlsx` için `Import excel`, `.csv` için `Import csv`. Dosya `Use` satırında yazmalıdır.
- `Call it` ile verilen adlar `Use` içine yazılmaz.

## Call

```
Call it <given-name>
```

- O anki tabloya ad verir, tablo değişmez. Sonra `Open <given-name>` ile oradan devam edilir.
- Aynı ad iki kez verilemez.

## Match

```
Match with <file | given-name> by <column>
```

- `<column>` iki tabloda da aynı adla bulunmalıdır. Diğer tablonun geri kalan sütunları eklenir.
- Satır sayısı değişmez. Karşılığı olmayan satırın yeni sütunları boş kalır ve bildirilir.
- Diğer tabloda anahtar iki kez geçiyorsa hatadır, çünkü hangisinin alınacağı belli değildir.
- İki tabloda da bulunan başka bir sütun varsa ilk tablodaki korunur ve bu bildirilir.
- Anahtarlar birebir karşılaştırılır; büyük/küçük harf önemlidir. Boş anahtar hiçbir şeyle eşleşmez.

## Keep ve Remove

```
Keep <condition>
Remove <condition>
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
Add <new-column>: <expression>
Add <new-column>: "<template>"
```

```
Add gecikme: today - Son Ödeme
Add net: (Tutar - İndirim) * 1.20
Add mesaj: "Sayın {Müşteri}, {Tutar} TL ödemeniz gecikti."
```

- Var olan bir sütunun adı kullanılamaz; değerler değişmez, yeni sütun eklenir.

## Choose

```
Choose <new-column>
  "<template>" when <condition>
  "<template>" otherwise
```

- Seçenekler yukarıdan aşağıya denenir, ilk uyan kazanır. En dar koşul en üste yazılır.
- `otherwise` zorunludur ve sonda durur.

## Sort

```
Sort by <column>
Sort by <column>, highest first
```

- Varsayılan küçükten büyüğedir; tarihlerde `highest first` en yeniyi başa alır.
- Boş hücreler her iki yönde de sona gider.

## Total

```
Total <number-column> by <column>, <column>
```

- Her grup için bir satır kalır. Sonuçta **yalnızca `by` sütunları ve toplam** bulunur.
  Sonraki adımda gereken her sütun (örneğin e-posta gönderecekseniz `E-posta`) `by` listesine yazılır.
- Toplam, toplanan sütunla aynı adı taşır. Boş hücreler toplama katılmaz.
- Anahtarı boş olan satırlar kendi grubunu oluşturur.

## Count

```
Count by <column>, <column>
```

- Her grup için bir satır kalır. Sonuç sütununun adı `count` olur.

## Show

```
Show
```

- O anki tabloyu ekrana yazar. Tablo değişmez, onay istemez.

## Save

```
Save as <file>
```

- Dosya türü import edilmiş, dosya `Use` satırında yazılmış olmalıdır.
- Görevin okuduğu bir dosyaya yazamaz. Var olan başka bir dosyanın üzerine yazacaksa sorar.
- Kaydedilen dosya aynı görevde yeniden açılamaz; bunun için `Call it` kullanın.

## Only

```
Only <column>, <column>, ...
```

- Yalnızca yazılan sütunlar kalır, yazıldıkları sırayla. Diğerleri atılır.
- Paylaşılacak dosyadan kişisel bilgileri çıkarmak için `Save`'den önce kullanın.

## Email, Mask ve diğerleri

Bunlar çekirdek fiil değil, kütüphaneden gelen adımlardır: [kutuphaneler.md](kutuphaneler.md)
