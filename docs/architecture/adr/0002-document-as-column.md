# 0002 Belge, satırın bir sütunudur

Status: accepted
Date: 2026-12-31

## Context

Her satıra bir Word belgesi üretilip aynı satırın e-postasına eklenecek. En ağır hata, belgenin başka müşteriye gitmesidir.

## Decision

Yeni `word` kütüphanesinin `Word` adımı şablonu doldurur ve belgeyi bellekte, yeni bir sütuna koyar:

```
Word
  template  hatirlatma.docx
  name      "{Sipariş No}.docx"
  into      belge
```

- Şablondaki `{Sütun}` yerlerine o satırın değeri yazılır. Olmayan sütun hatadır; boş değer Problem kuralına göre ele alınır.
- `template` bir dosya adı ya da dosya adı tutan bir sütundur; böylece şablon müşteri türüne göre `Choose` ile seçilir.
  Kullanılan her şablon `Use` satırında yazmalıdır, yazmıyorsa hiçbir etki başlamadan görev durur.
- Belge sütunu yalnızca eklenebilir; koşulda, metinde ve `Save` içinde kullanılamaz.
- Sürücü sözleşmesine satırın bütün değerlerini ve şablonu alan yeni bir iş eklenir. Mevcut sürücüler değişmez.

## Alternatives

- Belgeleri önce klasöre yazıp e-postaya dosya adıyla eklemek: ad çakışması ya da eski dosya yanlış müşteriye gidebilir.
- `Save as "{Sipariş No}.docx"`: `Save` tablo yazar, şablon doldurmaz; iki ayrı anlam olurdu.

## Consequences

Belge ve alıcı aynı satırda kaldığı için karışamaz. `dene` hiçbir dosya yazmaz. Bekleyen onay belgenin kendisini saklar.
