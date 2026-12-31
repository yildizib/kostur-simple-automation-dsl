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
kostur/
  ast.py         düğümler (spec 5)
  errors.py      Diagnostic(kod, satır, mesaj), toplayıcı
  values.py      tipler, sabitler, hücreler, gösterim, katlama (spec 3.4, 6, 7.3)
  text.py        satırlar, kapalı bölge, ad ve metin okuma (spec 1-3)
  expr.py        koşul, hesap, şablon: parse (spec 4.1, 9)
  parser.py      .task ve .lib → AST; dosya açmaz
  table.py       Table, Row kimliği, başlık bulma (spec 7)
  library.py     Import, tanımların birleşmesi, sürücü eşleme (spec 16)
  check.py       izin ve şema kontrolü (spec 10)
  engine.py      adımlar, etki kuyruğu, geçmiş (spec 11-13)
  env.py         ortam arayüzü; test için bellekteki sürümü
  drivers.py     sürücü arayüzü ve kayıt (`kostur.drivers`)
  cli.py         komutlar ve gerçek ortam
kostur_std/      standart kütüphaneler: *.lib ve sürücüleri (csv, xlsx, outbox, regex, mask)
tests/
ornekler/        görevler ve iki Excel dosyası
```

Bağımlılık yönü tektir: `kostur_std` çekirdeği kullanır, çekirdek `kostur_std` paketini tanımaz. Bunu bir test denetler.
`openpyxl` yalnızca `kostur_std` içindedir.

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
