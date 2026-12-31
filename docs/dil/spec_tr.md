# Koştur Dil Spesifikasyonu

Sürüm: **0.1 (taslak)** · Tarih: 2026-12-31

Bu belge [spec.md](spec.md) belgesinin Türkçe çevirisidir. **Bağlayıcı olan İngilizce metindir;** çelişirse o geçerlidir.
Bölüm numaraları, tanı kodları ve kod blokları iki belgede aynıdır. Değişiklik önce `spec.md` içinde yapılır.

**Okuma anahtarı:** "Hata" görevi durdurur ve kodu vardır (`K...`). "Uyarı" (`U...`) ve "bildirim" (`B...`)
durdurmaz. "Uygulamaya bağlı" denen yerlerde seçim uygulayanındır.

İçindekiler: 0 Katmanlar · 1 Kaynak metin · 2 Satırlar ve bölümler · 3 Adlar, metinler, sabitler · 4 Gramer · 5 AST ·
6 Değerler ve tipler · 7 Tablo okuma · 8 Koşullar · 9 Hesaplar ve şablonlar · 10 Kontrol · 11 Fiiller ·
12 Çalıştırma ve etkiler · 13 Gönderim adımları · 14 Komutlar · 15 Tanı kodları · 16 Kütüphaneler ·
17 Uyum testleri · 18 Standart kütüphaneler

---

## 0. Katmanlar

| Katman | İçeriği | Nerede yazılır? |
|---|---|---|
| Çekirdek | gramer, tipler, koşul ve hesap, tablo fiilleri, izin, onay, `once per`, `Import` | Python |
| Kütüphane | yeni adım kelimeleri (`Step`) ve dosya türleri (`File`) | bu dil, `.lib` dosyası |
| Sürücü | dilde yapılamayan en alt iş (`Native`) | Python |

- Çekirdek Excel, CSV ve e-postayı **bilmez**. Bunlar standart kütüphanelerdir (bölüm 18) ve `Import` ister.
- Çekirdek dosya sistemine, ağa, saate ve uçbirime doğrudan erişmez; bunları **ortam** nesnesinden alır.
  İş parçacığı ve alt süreç kullanmaz. Böylece aynı çekirdek komut satırında, testte ve WebAssembly üzerinde
  (tarayıcıda Python) çalışabilir; yalnızca ortam ve sürücüler değişir.

## 1. Kaynak metin

1. Dosya UTF-8'dir; baştaki BOM atlanır. Çözülemeyen dosya hatadır (K101).
2. Satır sonu LF ya da CRLF olabilir. Satır numarası 1'den başlar.
3. Metin önce Unicode NFC'ye çevrilir. Excel başlıkları, hücre metinleri ve dosya adları da
   karşılaştırmadan önce NFC'ye çevrilir. (macOS dosya adlarında `ö` iki karakter olabilir.)
4. "Boşluk", boşluk ve sekme karakteridir. Tırnak ve köşeli parantez dışında art arda boşluklar tek
   boşluk sayılır, satır sonundaki boşluk atılır.
5. Dil kelimelerinde büyük/küçük harf önemlidir: `Keep` geçerli, `keep` geçersizdir.

## 2. Satırlar ve bölümler

Bu bölüm görev dosyasını (`.task`) anlatır. Kütüphane dosyası (`.lib`) için bölüm 16.

Her satır, sırayla ilk uyan türdendir:

| Tür | Tanımı |
|---|---|
| boş | yalnızca boşluk |
| yorum | boşluk olmayan ilk karakter `#` |
| ad | dosyadaki ilk boş olmayan, yorum olmayan satır |
| bölüm | satır başında bölüm kelimesi, ardından boşluk ya da satır sonu |
| seçenek | `Do` içinde, girintili ve `"` ile başlıyor |
| alan | `Do` içinde, girintili ve küçük harfle başlıyor |
| adım | `Do` içinde, girintili |
| diğer | hata K104 |

- Ad satırı bir bölüm kelimesiyle başlıyorsa görev adı eksiktir (K102).
- Bölüm kelimeleri: `Import`, `When`, `Use`, `Do`, `Ask me`, `Problem`. Bu sırayla yazılırlar (K103).
  `Problem` dışındakiler en çok bir kez geçer (K103). `Do` zorunludur ve en az bir adım içerir (K105).
- `Library`, `Step`, `File`, `Format` ve `Native` yalnızca `.lib` dosyasında kullanılır; görevde K202'dir.
- `Do` satırında başka bir şey yazmaz. Diğer bölümlerin içeriği aynı satırdadır ve boş olamaz (K104).
- Gramere uymayan `When` satırı K113'tür; mesaj dört kalıbı yazar: `every day at 09:00`, `every weekday at 09:00`,
  `every Monday at 09:00`, `every month on day 1 at 09:00`. `weekday` pazartesiden cumaya kadardır. Gün adları katlanarak karşılaştırılır. Saat 0-23,
  bir ya da iki basamaklı; dakika hep iki basamaklıdır. 29-31. günler K113'tür, çünkü bazı aylar atlanırdı.
- Girintinin miktarı önemsizdir; yalnızca var ya da yok olması önemlidir.
- Seçenek satırı bir `Choose` adımına, alan satırı çekirdekte olmayan bir adım kelimesine ait olur. Araya yalnızca
  boş satır, yorum ve aynı türden satır girebilir. Sahipsiz satır K104'tür; küçük harfle yazılmış bir fiilse
  (`keep`) doğru yazılışı önerilir.

## 3. Adlar, metinler, sabitler

### 3.1 Kapalı bölge

`"..."` ve `[...]` kapalı bölgedir. Kelime ve işaret aranırken kapalı bölgelerin içine bakılmaz.
Kapanmayan bölge K106'dır. Köşeli parantez yalnızca bir adın başında bölge açar.

### 3.2 Ad

Sütun, dosya ve verilen adlar aynı biçimde yazılır:

- **Çıplak ad:** ayrılmış kelime ve işaret içermeyen metin. `Son Ödeme`, `E-posta`, `rapor.xlsx`.
- **Parantezli ad:** `[Paid by]`. İçinde `]` dışında her şey olabilir. Baştaki ve sondaki boşluk atılır.

Çıplak adda ayrı kelime olarak bulunamayanlar:
`is or by to when otherwise with over under before after contains every`.
Bulunamayan işaretler: `, : " [ ] { }`. Hesapta ayrıca `( )` ve iki yanı boşluklu `+ - * /`.

- Ad boş olamaz (K107). Ad eşleşmesi birebirdir, büyük/küçük harf önemlidir.
- **Dosya adı**, `.` ve ardından 1-5 ASCII harf ya da rakamla biter. Diğer adlar "verilen ad"dır ve `.` içeremez (K107).
  Uzantıyı import edilmiş bir kütüphane tanımlamalıdır; yoksa K401 (büyük/küçük harf önemsiz).
- **Adım kelimesi** `[A-Z][A-Za-z]*`, **alan ve kütüphane adı** `[a-z][a-z0-9-]*` biçimindedir.
- Dosya yolu görev dosyasının klasörüne göredir. Alt klasör `/` ile yazılır. Mutlak yol ve `..` hatadır (K402).

### 3.3 Metin

```
string = '"' { any character except '"' | '""' } '"'
```

- `""` tırnak, `\n` yeni satır, `\\` ters bölü demektir. Başka bir `\x` K108'dir.
- `Add`, `Choose` ve gönderim alanlarındaki metin **şablondur** (bölüm 9.2). Koşuldaki metin düz metindir; `{` özel değildir.

### 3.4 Sabitler

Tırnaksız bir değer sırayla denenir:

| Sıra | Biçim (tamamı uymalı) | Tip |
|---|---|---|
| 1 | `yes`, `evet`, `no`, `hayır` (katlanmış karşılaştırma, 6.3) | Mantık |
| 2 | `today` ya da `<n> days ago`, n ≥ 0 tam sayı | Tarih |
| 3 | `D.M.YYYY` ya da `YYYY-MM-DD`; gün ve ay ilk biçimde 1-2 hane | Tarih |
| 4 | `-?(0\|[1-9][0-9]*)(\.[0-9]+)?` | Sayı |
| 5 | `-?[0-9.]*,[0-9]+` ya da `-?[0-9]{1,3}(\.[0-9]{3}){2,}` | hata K109 (Türkçe sayı biçimi) |
| 6 | diğer | Metin |

