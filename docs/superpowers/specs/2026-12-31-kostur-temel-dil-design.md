# Koştur: temel dil ve yorumlayıcı tasarımı

Durum: onay bekliyor · Tarih: 2026-12-31 · Kapsam: 1. bölüm (temel dil)

## Amaç

AI'ın yazdığı, programlama bilmeyen birinin okuyup onayladığı bir otomasyon dili.
Günlük Excel, dosya ve e-posta işleri bu dille tarif edilir.

İki bölüm hâlinde ilerlenir:

1. **Temel dil ve yorumlayıcısı** (bu belge).
2. **Bu dille yazılan kütüphaneler.** Birbirini import eder, birleşip büyük otomasyonları kurar.
   Ayrı bir belgesi olacak; buradaki "2. bölüme hazırlık" kısmı yalnızca zemini hazırlar.

## Hedefler

- Bütün yazım, sütun, tip ve izin hataları hiçbir adım çalışmadan, satır numarasıyla topluca görünür.
- Yeni bir fiil, çekirdek değişmeden tek bir Python dosyasıyla eklenir.
- Kişi bir satırın nerede elendiğini `debug` ile kendisi bulabilir.
- Mevcut `tahsilat.task` değişmeden çalışır.

**Hedef değil (bu bölümde):** kütüphaneler, gerçek e-posta, zamanlayıcı, `AI read`, `Check`, `Append`, native derleme.

**Olmaması gereken:** Kullanıcının değişken, döngü ya da fonksiyon öğrenmesi. Sessiz veri kaybı ya da sessiz varsayım.

## Yaklaşımlar

| Yaklaşım | Artısı | Eksisi |
|---|---|---|
| **Genişletilebilir otomasyon dili (seçilen)** | okunur kalır, fiil fiil büyür | her şey yazılamaz |
| Genel amaçlı dil | her şey yazılabilir | "herkes okuyunca anlasın" hedefi zayıflar |
| Java ya da LLVM'e derleme | tek dosya program | dil hâlâ değişiyor; hız kazancı hissedilmez |

"Derleyici" burada ön uç demek: parser ve kontrol. Çalıştıran kısım Python yorumlayıcısı.
AST ayrı durduğu için ileride başka bir arka uç eklenebilir.

## Yapı

```
metin ─▶ parser ─▶ AST ─▶ kontrol ─┬─▶ acikla
                                   ├─▶ debug
                                   ├─▶ dene
                                   └─▶ calistir
```

```
kostur/
  parser.py      metin → AST; dosya açmaz
  ast.py         Görev, Adım, Koşul, İfade
  ifade.py       koşul ve hesapların parse, kontrol ve hesabı
  degerler.py    tipler, veri okuma ve gösterme kuralları
  tablo.py       xlsx ve csv okuma/yazma, başlık satırını bulma
  kontrol.py     sütun, tip ve izin kontrolü
  motor.py       adımları yürütür, dış etkileri biriktirir
  hatalar.py     Hata(satır, mesaj, öneri)
  cli.py         komutlar
  fiiller/       her fiil bir dosya: open.py, keep.py, email.py ...
testler/
ornekler/        tahsilat.task ve iki Excel dosyası
```

### Fiil sözleşmesi

Her fiil dosyası şu dört işi verir. Çekirdek, `fiiller/` klasöründekileri kendisi bulur.

| Parça | Görevi |
|---|---|
| `parse(satır)` | metni fiilin AST düğümüne çevirir |
| `kontrol(düğüm, şema)` | hataları bildirir, adımdan sonraki sütun ve tipleri döndürür |
| `calistir(düğüm, tablo, bağlam)` | yeni tablo döndürür; dış etkiyi doğrudan yapmaz, bağlama ekler |
| `acikla(düğüm)` | adımın Türkçe cümlesi |

Fiil ayrıca izin ya da onay gerektirip gerektirmediğini bildirir (`Save`, `Email`).

## Dil

Bağlayıcı kaynak [docs/dil/spec.md](../../dil/spec.md); aşağısı özettir, çelişirse `spec.md` geçerlidir.

### İskelet

```
Görev adı
When     every Monday at 09:00          isteğe bağlı, şimdilik yalnızca okunur
Use      a.xlsx, b.xlsx, Email          dokunulabilecek her şey
Do
  ...adımlar...
Ask me   before Email, Save             Email varsa "before Email" zorunlu
Problem  E-posta is empty: skip and tell me
```

`#` ile başlayan satır yorumdur. İlk yorum olmayan satır görevin adıdır.

### Fiiller

```
Open   <dosya ya da verilen ad>
Call   it <ad>
Match  with <dosya ya da ad> by <sütun>
Keep   <koşul>
Remove <koşul>
Add    <ad>: <ifade>
Choose <ad>
         "<metin>" when <koşul>
         "<metin>" otherwise            zorunlu, sonda
Sort   by <sütun>[, highest first]
Total  <sütun> by <sütun>, ...
Count  by <sütun>, ...                  sonuç sütunu: count
Show
Save   as <dosya>
Email  <sütun> to <sütun>[, once per <sütun>[ every <n> days]]
```

### Koşul ve ifade

```
koşul   = karşılaştırma { "or" karşılaştırma }        "ve" için alt alta iki Keep
karşılaştırma = sütun işleç değer | sütun "is empty" | sütun "is not empty"
işleç   = is | is not | over | under | before | after | contains
ifade   = "metin {sütun}" | hesap
hesap   = + - * / ve parantez; işlecin iki yanında boşluk olur
```

- İşleçteki boşluk kuralı sayesinde `E-posta` çıkarma sayılmaz.
- Sütun adı boşluk içerebilir (`Son Ödeme`). Adın içinde dilin kelimesi geçiyorsa
  (`Paid by`) köşeli parantezle yazılır: `[Paid by]`. Böylece parser Excel'i açmadan çalışır.

