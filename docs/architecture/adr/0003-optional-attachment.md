# 0003 E-posta eki isteğe bağlı bir alandır

Status: accepted
Date: 2026-12-31

## Context

`Email` adımına ek gerekiyor. Kütüphane alanlarının hepsi bugün zorunlu; 0.1'de geçerli görevler aynen çalışmaya devam etmeli.

## Decision

`.lib` dilinde bir alan `optional` yazılabilir. `Email` adımı `attach  document optional` alanını alır; bir e-postaya tek belge eklenir.

- `Import smtp` belgeyi gerçek ek olarak gönderir.
- `Import email` göndermez: taslağı `giden.csv` dosyasına, belgeyi `giden/` klasörüne yazar; kişi açıp bakabilir.
- Onay sorusu ek sayısını da söyler. Gönderim geçmişi ve `once per` değişmez.

## Alternatives

- `EmailWithFile` gibi ikinci bir adım: aynı iş için iki kelime, iki izin satırı.
- Alanı zorunlu yapmak: mevcut bütün görevleri bozar.

## Consequences

`spec.md` 16.4 ve 16.8 değişir. Eki olmayan görevlerin davranışı ve geçmişi aynı kalır.
