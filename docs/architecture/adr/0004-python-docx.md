# 0004 Word dosyaları `python-docx` ile işlenir

Status: accepted
Date: 2026-12-31

## Context

Word, bir cümleyi dosyada birçok parçaya bölebilir; `{Müşteri}` da bölünmüş olabilir. Biçim bozulmadan doldurulmalıdır.

## Decision

`python-docx` yalnızca `libs/word` tarafından kullanılır. Çekirdek onu tanımaz.

## Alternatives

- Standart kütüphaneyle zip ve XML işlemek: bağımlılık gelmez, ama Word'ün ad alanlarını bozma riski ve bakım yükü bizde kalır.

## Consequences

Kurulum `lxml` de getirir. Paket ve temiz ortam denemesi bunu kapsamalıdır.
