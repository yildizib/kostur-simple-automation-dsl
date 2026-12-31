# 0001 Satırları tek metinde birleştirme: `Join`

Status: accepted
Date: 2026-12-31

## Context

Bir müşterinin kalemlerini tek belgede ya da mesajda göstermek için satırlar tek metinde birleşmelidir. Bugün bunun yolu yok;
kütüphaneyle yapılan deneme sipariş başına 8 kalemle sınırlı kaldı.

## Decision

`Join <column> by <column>, ...` çekirdek fiil olur ve `Total` gibi çalışır: grup sütunları ve birleşen sütun kalır.
Değerler satır sırasıyla, her biri yeni satırda yazılır. Boş hücre atlanır. Sonuç metindir. Ayırıcı seçilemez.

## Alternatives

- Kütüphane adımı: `calculate` sürücüsü tek satır görür, satırları birleştiremez.
- Ayırıcı seçeneği: ihtiyaç doğmadı, sonradan uyumlu biçimde eklenebilir.

## Consequences

Kalem sayısında sınır kalmaz. Aynı tablodan toplam da isteniyorsa `Total` ve `Join` ayrı yapılıp `Match` ile birleştirilir.
