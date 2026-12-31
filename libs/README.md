# Standart kütüphaneler

Her kütüphane kendi klasöründe: `<ad>/<ad>.lib` tanımı, varsa `driver.py` Python sürücüsü. Python paketinin adı `kostur_libs`.

| Klasör | Ne ekler | Sürücü |
|---|---|---|
| `csv` | `.csv` dosyaları | `csv` |
| `excel` | `.xlsx` dosyaları | `xlsx` |
| `email` | `Email` adımı; `giden.csv` dosyasına taslak yazar | `outbox` |
| `smtp` | `Email` adımı; gerçekten gönderir | `smtp` |
| `regex` | `Rewrite`, `Extract` | `regex-replace`, `regex-extract` |
| `maskeleme` | `Mask` | `mask` |
| `tr`, `en-us` | bölge biçimi | yok |

**Yeni kütüphane eklemek**

1. `libs/<ad>/<ad>.lib` dosyasını yazın. Yalnızca var olan adımları kullanıyorsa ya da bir `Format` ise bu kadarı yeter.
2. Python gerekiyorsa aynı klasöre `__init__.py` ve `driver.py` koyun; `pyproject.toml` içinde `packages` listesine ve `kostur.drivers` bölümüne ekleyin, sonra `.venv/bin/pip install -e .` çalıştırın.
3. Tanımı `docs/dil/spec.md` bölüm 18'e ekleyin; testler ikisinin aynı olduğunu denetler.

Yalnızca bir göreve ait kütüphaneler buraya değil, görevin yanındaki `lib/` klasörüne konur (`samples/kutuphane/lib/` gibi).
