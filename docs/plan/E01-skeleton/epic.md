# E01 skeleton

Status: accepted (2026-12-31)

Issue: github#3

Goal: Var olan akış (Excel oku, topla, e-posta taslağı yaz) kurulu paketle baştan sona çalışır ve devflow her kontrolü kendi komutuyla yapar.

Out of scope: Yeni dil özelliği; `Join`, `word` ve ek sonraki epic'lerdedir.

## Epic criteria

- E01-C1: Paket temiz bir ortama kurulunca Excel okuyan, toplayan ve e-posta taslağı yazan bir görev baştan sona doğru sonuç verir.
- E01-C2: `.devflow/config.yml` içindeki her kontrolün ya çalışan bir komutu ya da neden geçerli olmadığının yazılı gerekçesi vardır.

## Decisions

- Geliştirme araçları `ruff`, `pytest-cov`, `build`, `setuptools` ve `pip-audit`; yalnızca `dev` bağımlılığıdır, kullanıcıya kurulmaz.
- `screen` geçerli değil: Koştur bir komut satırı aracıdır, ekranı yoktur.
- `format` yalnızca denetler: `ruff` boşluklara, boş satırlara ve 140 sütun sınırına bakar, kodu değiştirmez; otomatik biçimlendirme neredeyse bütün dosyaları değiştirirdi. İlk karar "geçerli değil" idi (2027-01-01'de değişti): devflow 0.3.1, geçerli olmayan bir kontrolü olan görev kanıtını push sırasında kabul etmiyor.
- `functional` ve `end_to_end` ayrıdır: ilki örnek görevleri kaynak koddan, ikincisi kurulu paketi temiz ortamda çalıştırır.

## Change log

- 2027-01-01: T04: The epic criteria E01-C1 and E01-C2 had no test with their ID; the coding standards stay as they are