### Değerler

| Tip | Görev dosyasında | Excel ve CSV'de |
|---|---|---|
| Sayı | `1250.50`; ondalık yalnızca nokta | `1.250,50`, `1.250` (bin iki yüz elli) ve `1.25` okunur |
| Tarih | `31.12.2026`, `2026-12-31`, `today`, `30 days ago` | Excel tarihi ve aynı biçimler |
| Evet/hayır | `yes`, `no`, `evet`, `hayır` | `evet`, `hayır`, `yes`, `no` |
| Metin | `Aydın`, `"Aydın"` | diğer her şey |
| Boş | `is empty` | boş hücre |

- Görevde `1.250,50` yazılırsa hata verilir ve `1250.50` önerilir.
- `is` ve `contains` büyük/küçük harfe bakmaz; `I`, `İ`, `ı`, `i` aynı sayılır.
  `Match` ve gruplama ise değeri birebir karşılaştırır.
- `is not Aydın`, şehri boş olan satırları tutar. Diğer karşılaştırmalarda boş hücre eşleşmez.
- Metindeki `{sütun}` boşsa metin de boş olur; `Email` o satırı atlar ve bildirir.
- Hesaptaki bir değer boşsa sonuç da boş olur. Sıfıra bölme satırı söyleyen bir hatadır.

## Kontrol

`kontrol`, Excel dosyalarını okur ve sütun ile tipleri adım adım izler. Buldukları:

- bilinmeyen fiil ve kalıp hatası, doğru yazılışıyla
- olmayan sütun, benzer ad önerisiyle
- uyuşmayan tipler (tarihi sayıyla karşılaştırmak gibi); bir sütunda karışık tip varsa örnek satırıyla
- `Use` içinde olmayan dosya ya da e-posta
- eksik `Ask me before Email`
- görevin okuduğu dosyaya yazan `Save`

Bir adım hatalıysa kontrol sürer, ama o hatanın yol açtığı ikinci hatalar gösterilmez.

## Çalıştırma ve güvenlik

- **Önce hesap, sonra etki.** Bütün adımlar bellekte hesaplanır. `Save` ve `Email` ancak hepsi
  başarılıysa, sırayla uygulanır. Yarıda kalan bir görev dosya yazmaz.
- **`dene` ve `debug` dosya yazmaz, e-posta göndermez.**
- **`Save`**, görevin okuduğu bir dosyaya asla yazmaz. Var olan başka bir dosyanın üzerine
  yazacaksa, `Ask me` içinde olmasa da sorar.
- **`once per`** aynı çalıştırmada aynı anahtarı iki satırda görürse hiçbir etki başlamadan durur
  ve `Total` ile birleştirmeyi önerir.
- **E-posta** şimdilik `giden.csv` dosyasına yazılır. Gönderim geçmişi görevin yanındaki
  `.kostur/gonderilen.json` dosyasında durur.
- Onay sorulamıyorsa (terminal yoksa) cevap "hayır" sayılır.

## Komutlar

| Komut | İşi |
|---|---|
| `kostur kontrol gorev.task` | hataları topluca listeler |
| `kostur acikla gorev.task` | görevi Türkçe anlatır |
| `kostur dene gorev.task` | gerçek veriyle, etkisiz çalıştırır |
| `kostur debug gorev.task` | her adımdan sonra durur, tabloyu ve elenen satır sayısını gösterir |
| `kostur debug gorev.task --izle F-103` | bu değeri taşıyan satırları izler, hangi adımda elendiğini söyler |
| `kostur calistir gorev.task` | onay sorarak çalıştırır |
| `kostur sutunlar dosya.xlsx` | sütunları ve tipleri gösterir |

`dene`, `debug` ve `calistir` önce `kontrol` yapar; hata varsa başlamaz. Hata çıkış kodu 1'dir.
Komut adında Türkçe harf yoktur ki her klavyede yazılabilsin. Görev uzantısı `.task` kalır.

Satır izleme için her satır, geldiği kaynak satırları gizlice taşır. `Total` ve `Count` bunları birleştirir.

## 2. bölüme hazırlık

- `Import`, `Library`, `Recipe`, `Needs` ve `Apply` kelimeleri şimdiden ayrılmıştır; kullanılırsa
  "henüz desteklenmiyor" hatası verir.
- Kontrol ve motor bir adım listesi alır, yalnızca bütün görevi değil. `Apply` aynı parçayı kullanabilir.
- Çağrı için önerilen yol tek sabit fiildir: `Apply gecikenler, days: 30`. Kesin karar 2. bölümde.

## Teknik

Python 3.11+, proje içinde `.venv`. Dış bağımlılık `openpyxl`, geliştirme için `pytest`.
Parser elle yazılır; anlaşılır Türkçe hata vermek böyle daha kolay.

## Aşamalar

1. İskelet, parser ve AST
2. Fiil kaydı ve kontrol
3. `dene` ve `calistir`, 13 fiil, güvenlik kuralları
4. `debug` ve `acikla`

## Bitti sayılması için

- `tahsilat.task` değişmeden çalışır ve prototiple aynı tabloları ve e-posta taslaklarını üretir.
- Üç ayrı satırı bozuk bir görevde `kontrol` üç hatayı birden gösterir.
- Bilinen üç sorunun (geç hata, kaynağın üzerine yazma, çift e-posta) her birinin testi vardır.
- Testte, çekirdeğe dokunmadan yeni bir fiil eklenip kullanılır.

## Uygulayana bırakılan

AST sınıflarının ayrıntısı, tablo çıktısının görünümü, iç fonksiyon adları.
