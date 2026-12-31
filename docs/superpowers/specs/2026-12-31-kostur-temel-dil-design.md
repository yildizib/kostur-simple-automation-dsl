# Koştur: yorumlayıcı tasarımı

Tarih: 2026-12-31 · Dil kuralları: [docs/dil/spec.md](../../dil/spec.md) (bağlayıcı). Bu belge yalnızca yorumlayıcının nasıl kurulacağını anlatır.

## Amaç

AI'ın yazdığı, programlama bilmeyen birinin okuyup onayladığı otomasyon dili. Parçalar kütüphane olarak yeniden kullanılır.

## Hedefler

- Bütün yazım, sütun, tip ve izin hataları hiçbir adım çalışmadan, satır numarasıyla topluca görünür.
- Yeni bir iş (dosya türü, gönderim, hesap) çekirdek değişmeden, bir `.lib` dosyası ve gerekirse bir sürücüyle eklenir.
- Kişi bir satırın nerede elendiğini `debug` ile kendisi bulabilir.
- `tahsilat.task` işi yeni yazımla aynı sonucu verir (spec 17.4).

**Hedef değil (0.1):** gerçek e-posta, zamanlayıcı, `AI read`, kütüphane indirme, tarayıcı sürümü.

**Olmaması gereken:** kullanıcının değişken, döngü ya da fonksiyon öğrenmesi; sessiz veri kaybı ya da sessiz varsayım.

## Yaklaşımlar

| Yaklaşım | Artısı | Eksisi |
|---|---|---|
| **Küçük çekirdek + dilde yazılmış kütüphane + Python sürücü (seçilen)** | çekirdek sabit kalır, kelimeler import ile gelir | iki dosya türü ve bir yükleyici gerekir |
| Her şey çekirdekte, fiil başına bir Python dosyası | en az kod | her yeni iş Python ister, dilde yeniden kullanım olmaz |
| Genel amaçlı dil | her şey yazılabilir | "herkes okuyunca anlasın" hedefi zayıflar |

## Yapı

```
.task ─▶ parser ─▶ AST ─▶ yükleyici ─▶ kontrol ─▶ motor ─▶ etkiler
                            ▲  .lib       │         │
                            └─ sürücüler   └─ acikla └─ dene, debug
```

```
kostur/              çekirdek
  ast.py, program.py   parse edilen ve kütüphanelere bağlanan düğümler (spec 5, 16.5)
  errors.py            Diagnostic, Fault, Report (spec 15)
  values.py            tipler, sabitler, hücreler, gösterim, Format (spec 3.4, 6, 7.3)
  text.py, lines.py    satırlar, kapalı bölge, ad ve metin okuma (spec 1-3)
  expr.py, evaluate.py koşul, hesap, şablon: parse, kontrol ve hesap (spec 8, 9)
  parser.py, steps.py, library_parser.py   .task ve .lib → AST
  verbs/               her çekirdek fiil bir dosya: parse, check, run, explain (spec 11)
  calls.py             kütüphane adımları: Calculate ve Send (spec 13, 16.6)
  table.py, schema.py, sources.py   tablolar, sütun tipleri, veri dosyaları (spec 7, 10.3)
  library.py, bind.py  Import, görünürlük, sürücü eşleme, gövde açma (spec 16)
  check.py             izin kuralları ve şema yürüyüşü (spec 10)
  engine.py            hesaplama; dışarıya dokunmaz (spec 12.1)
  effects.py, runner.py, history.py   etki kuyruğu, onay ve uygulama, geçmiş (spec 12, 13.3)
  compiler.py          bütün hattı birleştirir: compile_task, compute_task, check_library
  drivers.py, env.py   sürücü sözleşmesi; dosya, saat ve uçbirim (gerçek ve bellekte)
  explain.py, trace.py, cli.py   komutlar
libs/                standart kütüphaneler (Python paketi `kostur_libs`): <ad>/<ad>.lib ve driver.py
samples/             kategorilere ayrılmış örnek görevler, verileriyle
tests/
```

Bağımlılık yönü tektir: `kostur_libs` çekirdeği kullanır, çekirdek `kostur_libs` paketini tanımaz. Bunu bir test denetler.
`openpyxl` yalnızca `kostur_libs` içindedir.

## Teknik

Python 3.11+, proje içinde `.venv`, `openpyxl`, geliştirme için `pytest`. Parser elle yazılır. Kod İngilizce, kullanıcı mesajları Türkçe.

## Aşamalar

1. Çekirdek: metin, değerler, parser ve AST
2. Çekirdek: tablo fiilleri ve kontrol, bellekteki tablolarla
3. `Import`, `Step`, `File`, `Native`
4. `csv` ve `excel` kütüphaneleri
5. `email`, `dene` ve `calistir`, onay ve geçmiş
6. `regex`, `maskeleme`, `debug`, `acikla`, uçtan uca örnek

Her aşama, spec 17'deki ilgili tabloların testleriyle biter.

## Uygulayana bırakılan

AST sınıflarının ayrıntısı, tablo çıktısının görünümü, iç fonksiyon adları.
