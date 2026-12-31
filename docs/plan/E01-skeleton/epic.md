# E01 skeleton

Status: accepted (2026-12-31)

Issue: github#3

Goal: Var olan akış (Excel oku, topla, e-posta taslağı yaz) kurulu paketle baştan sona çalışır ve devflow her kontrolü kendi komutuyla yapar.

Out of scope: Yeni dil özelliği; `Join`, `word` ve ek sonraki epic'lerdedir.

## Epic criteria

- E01-C1: Paket temiz bir ortama kurulunca Excel okuyan, toplayan ve e-posta taslağı yazan bir görev baştan sona doğru sonuç verir.
- E01-C2: `.devflow/config.yml` içindeki her kontrolün ya çalışan bir komutu ya da neden geçerli olmadığının yazılı gerekçesi vardır.

## Decisions

- Geliştirme araçları `ruff`, `pytest-cov` ve `pip-audit`; yalnızca `dev` bağımlılığıdır, kullanıcıya kurulmaz.
- `screen` geçerli değil: Koştur bir komut satırı aracıdır, ekranı yoktur.
- `format` geçerli değil: kod elle, 140 sütuna göre düzenli; otomatik biçimlendirme bütün dosyaları değiştirirdi. `ruff` yalnızca denetler.
- `functional` ve `end_to_end` ayrıdır: ilki örnek görevleri kaynak koddan, ikincisi kurulu paketi temiz ortamda çalıştırır.

## Change log