- 3. biçime uyup takvimde olmayan tarih (`31.02.2026`) K110'dur. `<n> days ago` içinde n 100000'den büyükse o da K110'dur.
- Tam üç ondalıklı sayı (`1.250`) kabul edilir ve 1,25 demektir; U03 uyarısı verilir.
- Sıfırla başlayan rakam dizisi (`001`) 4'e uymaz, metindir.
- Tırnaklı değer her zaman Metin'dir. Koşulda boş metin `""` hatadır, `is empty` önerilir (K111).
- Her sabit, yazıldığı ham metni de saklar (8.2'de gerekir).

## 4. Gramer

EBNF: `[ ]` isteğe bağlı, `{ }` sıfır ya da daha çok, `|` seçenek. Kelimeler arasında en az bir boşluk vardır.

```ebnf
task          = title-line , [ import ] , [ when ] , [ use ] , do , [ ask-me ] , { problem } ;
import        = "Import" , library-name , { "," , library-name } ;
when          = "When" , "every" , ( "day" | "weekday" | day-name | "month" , "on" , "day" , day ) , "at" , time ;
day-name      = "Monday" | "Tuesday" | "Wednesday" | "Thursday" | "Friday" | "Saturday" | "Sunday" ;
day           = 1 .. 28 ;
time          = hour , ":" , minute ;
use           = "Use" , resource , { "," , resource } ;
resource      = step-word | file ;
do            = "Do" , step , { step } ;
ask-me        = "Ask me" , "before" , effect , { "," , effect } ;
effect        = step-word | "Save" ;
problem       = "Problem" , column , "is empty: skip and tell me" ;

step          = open | call | match | keep | remove | add | choose
              | sort | total | count | show | save | only | word ;

open          = "Open" , table ;
call          = "Call" , "it" , given-name ;
match         = "Match" , "with" , table , "by" , column ;
keep          = "Keep" , condition ;
remove        = "Remove" , condition ;
add           = "Add" , column , ":" , ( string | expression ) ;
choose        = "Choose" , column , { case } , default ;
case          = string , "when" , condition ;
default       = string , "otherwise" ;
sort          = "Sort" , "by" , column , [ "," , "highest first" ] ;
total         = "Total" , column , "by" , columns ;
count         = "Count" , "by" , columns ;
show          = "Show" ;
save          = "Save" , "as" , file ;
only          = "Only" , columns ;
word          = step-word , [ "once per" , column , [ interval ] ] , { field } ;
field         = field-name , ( string | expression ) ;
interval      = "every" , positive-integer , "days" ;

condition     = comparison , { "or" , comparison } ;
comparison    = column , ( "is empty" | "is not empty" | operator , literal ) ;
operator      = "is" | "is not" | "over" | "under" | "before" | "after" | "contains" ;

expression    = term , { ( "+" | "-" ) , term } ;
term          = factor , { ( "*" | "/" ) , factor } ;
factor        = literal | column | "(" , expression , ")" ;

table         = file | given-name ;
columns       = column , { "," , column } ;
```

### 4.1 Belirsizlikleri çözen kurallar

1. Adımın ilk kelimesi çekirdek fiili değilse satır `word` olarak okunur; tanımlı olup olmadığına kontrol bakar.
   Çekirdek fiilinin kalıbına uymayan satır K203'tür ve mesaj doğru kalıbı gösterir. Tanımsız kelimede kalıp hatası
   verilmez, yalnızca K201 verilir. Kelimeyi bir standart kütüphane tanımlıyorsa `Import` satırı önerilir.
2. Ayırıcı kelimeler kapalı bölge dışında, **soldan ilk** geçtikleri yerde ve bütün kelime olarak aranır.
3. Koşul önce ` or ` ile bölünür. Her parçada soldan ilk işleç kelimesi
   (`is over under before after contains`) sütunu değerden ayırır.
4. `is` bulunduğunda kalan metin sırayla denenir: tam olarak `not empty`, tam olarak `empty`,
   `not <value>`, `<value>`. Yani `ad is empty shop`, "empty shop" değeriyle karşılaştırmadır.
5. Değer boşsa ya da tırnaklı metnin yanında başka bir şey varsa K203'tür. Tırnaksız değerde K109'a uymayan bir virgül ya da
   `and is over under before after contains` kelimelerinden biri varsa K112'dir (tırnak önerilir). Yani `Keep a is x and b is y` hatadır,
   "x and b is y" metniyle karşılaştırma değildir.
6. Hesapta `(` ve `)` her yerde, `+ - * /` yalnızca iki yanı boşluksa işarettir. Aralarında kalan metnin
   tamamı bir işlenendir: 3.4'ün 1-5. sırasına uyarsa sabit, uymazsa sütundur. `[2026]` her zaman sütundur.
   Hesapta tırnaklı metin K203'tür.
   Alan satırında ilk kelime alan adıdır, kalanı ifadedir; alan adı ayrılmış kelime olabilir (`to`).
7. Hesapta tek başına eksi yoktur; `-5` sabittir, `-Tutar` yerine `0 - Tutar` yazılır.

## 5. AST

Parser yalnızca metinden bu ağacı üretir; dosya açmaz, sütunun varlığına bakmaz.
Her düğüm kaynak dosyasını ve satır numarasını taşır.

```
Task(title, imports: [name], when: When?, uses: [Resource], steps: [Step], approvals: [name], problems: [Problem])
When(days: day | weekday | monday .. sunday | month, day: int?, hour: int, minute: int)
Resource(kind: file | step, name)
Problem(column)

Open(source: TableRef)          Call(name)
Match(source: TableRef, key)    Keep(condition)        Remove(condition)
Add(name, value: Expr)          Choose(name, cases: [(Template, Condition)], default: Template)
Sort(column, descending: bool)  Total(column, groups)  Count(groups)
Show()                          Save(file)             Only(columns)
Word(name, args: [Arg], once_per: column?, every_days: int?)
Invalid()

Library(name, imports, steps: [StepDef], files: [FileDef], format: FormatDef?)
StepDef(name, params: [(name, type)], body: [Step] | Native(job, driver, result: type?))
FileDef(extension, reader: driver?, writer: driver?)
FormatDef(decimal, thousands, date, yes, no)

TableRef(kind: file | name, name)
Arg(name, value: Expr | Quoted(raw), raw)
Condition(any_of: [Comparison])                          at least one
Comparison(column, operator, literal?)
Expr = Template(parts: [text | Field(column)]) | BinOp(op, left, right) | Field(column) | Literal(type, value, raw)
```

Tırnaklı alan değeri `Quoted` olarak kalır, çünkü şablon mu, düz metin mi, desen mi olduğunu yalnızca parametre tipi (16.4) söyler; K108
hataları kelime tanımına bağlanırken bildirilir. Adlar, köşeli parantezle yazılıp yazılmadıklarını taşır (16.5'te gerekir).

Sol birleşme: `a - b - c` = `(a - b) - c`. Parantez AST'de ayrı düğüm değildir.

Parser hatada durmaz: hatalı satırı atlar, sonrakiyle sürer. Bir satır için en çok bir yazım hatası verilir.
Atlanan adımın yerine `Invalid` düğümü konur.

## 6. Değerler ve tipler

### 6.1 Tipler

| Tip | İçerik |
|---|---|
| Sayı | ondalık sayı; 28 anlamlı basamak, yarım çifte yuvarlanır. İkili kayan nokta kullanılmaz |
| Tarih | saati olmayan takvim günü |
| Mantık | evet / hayır |
| Metin | en az bir karakter, NFC, baş ve son boşluğu atılmış |
| Boş | tek değer; boş metin de Boş'tur |

`today`, komut başladığında yerel saate göre bir kez alınır ve bütün çalışma boyunca sabittir. Testler için dışarıdan verilebilir.

### 6.2 Sütun tipi

Sütun tipi, boş olmayan hücrelerinin tipidir. Hepsi boşsa `empty`, birden çok tip varsa `mixed`.
`unknown`, yalnızca hatadan sonra kontrolün kullandığı tiptir (10.3).

**Kod sütunu kuralı:** Bir sütunda yalnızca Sayı ve rakam dizisi metinler (`001` gibi, 7.3) varsa ve en az
bir rakam dizisi bulunuyorsa sütunun tamamı Metin olur; Sayı hücreleri ham yazımlarına döner
(sayı hücresinde kanonik metin, 6.4). Böylece `001, 002, 123` karışık değil, Metin'dir.

### 6.3 Katlama

`fold(s)`: `İ`, `I`, `ı` harflerini `i` yapar, sonra küçük harfe çevirir. `is`, `is not` ve `contains`
Metin karşılaştırırken iki yanı da katlar. Gruplama, `Match` ve `once per` katlamaz.

### 6.4 Gösterim

Gösterim, geçerli `Format` tanımına uyar (16.9). Örnekler `tr` içindir; `Format` import edilmemişse de `tr` geçerlidir.

| Tip | Ekranda, şablonda ve `contains` içinde | Kanonik metin (anahtar ve CSV) |
|---|---|---|
| Sayı | binlik ayırıcıyla, 2 hane (yarım yukarı); tam sayıysa ondalıksız: `12.500,50`, `700` | tam hassasiyet, binliksiz: `12500,5` |
| Tarih | `31.12.2026` | aynı |
| Mantık | `evet`, `hayır` | aynı |
| Metin | kendisi | aynı |
| Boş | boş metin | boş metin |

"Tam sayı" denetimi yuvarlamadan sonra yapılır: 4,999 `5` görünür. `-0` yerine `0` yazılır.

## 7. Tablo okuma

### 7.1 Kaynaktan ızgaraya

- Dosyanın uzantısına göre import edilmiş `File` tanımı bulunur (yoksa K401) ve `read` sürücüsü çağrılır.
- Sürücü ham bir **ızgara** döndürür: gerçek satır numarası ve hücre listesi. Ham hücre boş, metin, sayı, mantık, tarih
  ya da saattir. Başlık bulma ve hücre dönüşümü (7.2, 7.3) biçimden bağımsızdır ve çekirdektedir.
- Dosya yoksa K403 (çekirdek denetler). Sürücü dosyayı okuyamazsa K404 ya da daha özel bir 4xx kodu verir.

### 7.2 Başlık

1. Tamamen boş satırlar atılır. Satır kalmazsa K405.
2. Kalan ilk 10 satırdan, dolu hücrelerinin hepsi ham olarak metin olanlar adaydır. En çok dolu hücresi
   olan aday başlıktır; eşitlikte üstteki. Aday yoksa K405.
3. Başlıktan önceki satırlar atılır, sonrakiler veridir. Veri satırı olmaması hata değildir.
4. Başlık metni NFC'ye çevrilir, içindeki satır sonu ve art arda boşluklar tek boşluk olur, baş ve son boşluk atılır.
5. Aynı başlık iki kez geçerse K406. Başlığı boş olan sütun okunmaz; verisi varsa B07 bildirilir.
6. Başlığında `]`, `{` ya da `}` bulunan sütuna görevden erişilemez.

### 7.3 Hücre dönüşümü

- Mantık hücresi Mantık'tır. Tarih hücresi Tarih'tir, saat kısmı atılır. Yalnızca saat içeren hücre `HH:MM` metnidir.
- Sayı hücresi 15 anlamlı basamağa yuvarlanıp Sayı olur.
- Metin hücresi (CSV'de her hücre metindir): NFC, baş ve son boşluk atılır, sonra sırayla denenir:

`T` ve `D`, geçerli `Format` tanımının binlik ve ondalık ayırıcısıdır (16.9).

| Sıra | Biçim (tamamı uymalı) | Sonuç |
|---|---|---|
| 1 | boş | Boş |
| 2 | `yes`, `no` ya da `Format` tanımının `yes` ve `no` kelimeleri (katlanmış) | Mantık |
| 3 | `Format` sırası ve ayırıcısıyla geçerli tarih (gün ve ay 1-2 hane) ya da `YYYY-MM-DD` | Tarih |
| 4 | `0[0-9]+` ya da 15'ten çok rakam | Metin (rakam dizisi) |
| 5 | `-?[1-9][0-9]{0,2}(T[0-9]{3})+(D[0-9]+)?`, `T` boşsa atlanır | Sayı |
| 6 | `-?[0-9]+(D[0-9]+)?` | Sayı |
| 7 | `-?[0-9]+\.[0-9]+` | Sayı; nokta ondalık |
| 8 | diğer | Metin |

Sonuç: `tr` ile `1.250` bin iki yüz elli, `0.250` ve `1.25` ondalıktır. Görev dosyasındaki sabitlerin kuralı
farklıdır (3.4): orada `Format` ne olursa olsun nokta ondalıktır; görev her yerde aynı anlama gelir.

### 7.4 Satır kimliği

Her satır, geldiği dosya ve o dosyadaki gerçek satır numaralarının kümesini taşır. Süzme ve sıralama
kimliği korur, `Total` ve `Count` gruptaki kimlikleri birleştirir, `Match` sol satırın kimliğini korur.
Hata mesajları ve `debug --izle` bunu kullanır. Görev içinden erişilemez.

## 8. Koşullar

### 8.1 İşleçler

| İşleç | İzin verilen sütun tipi | Sabitin tipi | Doğru olduğu durum |
|---|---|---|---|
| `is` | karışık dışında hepsi | sütunla aynı | eşit |
| `is not` | karışık dışında hepsi | sütunla aynı | eşit değil **ya da hücre Boş** |
| `over`, `under` | Sayı | Sayı | `>`, `<` |
| `before`, `after` | Tarih | Tarih | `<`, `>` |
| `contains` | hepsi | herhangi biri | katlanmış gösterim, sabitin katlanmış ham metnini içeriyor |
| `is empty`, `is not empty` | hepsi | yok | hücre Boş, Boş değil |

- Boş hücre `is empty` ve `is not <literal>` dışında her koşulda yanlıştır.
- `empty` tipli sütun her işleçle kullanılabilir; tip hatası vermez.
- `or`: seçeneklerden en az biri doğruysa doğrudur. Hepsinin tipi kontrol edilir.
- Yanlış tip K303, karışık sütun K304'tür. K304 mesajı her tipten bir örnek satır gösterir.

### 8.2 Metin sütununda çıplak sabit

Sütun Metin ise tırnaksız sabitin tipi yok sayılır ve ham yazımı kullanılır.
`Müşteri Kodu is 123`, Metin sütununda "123" ile karşılaştırır. Tersi yoktur: Sayı sütununda `"123"` K303'tür.

## 9. Hesaplar ve şablonlar

### 9.1 Hesap

| Sol | İşlem | Sağ | Sonuç |
|---|---|---|---|
| Sayı | `+ - * /` | Sayı | Sayı |
| Tarih | `-` | Tarih | Sayı (gün; sol sağdan sonraysa artı) |
| `empty` | herhangi | herhangi | `empty` |

- Başka her birleşim K305, karışık sütun K304'tür.
- İşlenenlerden biri Boş ise sonuç Boş'tur; bu, sıfıra bölmeden önce gelir.
- Sıfıra bölme K501'dir ve kaynak satırı söyler.
- Tek bir sütun ya da sabit de hesaptır: `Add kopya: Tutar`.

### 9.2 Şablon

- `{Name}` o satırdaki değerin gösterimiyle (6.4) değişir. Adın başındaki ve sonundaki boşluk atılır; `{[Name]}` da geçerlidir.
- `{{` ve `}}` süslü parantezin kendisidir. Kapanmayan ya da boş `{` ve tek başına `}` K108'dir.
- Alanlardan biri Boş ise sonuç Boş'tur. Sonucun tipi Metin'dir.

## 10. Kontrol

### 10.1 Sıra

1. Parse. 2. Kütüphaneleri yükleme (16.2). 3. Bölüm ve izin kuralları. 4. Kaynak dosyaları okuma. 5. Adım adım şema.

Bütün aşamalar çalışır ve bulunanların hepsi satır, sonra kod sırasıyla listelenir. En az bir hata varsa
`dene`, `debug` ve `calistir` başlamaz. Kontrol yalnızca okur.

### 10.2 Bölüm ve izin kuralları

| Kural | Kod |
|---|---|
| İlk adım `Open` ya da `Open` ile başlayan bir `Step` olmalı | K204 |
| Kullanılan her dosya `Use` içinde olmalı | K310 |
| Kullanılan her gönderim adımı (`Native send`) `Use` içinde olmalı | K310 |
| Kullanılan her gönderim adımı için `Ask me before <step>` olmalı | K311 |
| `Save` hedefi, görevin `Open` ya da `Match` ile okuduğu bir dosya olamaz (sıradan bağımsız) | K312 |
| Aynı hedefe iki `Save` olamaz; kullanılan bir sürücünün ayırdığını bildirdiği dosya (`outbox` için `giden.csv`) hedef olamaz | K313 |
| Aynı kimlikte (13.3) iki gönderim adımı olamaz | K309 |
| `Problem` var ama gönderim adımı yok | K203 |
| `Use` ya da `Ask me` içindeki ad hiç kullanılmıyor; import edilen kütüphane hiç kullanılmıyor | U01 |
| `When` ve gönderim adımı var, `once per` yok | U02 |

Bu kurallar `Step` gövdeleri **açıldıktan sonra** uygulanır: bir kütüphanenin okuduğu, yazdığı ya da gönderdiği her şey
görevin kendi `Use` ve `Ask me` satırında yazmalıdır. Kütüphane izin veremez.

Dosyalar, sembolik bağları çözülmüş mutlak yola göre karşılaştırılır. Büyük/küçük harf ayırmayan dosya
sisteminde `Rapor.xlsx` ile `rapor.xlsx` aynı dosyadır.

### 10.3 Şema

Şema, sıralı (sütun, tip) listesidir. Her fiil, giriş şemasını denetler ve çıkış şemasını verir (bölüm 11).

- Olmayan sütun K301'dir. Mesaj benzer bir ad (varsa) önerir ve var olan sütunları sayar. Başlık bulunuyor ama
  parantez gerektiriyorsa (`Tutar (TL)`) parantezli yazılışı önerilir.
- `Invalid` düğümünden ya da şeması bulunamayan bir adımdan sonra şema `unknown` olur. Bu durumda sütun ve
  tip hatası verilmez. Şeması bilinen bir `Open` ile normale döner.
- `Add` ya da `Choose` içindeki ifade hatalıysa sütun yine eklenir, tipi `unknown` olur.
- `unknown` tipli sütun her yerde kabul edilir.
- Tipler süzmeden sonra yeniden hesaplanmaz: `mixed` sütun, `Keep` ile düzelse bile karışıktır.

## 11. Fiiller

Gösterim: `S` giriş şeması, `T` giriş tablosu.

### 11.1 Open

- **Kontrol:** verilen ad daha önceki bir `Call` ile tanımlı olmalı (K302). Dosya için bölüm 7.
- **Şema:** kaynağın şeması. **Sonuç:** kaynağın tablosu; `T` bırakılır. Dosya türünü `File` tanımı belirler.
- Aynı dosya bir çalışmada bir kez okunur, her `Open` aynı içeriği görür.

### 11.2 Call

- **Kontrol:** ad görevde ilk kez veriliyor olmalı (K306). **Şema ve sonuç:** `S`, `T`; ad `T`'ye bağlanır.

### 11.3 Match

`R` diğer tablo, `k` anahtar.

- **Kontrol:** `k` iki şemada da olmalı (K301). Tipleri aynı olmalı ya da biri Sayı diğeri Metin olmalı; değilse K303. Karışık K304.
- **Şema:** `S` + `R`'nin `S`'de bulunmayan sütunları, `R` sırasıyla. İki tarafta da olan başka sütunlarda `S` korunur, B03 bildirilir.
- **Sonuç:** `T`'nin her satırı bir kez, aynı sırayla. `R`'de anahtarı eşit satır varsa değerleri eklenir, yoksa Boş ve B02.
- Eşitlik birebirdir. Bir taraf Sayı, diğeri Metin ise iki taraf da kanonik metinle karşılaştırılır.
- Boş anahtar hiçbir şeyle eşleşmez. `R`'de Boş olmayan bir anahtar iki kez geçerse K502.

### 11.4 Keep, Remove

- **Kontrol:** bölüm 8. **Şema:** `S`. **Sonuç:** `Keep` koşulu doğru, `Remove` yanlış olan satırları sırasıyla bırakır.

### 11.5 Add

- **Kontrol:** ad `S`'de olmamalı (K307); ifade bölüm 9. **Şema:** `S` + (ad, ifadenin tipi). **Sonuç:** her satıra ifadenin değeri.

### 11.6 Choose

- **Kontrol:** ad `S`'de olmamalı (K307); her koşul bölüm 8, her metin 9.2. `otherwise` yoksa, sonda değilse ya da birden çoksa K205.
- **Şema:** `S` + (ad, Metin). **Sonuç:** yukarıdan aşağıya doğru olan ilk durumun metni, yoksa varsayılan.

### 11.7 Sort

- **Kontrol:** sütun var, karışık değil (K304). **Şema:** `S`.
- **Sonuç:** kararlı sıralama; eşitler iki yönde de giriş sırasını korur. Boş her iki yönde sondadır.
- Sayı ve Tarih doğal sırada, `hayır` < `evet`. Metin harf büyüklüğüne bakmadan Türkçe alfabeyle sıralanır:
  `a b c ç d e f g ğ h ı i j k l m n o ö p q r s ş t u ü v w x y z`. Burada `I` küçülünce `ı`, `İ` küçülünce `i` olur.
  Rakamlar harflerden önce gelir; diğer karakterler Unicode sırasıyla en başta.

### 11.8 Total

- **Kontrol:** toplanan sütun Sayı ya da `empty` (K303, K304). Toplanan sütun gruplarda olamaz, gruplar tekrar edemez (K308).
- **Şema:** gruplar yazılış sırasıyla + (toplanan sütun, Sayı).
- **Sonuç:** her farklı grup değeri için bir satır, ilk görülme sırasıyla. Boş hücre toplama katılmaz; hepsi Boş ise toplam 0'dır.
- Grup eşitliği tip ve değer olarak birebirdir. Boş kendi grubunu oluşturur.

### 11.9 Count

- **Kontrol:** gruplar var ve tekrar etmiyor; aralarında `count` yok (K308). **Şema:** gruplar + (`count`, Sayı). **Sonuç:** gruptaki satır sayısı.

### 11.10 Show

- **Şema ve sonuç:** `S`, `T`. Tabloyu ekrana yazar. Etki sayılmaz, onay istemez. Gösterilen satır sınırı uygulamaya bağlıdır, ama gizlenen satır sayısı yazılır.

### 11.11 Save

- **Kontrol:** 10.2; uzantının `write` sürücüsü olmalı (K401). **Şema ve sonuç:** `S`, `T`. **Etki:** `T`'nin o anki hâlini yazma (12.3).

### 11.12 Kütüphane adımı

`Word` düğümü, adındaki `Step` tanımına bağlanır.

- **Kontrol:** kelime tanımlı olmalı (K201). Her parametre tam bir kez yazılmalı: fazlası ya da tekrarı K207, eksiği K208.
  Değerler 16.4'e uyar. `once per` yalnızca `send` adımında kullanılabilir (K203); `every` sayısı en az 1 (K203).
- **Gövdesi `Do` olan:** 16.5. **`Native calculate`:** 16.6. **`Native send`:** bölüm 13.

### 11.13 Only

- **Kontrol:** sütunlar var (K301) ve tekrar etmiyor (K308). **Şema:** yalnızca yazılan sütunlar, yazılış sırasıyla. **Sonuç:** aynı satırlar.
- Atılan sütuna sonraki adımlarda erişilemez. Paylaşılacak dosyadan kişisel veriyi çıkarmanın yolu budur.

## 12. Çalıştırma ve etkiler

### 12.1 İki aşama

1. **Hesap:** Bütün adımlar bellekte, sırayla yürütülür. `Save` ve gönderim adımları kuyruğa etki ekler.
   Hata olursa kuyruk atılır; hiçbir şey yazılmaz.
2. **Etki:** Yalnızca `calistir` komutunda, kuyruk sırasıyla uygulanır.

`dene` ve `debug` etkileri gösterir ama uygulamaz; gönderim geçmişini okur, değiştirmez.

### 12.2 Onay

- Etki uygulanmadan hemen önce, etkinin türü ve kayıt sayısıyla sorulur. Yalnızca `e` ya da `evet` onaydır.
- Gönderim her zaman sorar. `Save`, `Ask me` içinde yazıyorsa ya da hedef dosya zaten varsa sorar.
- Uçbirim yoksa cevap hayırdır. Reddedilen etki atlanır ve B06 bildirilir; sonraki etkiler sürer.
- Kaydı kalmayan gönderim sorulmaz.
- Soru, adımın taslak mı yazacağını yoksa gerçekten mi göndereceğini, gerçek gönderimde de sürücü oturumunun notunu (16.6; sunucu ve gönderen gibi) söyler.
- İlk sorudan önce, kaydı olan her gönderim adımı için `prepare` çağrılır. Biri başarısızsa K503 verilir ve **hiçbir** etki uygulanmaz.

### 12.3 Save

- `write` sürücüsü aynı klasördeki geçici bir yola yazar, çekirdek sonra adını değiştirir. Yarım dosya kalmaz.
- Sürücü tipli değerleri alır. Metin, `=` ile başlasa bile formül olarak yazılmaz.
- Yazma ya da gönderme başarısızsa K503; kalan etkiler uygulanmaz ve tamamlananlar listelenir.
- Karşı taraf yalnızca bir kaydı reddederse sürücü B04 bildirir: o kayıt atlanır, geçmişe yazılmaz, gönderim sürer.

### 12.4 Bekleyen etkiler

Görev, başında kimse yokken hazırlanıp sonra onaylanabilir.

**Hazırlama** (`hazirla`)

- Hesap 12.1'deki gibi yapılır. Sonra kuyruk sırasıyla: soru sormayacak `Save` (12.2) yazılır; diğer bütün etkiler **bekler**. Soru sorulmaz,
  gönderim yapılmaz, `prepare` (16.6) çağrılmaz, gönderim geçmişi değişmez. Kaydı olmayan gönderim adımı beklemez.
- Bekleyen her şey eksiksiz saklanır: gönderimde adım kelimesi, sürücü adı, kimlik, `every n days` ve her kaydın alanları, anahtarı ve kaynağı; `Save`
  için dosya adı, satır sayısı ve yazılacak baytlar. Bu yüzden onay, veri dosyaları sonradan değişse de hesaplanmış olanı uygular.
- Dosya `.kostur/bekleyen/<görev dosyasının adı>.json`. İçinde tarih, bildirimler ve **özet** de vardır: görev dosyası ile yüklediği `lib/` dosyalarının
  SHA-256 özeti. Her hazırlıkta yazılır ve öncekinin **yerine geçer**; bekleyen bir şey olmasa ya da hazırlık başarısız olsa da. Başarısızlık,
  mesajlarıyla saklanır.

**Onaylama** (`onayla`)

- Okunamayan bekleyen dosyası K511'dir. Özet, bugünkü dosyalarınkinden farklıysa K510: kişi artık göreve uymayan bir şeyi onaylamış olurdu.
  İki durumda da hiçbir şey uygulanmaz, dosya kalır.
- Gönderim geçmişinde bulunan kayıtlar önce çıkarılır ve 13.2'deki kurala ve bugünün tarihine göre B05 ile bildirilir.
- `prepare` 12.2'deki gibi çağrılır. Sonra her etki için hazırlık tarihi ve içeriğin **tamamı** gösterilir (her kayıt bütün alanlarıyla; `Save` için
  dosya, satır sayısı ve dosyanın var olup olmadığı), onay sorulur.
- Her kayıttan sonra bekleyen dosyası o kayıt olmadan yeniden yazılır, B04'te de; gönderilen kayıt önce geçmişe girer. K503'ten sonra kalan
  kayıtlar beklemeyi sürdürür.
- Cevap evet değilse ikinci bir soru etkinin silinip silinmeyeceğini sorar. Yalnızca `e` ya da `evet` siler; yoksa beklemeyi sürdürür.
- Komut bitince B05 ile çıkarılan kayıtlar bekleyen dosyasından da çıkmış olur.
- Bir soruya cevap alınamazsa (uçbirim yoksa) hiçbir şey uygulanmaz, silinmez ve dosya olduğu gibi kalır.

**Aynı anda bir tane:** `calistir`, `hazirla` ve `onayla` görev klasörünü kilitler (`.kostur/kilit`); süreç bitince kilidi sistem bırakır. Kilit alınmışsa K512,
hiçbir şey yapılmaz.

## 13. Gönderim adımları

`Native send` ile tanımlanan adımlardır (`Email` gibi). Aşağıdaki kurallar çekirdektedir; kütüphane değiştiremez.

### 13.1 Kontrol

- Her alan bir ifadedir ve her satır için hesaplanır. Tipi parametrenin tipine uymalıdır (K303, K304). `text` alanına başka tipte bir
  sütun yazılamaz; şablon kullanılır: `"{Tutar}"`.
- `once per` sütunu ve her `Problem` sütunu, gönderim adımının giriş şemasında olmalıdır (K301).

### 13.2 Satırların elenmesi

1. Her `Problem` sütunu için, o sütunu Boş olan satır atlanır (B01).
2. Alanlardan biri Boş çıkan satır kaldıysa K504. Mesaj satırı ve boşluğa yol açan sütunu söyler, `Problem` satırını önerir.
3. Sürücünün `validate` işlevi bir satırı geçersiz bulursa (hatalı adres gibi) satır atlanır (B04).
4. `once per` varsa: anahtarı Boş olan satır atlanır (B01). Kalanlarda aynı anahtar iki kez varsa K505.
5. `once per` varsa: geçmişte bulunan satır atlanır, toplu olarak B05 bildirilir. `every n days` varsa yalnızca
   son gönderimden bu yana `n` günden az geçmişse atlanır.

Çıkış şeması `S`, sonucu kalan satırlardır. Kalan her satır için bir gönderim kuyruğa girer.

### 13.3 Geçmiş

- Görev klasöründe `.kostur/gonderilen.json`. Bir gönderim adımının **kimliği**: görev adı, adım kelimesi, ilk alanın yazılışı,
  `once per` sütunu ve sürücünün taslak mı yazdığı yoksa gerçekten mi gönderdiği. Böylece taslak hiçbir zaman gönderilmiş sayılmaz. Kayıt, kimlik ile anahtara karşılık son gönderim tarihidir. Anahtar `Format` tanımından bağımsız yazılır:
  Sayı ondalık noktayla, Tarih `YYYY-MM-DD`, Mantık `yes`/`no`. Bu yüzden `Format` değişince kimseye yeniden gönderilmez.
- Her gönderimden hemen sonra yazılır. `once per` yoksa geçmiş tutulmaz.
- Dosya bozuksa K506 ile durulur; boş sayılmaz, çünkü herkese yeniden gönderilirdi.
- Görev adı değişirse geçmiş sıfırdan başlar.

## 14. Komutlar

| Komut | Davranış |
|---|---|
| `kostur kontrol <task>` | bölüm 10; sorun yoksa bunu söyler |
| `kostur kontrol <x.lib>` | kütüphaneyi tek başına denetler: yazım, import, sürücü, parametre (16.7) |
| `kostur acikla <task>` | parse eder, kütüphaneleri yükler, her adımı bir Türkçe cümleyle yazar; `Step` gövdesini girintili açar. Excel gerekmez |
| `kostur dene <task>` | kontrol + hesap; her adımın satır sayısı, etkiler, bildirimler; `Step` gövdesi girintili gösterilir |
| `kostur debug <task> [--izle <value>]` | `dene` gibi; her adımdan sonra tabloyu ve elenen satır sayısını gösterip bekler |
| `kostur calistir <task>` | kontrol + hesap + etki |
| `kostur hazirla <task> [--bildir]` | kontrol + hesap; onay istemeyeni yazar, kalanı saklar (12.4). `--bildir` ayrıca sistem bildirimi gösterir |
| `kostur onayla <task>` | bekleyen etkileri gösterir, sorar, uygular (12.4) |
| `kostur bekleyenler [<folder>]` | klasörde hazırlanan her görev için tarih, bekleyenler ya da saklanan hata. Varsayılan: bulunulan klasör |
| `kostur zamanla <task>` | sistem, `When` zamanında `hazirla --bildir` çalıştırır (14.1) |
| `kostur zamanla --kaldir <task>`, `kostur zamanla --liste` | zamanlamayı kaldırır; zamanlamaları listeler |
| `kostur sutunlar <file> [--format <library>]` | satır sayısı, sütunlar, tipler, boş hücre sayısı; standart kütüphanelerin türlerini tanır |

- `--izle <value>`: herhangi bir hücresinin gösterimi değere (katlanmış) eşit olan kaynak satırları izler; her adımda durduğunu,
  elendiğini ya da bir gruba katıldığını söyler. Değer hiç bulunmazsa bunu yazar.
- `debug`, uçbirim yoksa beklemeden bütün adımları yazar.
- Çıkış kodu: 0 başarı (uyarı, bildirim ve reddedilen onay dahil), 1 görev hatası, 2 yanlış komut kullanımı.
- Sonuçlar standart çıktıya, hatalar standart hataya yazılır.

### 14.1 Zamanlama

- Zamanlama, sistemin kendi zamanlayıcısında ve yalnızca bu kullanıcı içindir; açık kalan bir Koştur süreci yoktur. macOS: `launchd` kaydı. Linux:
  `systemd` kullanıcı zamanlayıcısı. Başka sistemde ya da `systemd` kullanıcı oturumu olmayan Linux'ta `zamanla` bunu söyler ve 1 ile çıkar; diğer
  bütün komutlar çalışır.
- Zamanlanmış çalışma yalnızca **hazırlar**. Hiçbir zaman göndermez, soru sormaz.
- `zamanla`, hatasız (bölüm 10) ve `When` satırı olan bir görev ister. Aynı dosya yeniden zamanlanırsa eskisinin yerine geçer.
- O saatte bilgisayar uykudaysa çalışma uyanınca yapılır. Kapalıysa ya da kullanıcı oturum açmamışsa: macOS'ta o çalışma kaçırılır; Linux'ta, kaç
  tane kaçmış olursa olsun, sonraki oturum açılışında bir kez yapılır. Zamanlamak, kurulmadan önceki bir saati hiçbir zaman telafi etmez.
- Bildirim görev adını ve kaç etkinin beklediğini ya da hazırlığın başarısız olduğunu veya başlayamadığını (K512, görev dosyası yok) söyler. Tablodan veri içermez.
- `zamanla`, macOS'ta görev Masaüstü, Belgeler, İndirilenler ya da iCloud Drive içindeyse uyarır (sistem arka plan çalışmasına erişim vermeyebilir);
  Linux'ta `notify-send` yoksa uyarır (bildirim çıkmaz, sonucu `bekleyenler` gösterir).
- `--kaldir`, görev dosyası artık yoksa da çalışır.

## 15. Tanı kodları

Biçim: `Satır <n>: <message> [<code>]`. Hata bir `Step` gövdesindeyse görevdeki çağrı satırı önce, kütüphane yeri sonra yazılır:
`Satır 12 (tahsilat.lib, satır 8): ...`. Hangi durumda hangi kodun verildiği bağlayıcıdır; mesajın kelimeleri değişebilir,
ama satırı, sorunlu metni ve (varsa) çözümü içermelidir.

| Kod | Durum |
|---|---|
| **1xx** | **Yazım** |
| K101 | dosya UTF-8 değil |
| K102 | görev adı eksik |
| K103 | bölüm sırası yanlış ya da bölüm tekrar ediyor |
| K104 | satır anlaşılmadı ya da bölümün içeriği eksik |
| K105 | `Do` yok ya da boş |
| K106 | tırnak ya da köşeli parantez kapanmamış |
| K107 | ad boş |
| K108 | metinde geçersiz `\` ya da `{ }` |
| K109 | Türkçe sayı biçimi; noktalı yazılış önerilir |
| K110 | takvimde olmayan tarih |
| K111 | koşulda boş metin |
| K112 | virgül, `and` ya da işleç kelimesi içeren değer tırnak istiyor |
| K113 | `When` anlaşılmadı; geçerli kalıplar yazılır |
| **2xx** | **Adım kalıbı** |
| K201 | bilinmeyen fiil ya da adım; gerekirse `Import` önerilir |
| K202 | yalnızca `.lib` dosyasında kullanılan kelime |
| K203 | kalıba uymuyor |
| K204 | görev `Open` ile başlamıyor |
| K205 | `Choose` için `otherwise` eksik, yanlış yerde ya da tekrar ediyor |
| K207 | adımın böyle bir alanı yok ya da alan tekrar ediyor |
| K208 | alan eksik |
| K209 | desen (`pattern`) geçersiz |
| **3xx** | **Anlam, izin ve onay** |
| K301 | sütun yok |
| K302 | verilen ad tanımlı değil |
| K303 | tip uyuşmuyor |
| K304 | karışık tipli sütun |
| K305 | bu tiplerle hesap yapılamaz |
| K306 | verilen ad ikinci kez kullanılıyor |
| K307 | sütun zaten var |
| K308 | grup listesi geçersiz |
| K309 | aynı kimlikte iki gönderim adımı |
| K310 | `Use` içinde izin yok |
| K311 | gönderim adımı için `Ask me before` eksik |
| K312 | `Save` kaynak dosyaya yazıyor |
| K313 | `Save` hedefi tekrar ediyor ya da ayrılmış |
| **4xx** | **Dosya** |
| K401 | dosya türünü tanıyan kütüphane yok ya da yazma desteklenmiyor |
| K402 | izin verilmeyen yol |
| K403 | dosya bulunamadı |
| K404 | dosya açılamadı |
| K405 | başlık satırı bulunamadı |
| K406 | aynı başlık iki kez |
| K407 | formülün hesaplanmış değeri yok; Excel'de açıp kaydedin |
| K408 | hücrede Excel hatası |
| **5xx** | **Çalışma** |
| K501 | sıfıra bölme |
| K502 | `Match` anahtarı diğer tabloda tekrar ediyor |
| K503 | dosya yazılamadı, gönderim başarısız ya da zamanlama kurulamadı |
| K504 | gönderim alanı boş, `Problem` satırı yok |
| K505 | `once per` anahtarı aynı çalışmada tekrar ediyor; `Total` önerilir |
| K506 | gönderim geçmişi okunamadı |
| K507 | `calculate` sürücüsü hata verdi ya da yanlış tip döndürdü |
| K510 | görev ya da kütüphane hazırlıktan sonra değişti; yeniden hazırlayın |
| K511 | bekleyen dosyası okunamıyor |
| K512 | bu klasörde başka bir `kostur` çalışıyor |
| **6xx** | **Kütüphane** |
| K601 | kütüphane bulunamadı |
| K602 | kütüphane dosyasında yazım hatası |
| K603 | döngü: import ya da `Step` kendine dönüyor |
| K604 | aynı adım kelimesi ya da dosya türü iki kez tanımlı, ya da iki `Format` birden geçerli |
| K605 | sürücü kurulu değil |
| K606 | sürücü bu işi yapmıyor ya da parametreleri uymuyor |
| K607 | aynı adda iki kütüphane var |
| K608 | parametre tanımı geçersiz |
| K609 | `Format` tanımı geçersiz |
| **Uyarı** | |
| U01 | `Use` içinde kullanılmayan kaynak |
| U02 | zamanlanmış e-postada `once per` yok |
| U03 | üç ondalıklı sayı binlik sanılmış olabilir |
| **Bildirim** | |
| B01 | boş değer yüzünden satır atlandı |
| B02 | `Match` karşılığı bulunamadı |
| B03 | `Match` ortak sütunu getirmedi |
| B04 | sürücü değeri geçersiz buldu, satır atlandı |
| B05 | daha önce gönderilmiş, atlandı |
| B06 | onay verilmedi, etki uygulanmadı |
| B07 | başlıksız sütun okunmadı |

## 16. Kütüphaneler

Kütüphane, yeniden kullanılan otomasyon parçasıdır. Üç şey tanımlar: **`Step`** (yeni adım kelimesi), **`File`** (yeni dosya türü) ve
**`Format`** (bir bölgenin sayı, tarih ve evet/hayır yazımı).

### 16.1 Dosya ve gramer

Dosya `<name>.lib`, kodlama ve satır kuralları bölüm 1'deki gibidir. `Library` satırındaki ad dosya adıyla aynıdır (K602).
`Library`, `Import`, `Step`, `File`, `Format`, `Do` ve `Native` satır başında; parametreler, `Format` alanları ve adımlar girintili yazılır.

```ebnf
library       = "Library" , library-name , [ import ] , definition , { definition } ;
definition    = step-def | file-def | format-def ;
step-def      = "Step" , step-word , { parameter } , ( do | native-job ) ;
parameter     = field-name , type ;
type          = "text" | "number" | "date" | "yes/no" | "column" | "new column" | "pattern" ;
native-job    = "Native" , ( "send with" , driver
                           | "calculate with" , driver , "," , "gives" , result-type ) ;
result-type   = "text" | "number" | "date" | "yes/no" ;
file-def      = "File" , "." , extension , "Native" , file-job , { "," , file-job } ;
file-job      = ( "read" | "write" ) , "with" , driver ;
format-def    = "Format" , format-field , { format-field } ;
format-field  = ( "decimal" | "thousands" | "date" | "yes" | "no" ) , string ;
```

`.lib` dosyasındaki her yazım hatası K602'dir; mesajında asıl kod da yazar.

### 16.2 Bulma ve yükleme

- `Import x` önce görev klasöründeki `lib/x.lib`, sonra standart kütüphane klasöründe aranır. İkisinde de varsa K607;
  biri diğerini sessizce gizlemez. Hiçbirinde yoksa K601.
- Kütüphaneler birbirini import edebilir. Döngü K603'tür. Bir kütüphane çalışmada bir kez yüklenir.
- Yüklenen **bütün** kütüphanelerde adım kelimeleri ve uzantılar tek olmalıdır; çekirdek fiili yeniden tanımlanamaz (K604).

### 16.3 Görünürlük

Bir dosya yalnızca **kendi import ettiği** kütüphanelerin adımlarını ve dosya türlerini kullanabilir; kütüphane ayrıca kendi
`Step`lerini kullanır. Dolaylı import görünmez. `Use` ve `Ask me` istisnadır: dolaylı gelen bir gönderim adımının adı da yazılabilir.

### 16.4 Parametreler

| Tip | Çağrıda yazılan | Not |
|---|---|---|
| `text`, `number`, `date`, `yes/no` | `Do` gövdeli adımda sabit; `Native` adımda her satır için ifade | tip uymazsa K303 |
| `column` | giriş şemasındaki bir sütun | yoksa K301; satıra göre değişen değer geçirmenin yolu budur |
| `new column` | giriş şemasında olmayan bir ad | varsa K307 |
| `pattern` | tırnaklı ham metin; yalnızca `""` tırnak demektir, `\` ve `{}` özel değildir | sabittir; sürücü geçersiz bulursa K209. Yalnızca `Native` adımda ya da ona geçirilmek üzere |

- `Do` gövdeli adımda metin sabiti düz metindir, `{}` şablonu değildir. Şablon gerekiyorsa görevde `Add` ile sütun üretilip `column` olarak geçirilir.
- Parametre adları bir `Step` içinde tektir. `Do` gövdeli adımda parametre adı 3.2'deki ayrılmış kelimelerden ya da 3.4'ün 1-2. sırasındaki
  sabitlerden biri olamaz. `send` adımında `column` ve `new column` kullanılamaz. Aykırılık K608'dir.

### 16.5 `Do` gövdeli adım

- Çağrı, gövdenin o yere açılmasıyla aynı anlama gelir: giriş tablosu gövdenin ilk adımına girer, son adımın tablosu çağrının sonucudur.
- Gövdede, parametre adıyla **birebir aynı** olan çıplak ad, çıplak koşul değeri ve `{name}` parametrenin değeridir. Parametre her zaman önceliklidir;
  aynı adda gerçek bir sütuna `[name]` ile erişilir.
- Gövde `Open` ile başlıyorsa giriş tablosu bırakılır; böyle bir adım görevin ilk adımı olabilir.
- `Call it` ile verilen ad yalnızca o çağrının içinde görünür; dışarıdaki adlar içeride görünmez.
- Gövdede eklenen sütunlar çağrıdan sonra da kalır. Çağıranın sütunuyla çakışmaması için `new column` parametresi önerilir.
- Bir `Step` doğrudan ya da dolaylı olarak kendini çağıramaz (K603). Bu yüzden her görev sonlanır.

### 16.6 Sürücüler (`Native`)

| İş | İmza | Anlamı |
|---|---|---|
| `read` | `read(source) -> [(row_number, [raw cell])]` | 7.1 |
| `write` | `write(target, columns, rows)` | 12.3 |
| `send` | `validate(fields) -> error text or none`, `send(fields, context)` | satır başına bir kez; `context` görev klasörü, görev adı, `today` ve `session` |
| `send` (isteğe bağlı) | `prepare(context) -> session` | her gönderim adımı için bir kez, bütün etkilerden önce; ayarları okur, bağlanmaz. Oturumda `note` ve `close()` vardır |
| `calculate` | `check(constants) -> error text or none`, `calculate(fields) -> value` | `check` kontrolde bir kez, `calculate` satır başına bir kez; yan etkisiz |

- Sürücü ada göre kayıtlı bir Python nesnesidir; yaptığı işleri ve parametre adlarıyla tiplerini bildirir. Yükleme sırasında `.lib` ile
  karşılaştırılır (K605, K606).
- Yalnızca taslak yazan `send` sürücüsü bunu bildirir (`drafts`).
- Kayıt, kurulu Python paketinin `kostur.drivers` giriş noktasıyla olur. **`.lib` dosyası Python kodu, modül yolu ya da adres içeremez.**
  Kurulu sürücü güvenilir koddur; dil onu sınırlamaz.
- `read`, `calculate`, `check` ve `validate` hiçbir şeyi değiştirmez, çünkü `dene` sırasında da çağrılır. `write` ve `send` yalnızca etki aşamasında çağrılır.
- `calculate` adımında tam bir `new column` parametresi olur; sonuç, `gives` tipiyle oraya yazılır. Diğer parametrelerden biri Boş ise sürücü
  çağrılmaz, sonuç Boş olur. Görevde yazılan, içinde `{...}` olmayan metin sürücüye aynen verilir; burada `""` Boş değil, boş metindir. `column` parametresinde sürücü o satırdaki değeri alır. Hata ya da yanlış tip K507'dir.

### 16.7 Kütüphaneyi tek başına kontrol

Giriş şeması `unknown` kabul edilir. Yazım, import, sürücü, parametre, sabit tipleri ve adım kelimeleri denetlenir.

### 16.8 0.1'de olmayanlar

İsteğe bağlı parametre, tablo parametresi, sürüm numarası ve uzaktan kütüphane indirme yoktur. Zamanlayıcı geldiğinde, onaydan sonra değişen
bir kütüphanenin görevi yeniden onaya düşürmesi gerekecektir.

0.1'de geçerli bir görev, 0.x sürümlerinde aynı anlamla geçerli kalır.

### 16.9 `Format`

- `Format` yalnızca veridir; sürücü ve Python içermez. Metin hücrelerini okurken (7.3) ve gösterimde (6.4) kullanılır. Görevdeki sabitler (3.4),
  katlama (6.3) ve sıralama (11.7) ona bağlı değildir.
- Geçerli `Format`, **görevin** doğrudan import ettiği kütüphanedekidir. Yoksa `tr` geçerlidir. İki tane varsa K604.
  Dolaylı gelen `Format` etkisizdir.
- Beş alanın her biri tam bir kez, düz metin olarak verilir. `decimal` `.` ya da `,` olur. `thousands` `.`, `,`, `'`, boşluk ya da boş metindir ve
  `decimal` ile aynı olamaz. `date` içinde `DD`, `MM` ve `YYYY` birer kez, iki yerde de aynı ayırıcıyla (`.`, `/` ya da `-`) geçer. `yes` ve `no` boş olamaz,
  katlanmış hâlleri farklıdır ve `yes` ile `no` anlamını ters çeviremez. Aykırılık K609'dur.

## 17. Uyum testleri

Uygulama en az bu tabloları test olarak içerir.

### 17.1 Görev sabitleri (3.4)

| Yazılış | Sonuç |
|---|---|
| `1250.50` | Sayı 1250.50 |
| `-5` | Sayı -5 |
| `1.250` | Sayı 1.250 |
| `1.250,50` | K109 |
| `1,5` | K109 |
| `1.250.000` | K109 |
| `001` | Metin 001 |
| `31.12.2026` | Tarih 2026-12-31 |
| `2026-12-31` | Tarih 2026-12-31 |
| `31.02.2026` | K110 |
| `HAYIR` | Mantık hayır |
| `Aydın` | Metin Aydın |

### 17.2 Hücre metinleri (7.3)

`tr` ile; `en-us` için aynısı 17.6'dadır.

| Hücre | Sonuç |
|---|---|
| `1.250,50` | Sayı 1250.50 |
| `1.250` | Sayı 1250 |
| `1.25` | Sayı 1.25 |
| `0.250` | Sayı 0.250 |
| `0,5` | Sayı 0.5 |
| `1250` | Sayı 1250 |
| `0` | Sayı 0 |
| `001` | Metin 001 |
| `05321234567` | Metin 05321234567 |
| `1234567890123456` | Metin 1234567890123456 |
| `5.1.2026` | Tarih 2026-01-05 |
| `31.02.2026` | Metin 31.02.2026 |
| `Evet` | Mantık evet |
| `F-201` | Metin F-201 |

### 17.3 Koşul ayrıştırma (4.1)

| Koşul | Sütun | İşleç | Değer |
|---|---|---|---|
| `Son Ödeme before today` | Son Ödeme | before | today |
| `şehir is not empty` | şehir | is not empty | - |
| `şehir is empty` | şehir | is empty | - |
| `şehir is not Aydın` | şehir | is not | Aydın |
| `ad is empty shop` | ad | is | empty shop |
| `[Paid by] is Ali` | Paid by | is | Ali |
| `E-posta contains @firma` | E-posta | contains | @firma |
| `not is "a or b"` | not | is | a or b |

### 17.4 Davranış

`today` = 31.12.2026. Görev, [ornekler.md](ornekler.md) içindeki 3. örnektir; Excel dosyaları `samples/eposta/` klasöründedir.

| Durum | Beklenen |
|---|---|
| haftalık tahsilat, `dene` | satır sayıları 7, 6, 5, 5, 5, 5, 5, 5, 5, 5, 3, 3, 2; iki taslak: demir@example.com 12.500,50 TL, ayse@example.com 4.800 TL; B02 M5; bir B01 |
| aynı görev, `dene` | klasörde hiçbir dosya oluşmaz ya da değişmez |
| aynı görev iki kez `calistir`, onaylı | ikincide gönderim yok, B05 2 kayıt |
| 7 gün sonra yeniden | iki gönderim |
| `Save as faturalar.xlsx` | K312, dosya değişmez |
| üç ayrı satırda yazım, sütun ve tip hatası | üçü birden listelenir |
| son satırda yazım hatası | hiçbir adım yürütülmez |
| önce `Save`, sonra sıfıra bölme | K501, dosya yazılmaz |
| `once per Müşteri`, aynı müşteri iki satırda | K505, gönderim yok |
| şehri Boş satır, `Keep şehir is not Aydın` | satır kalır |
| `001, 002, 123` sütunu, `Keep Kod is 123` | bir satır |
| `=1+1` metni, `Save` xlsx | hücre metindir |
| `Total` sonrası düşen sütunu kullanmak | K301 |

### 17.5 Kütüphaneler

| Durum | Beklenen |
|---|---|
| `Import excel` olmadan `Open a.xlsx` | K401, `Import excel` önerilir |
| `Import email` olmadan `Email` | K201, `Import email` önerilir |
| çekirdek paketi tek başına | `xlsx`, `csv` ya da `email` geçmez; testleri bellekteki deneme sürücüleriyle çalışır |
| `Overdue` çağrısı ile gövdesinin elle yazılmış hâli | aynı tablo |
| kütüphanenin içindeki `Email`, görevin `Use` satırında yok | K310 |
| `a` → `b` → `a` import | K603 |
| iki kütüphanede `Step Email` | K604 |
| `Step Keep` | K604 |
| `Import tr, en-us` | K604 |
| `once per` varken iki çalıştırma arasında `Format` değişti | yeniden gönderilmez |
| görev klasöründe `lib/email.lib` | K607 |
| kurulu olmayan sürücü | K605 |
| alan eksik; alan adı yanlış | K208; K207 |
| gövdede tip hatası | mesajda hem görev hem `.lib` satırı |
| `days` parametresi ve `days` adlı gerçek sütun | `days` parametre, `[days]` sütun |
| `Mask`, değer `first + last` kadar ya da daha kısa | tamamı `*` |
| `pattern "\d{4}"` | ham geçer; K108 verilmez |
| `pattern "("` | kontrolde K209 |
| `Only` sonrası `Save` | dosyada atılan sütun yok |

### 17.6 `en-us` ile hücre metinleri

| Hücre | Sonuç |
|---|---|
| `1,250.50` | Sayı 1250.50 |
| `1,250` | Sayı 1250 |
| `1.250` | Sayı 1.250 |
| `1,25` | Metin 1,25 |
| `12/31/2026` | Tarih 2026-12-31 |
| `31/12/2026` | Metin 31/12/2026 |
| `31.12.2026` | Metin 31.12.2026 |
| `2026-12-31` | Tarih 2026-12-31 |
| `Yes` | Mantık yes |
| `evet` | Metin evet |

## 18. Standart kütüphaneler

Koştur ile birlikte gelir, ama çekirdeğin parçası değildir; `Import` ister. Her biri tek başına tam bir `.lib` dosyasıdır.

### 18.1 csv

```lib
Library csv

File     .csv
Native   read with csv, write with csv
```

- **Okurken ayırıcı:** `;`, sekme ya da `,`. Her biri için boş olmayan ilk 10 kayıt bölünür; en çok kayıtta aynı sayıda (en az 2) alan veren
  kazanır, eşitlikte yukarıdaki sıra geçerlidir. Sekme ve `,` yalnızca ilk kaydı bölüyorsa sayılır. Hiçbiri bölmüyorsa `;`.
- **Okuma:** tırnaklama RFC 4180. UTF-8 (BOM olabilir); çözülemezse Windows-1254. Her hücre metindir.
- **Yazma:** `Format` tanımının `decimal` değeri `,` ise ayırıcı `;`, değilse `,`. UTF-8 (BOM'lu), CRLF, kanonik metin (6.4).

### 18.2 excel

```lib
Library excel

File     .xlsx
Native   read with xlsx, write with xlsx
```

- **Okuma:** ilk sayfa. Gizli satır ve sütunlar da okunur. Birleştirilmiş hücrede değer sol üsttedir, diğerleri boştur.
  Hesaplanmış değeri saklanmamış formül K407, hata hücresi (`#N/A`, `#REF!` ...) K408'dir; kullanılmayan sütunda da verilir.
- **Yazma:** tek sayfa, ilk satır başlık. Sayı sayı, Tarih tarih (`DD.MM.YYYY` biçimiyle), Mantık `evet`/`hayır` metni, Boş boş hücre, Metin metin hücresi.

### 18.3 email

```lib
Library email

Step     Email
  to       text
  subject  text
  body     text
Native   send with outbox
```

- `outbox` sürücüsü 0.1'de gerçek gönderim yapmaz: görev klasöründeki `giden.csv` sonuna `tarih;adres;konu;metin` ekler, dosya yeniyse başlık yazar.
  Gerçek gönderim için `Import email` yerine `Import smtp` yazılır (18.7); görevde başka bir şey değişmez.
- `validate`: adreste tam bir `@`, iki yanı dolu; boşluk, virgül, noktalı virgül ve denetim karakteri yok. Konuda satır sonu yok.

### 18.4 regex

```lib
Library regex

Step     Rewrite
  from     column
  pattern  pattern
  with     text
  into     new column
Native   calculate with regex-replace, gives text

Step     Extract
  from     column
  pattern  pattern
  into     new column
Native   calculate with regex-extract, gives text
```

- Söz dizimi Python `re` modülününkidir. `from` değeri kanonik metniyle (6.4) aranır.
- `Rewrite` bütün eşleşmeleri `with` metniyle değiştirir; `with` düz metindir, grup göndermesi yoktur. **Eşleşme yoksa metin aynen kalır.** `with ""` eşleşmeleri siler.
- `Extract` ilk eşleşmeyi verir: desende grup varsa ilk grubu, yoksa tamamını. Eşleşme yoksa Boş.
- Desenleri günlük kullanıcıya göstermeyin; anlamlı adı olan bir `Step` içine sarın.

### 18.5 maskeleme

```lib
Library maskeleme

Step     Mask
  from     column
  first    number
  last     number
  into     new column
Native   calculate with mask, gives text
```

- Kanonik metnin ilk `first` ve son `last` karakteri kalır, aradaki her karakter `*` olur. Metin `first + last` karakterden uzun değilse
  **tamamı** `*` olur. Negatif ya da kesirli sayı K507'dir.
- Desene dayanmaz; beklenmeyen biçimdeki veri de gizlenir.
- Asıl sütun tabloda kalır. Kaydetmeden önce `Only` ile atılmalıdır.

### 18.6 tr, en-us

```lib
Library tr

Format
  decimal    ","
  thousands  "."
  date       "DD.MM.YYYY"
  yes        "evet"
  no         "hayır"
```

```lib
Library en-us

Format
  decimal    "."
  thousands  ","
  date       "MM/DD/YYYY"
  yes        "yes"
  no         "no"
```

Başka bölgeler aynı yolla, yeni bir `.lib` dosyasıyla eklenir.

### 18.7 smtp

```lib
Library smtp

Step     Email
  to       text
  subject  text
  body     text
Native   send with smtp
```

18.3 ile aynı `Email` adımı, ama **gerçekten gönderir**. İkisi birden import edilirse K604; böylece görevin hangisini kullandığı `Import` satırında görülür.

- Ayarlar görev klasöründeki `eposta.toml` dosyasındadır:

```toml
sunucu    = "smtp.example.com"
port      = 587
guvenlik  = "starttls"
kullanici = "rapor@example.com"
gonderen  = "Muhasebe <rapor@example.com>"
```

- `guvenlik`, `starttls` (varsayılan, port 587) ya da `ssl` (port 465) olur. Şifrelemesiz seçenek yoktur; sunucu sertifikası doğrulanır.
  `kullanici` yoksa oturum açılmaz. Bilinmeyen alan, eksik `sunucu` ya da `gonderen` ve `sifre` alanı hatadır.
- **Şifre hiçbir dosyada durmaz.** `KOSTUR_SMTP_SIFRE` ortam değişkeninden, yoksa macOS'te Anahtar Zinciri'ndeki, hizmeti `kostur-<sunucu>` ve hesabı
  `<kullanici>` olan kayıttan okunur. Kayıt sunucu adına bağlıdır; ayarlarda `sunucu` değişirse şifre başka yere gitmez.
- Satır başına bir ileti, ileti başına bir alıcı, düz metin, UTF-8. `validate` 18.3 ile aynıdır, ayrıca adres ASCII olmalıdır.
- Sunucunun reddettiği alıcı B04'tür. Başka her başarısızlık K503'tür. İleti teslim edilirken bağlantı koparsa ileti ulaşmış da olabilir,
  ulaşmamış da; geçmişe yazılmaz ve mesaj alıcıyı adıyla söyler.
