# Koştur Dil Spesifikasyonu

Sürüm: **0.1 (taslak)** · Tarih: 2026-12-31

Bu belge bağlayıcıdır. Parser, kontrol, motor ve testler buna göre yazılır. Başka bir belgeyle çelişirse
bu belge geçerlidir. Kod bir durumda bu belgeden ayrılmak zorunda kalırsa önce belge değiştirilir.

**Okuma anahtarı:** "Hata" görevi durdurur ve kodu vardır (`K...`). "Uyarı" (`U...`) ve "bildirim" (`B...`)
durdurmaz. "Uygulamaya bağlı" denen yerlerde seçim uygulayanındır.

İçindekiler: 1 Kaynak metin · 2 Satırlar ve bölümler · 3 Adlar, metinler, sabitler · 4 Gramer · 5 AST ·
6 Değerler ve tipler · 7 Tablo okuma · 8 Koşullar · 9 Hesaplar ve şablonlar · 10 Kontrol · 11 Fiiller ·
12 Çalıştırma ve etkiler · 13 E-posta · 14 Komutlar · 15 Tanı kodları · 16 Genişletme · 17 Uyum testleri

---

## 1. Kaynak metin

1. Dosya UTF-8'dir; baştaki BOM atlanır. Çözülemeyen dosya hatadır (K101).
2. Satır sonu LF ya da CRLF olabilir. Satır numarası 1'den başlar.
3. Metin önce Unicode NFC'ye çevrilir. Excel başlıkları, hücre metinleri ve dosya adları da
   karşılaştırmadan önce NFC'ye çevrilir. (macOS dosya adlarında `ö` iki karakter olabilir.)
4. "Boşluk", boşluk ve sekme karakteridir. Tırnak ve köşeli parantez dışında art arda boşluklar tek
   boşluk sayılır, satır sonundaki boşluk atılır.
5. Dil kelimelerinde büyük/küçük harf önemlidir: `Keep` geçerli, `keep` geçersizdir.

## 2. Satırlar ve bölümler

Her satır, sırayla ilk uyan türdendir:

| Tür | Tanımı |
|---|---|
| boş | yalnızca boşluk |
| yorum | boşluk olmayan ilk karakter `#` |
| ad | dosyadaki ilk boş olmayan, yorum olmayan satır |
| bölüm | satır başında bölüm kelimesi, ardından boşluk ya da satır sonu |
| seçenek | `Do` içinde, girintili ve `"` ile başlıyor |
| adım | `Do` içinde, girintili |
| diğer | hata K104 |

- Ad satırı bir bölüm kelimesiyle başlıyorsa görev adı eksiktir (K102).
- Bölüm kelimeleri: `When`, `Use`, `Do`, `Ask me`, `Problem`. Bu sırayla yazılırlar (K103).
  `Problem` dışındakiler en çok bir kez geçer (K103). `Do` zorunludur ve en az bir adım içerir (K105).
- `Do` satırında başka bir şey yazmaz. Diğer bölümlerin içeriği aynı satırdadır ve boş olamaz (K104).
- Girintinin miktarı önemsizdir; yalnızca var ya da yok olması önemlidir.
- Seçenek satırı yalnızca bir `Choose` adımına ya da onun başka bir seçeneğine bitişik gelebilir;
  aradaki boş satır ve yorumlar sayılmaz (K104).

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
- **Dosya adı**, `.xlsx` ya da `.csv` ile biter (büyük/küçük harf önemsiz). `.` içeren ama böyle
  bitmeyen ad K401'dir. Diğer adlar "verilen ad"dır ve `.` içeremez.
- Dosya yolu görev dosyasının klasörüne göredir. Alt klasör `/` ile yazılır. Mutlak yol ve `..` hatadır (K402).

### 3.3 Metin

```
metin = '"' { herhangi bir karakter, '"' hariç | '""' } '"'
```

- `""` tırnak, `\n` yeni satır, `\\` ters bölü demektir. Başka bir `\x` K108'dir.
- `Add` ve `Choose` içindeki metin **şablondur** (bölüm 9.2). Koşuldaki metin düz metindir; `{` özel değildir.

### 3.4 Sabitler

Tırnaksız bir değer sırayla denenir:

| Sıra | Biçim (tamamı uymalı) | Tip |
|---|---|---|
| 1 | `yes`, `evet`, `no`, `hayır` (katlanmış karşılaştırma, 6.3) | Mantık |
| 2 | `today` ya da `<n> days ago`, n ≥ 0 tam sayı | Tarih |
| 3 | `G.A.YYYY` ya da `YYYY-AA-GG`; gün ve ay ilk biçimde 1-2 hane | Tarih |
| 4 | `-?(0\|[1-9][0-9]*)(\.[0-9]+)?` | Sayı |
| 5 | `-?[0-9.]*,[0-9]+` ya da `-?[0-9]{1,3}(\.[0-9]{3}){2,}` | hata K109 (Türkçe sayı biçimi) |
| 6 | diğer | Metin |

- 3. biçime uyup takvimde olmayan tarih (`31.02.2026`) K110'dur.
- Tam üç ondalıklı sayı (`1.250`) kabul edilir ve 1,25 demektir; U03 uyarısı verilir.
- Sıfırla başlayan rakam dizisi (`001`) 4'e uymaz, metindir.
- Tırnaklı değer her zaman Metin'dir. Koşulda boş metin `""` hatadır, `is empty` önerilir (K111).
- Her sabit, yazıldığı ham metni de saklar (8.2'de gerekir).

## 4. Gramer

EBNF: `[ ]` isteğe bağlı, `{ }` sıfır ya da daha çok, `|` seçenek. Kelimeler arasında en az bir boşluk vardır.

```ebnf
gorev         = ad-satiri , [ when ] , [ use ] , do , [ askme ] , { problem } ;
when          = "When" , satir-sonuna-kadar ;
use           = "Use" , kaynak , { "," , kaynak } ;
kaynak        = "Email" | dosya ;
do            = "Do" , adim , { adim } ;
askme         = "Ask me" , "before" , etki , { "," , etki } ;
etki          = "Email" | "Save" ;
problem       = "Problem" , sutun , "is empty: skip and tell me" ;

adim          = open | call | match | keep | remove | add | choose
              | sort | total | count | show | save | email ;

open          = "Open" , tablo ;
call          = "Call" , "it" , verilen-ad ;
match         = "Match" , "with" , tablo , "by" , sutun ;
keep          = "Keep" , kosul ;
remove        = "Remove" , kosul ;
add           = "Add" , sutun , ":" , ( metin | hesap ) ;
choose        = "Choose" , sutun , { durum } , varsayilan ;
durum         = metin , "when" , kosul ;
varsayilan    = metin , "otherwise" ;
sort          = "Sort" , "by" , sutun , [ "," , "highest first" ] ;
total         = "Total" , sutun , "by" , sutunlar ;
count         = "Count" , "by" , sutunlar ;
show          = "Show" ;
save          = "Save" , "as" , dosya ;
email         = "Email" , sutun , "to" , sutun , [ "," , "once per" , sutun , [ aralik ] ] ;
aralik        = "every" , pozitif-tamsayi , "days" ;

kosul         = karsilastirma , { "or" , karsilastirma } ;
karsilastirma = sutun , ( "is empty" | "is not empty" | islec , sabit ) ;
islec         = "is" | "is not" | "over" | "under" | "before" | "after" | "contains" ;

hesap         = terim , { ( "+" | "-" ) , terim } ;
terim         = carpan , { ( "*" | "/" ) , carpan } ;
carpan        = sabit | sutun | "(" , hesap , ")" ;

tablo         = dosya | verilen-ad ;
sutunlar      = sutun , { "," , sutun } ;
```

### 4.1 Belirsizlikleri çözen kurallar

1. Adımın ilk kelimesi fiildir. Bilinmeyen fiil K201, ayrılmış kelime K202, kalıba uymayan satır K203'tür.
   K203 mesajı doğru kalıbı gösterir.
2. Ayırıcı kelimeler kapalı bölge dışında, **soldan ilk** geçtikleri yerde ve bütün kelime olarak aranır.
3. Koşul önce ` or ` ile bölünür. Her parçada soldan ilk işleç kelimesi
   (`is over under before after contains`) sütunu değerden ayırır.
4. `is` bulunduğunda kalan metin sırayla denenir: tam olarak `not empty`, tam olarak `empty`,
   `not <değer>`, `<değer>`. Yani `ad is empty shop`, "empty shop" değeriyle karşılaştırmadır.
5. Değer boşsa ya da tırnaklı metnin yanında başka bir şey varsa K203'tür. Tırnaksız değerde virgül varsa ve K109'a uymuyorsa K112'dir (tırnak önerilir).
6. Hesapta `(` ve `)` her yerde, `+ - * /` yalnızca iki yanı boşluksa işarettir. Aralarında kalan metnin
   tamamı bir işlenendir: 3.4'ün 1-5. sırasına uyarsa sabit, uymazsa sütundur. `[2026]` her zaman sütundur.
   Hesapta tırnaklı metin K203'tür.
7. Hesapta tek başına eksi yoktur; `-5` sabittir, `-Tutar` yerine `0 - Tutar` yazılır.

## 5. AST

Parser yalnızca metinden bu ağacı üretir; dosya açmaz, sütunun varlığına bakmaz.
Her düğüm kaynak satır numarasını (`satir`) taşır.

```
Gorev(ad, zaman: metin?, kaynaklar: [Kaynak], adimlar: [Adim], onaylar: {Email, Save}, sorunlar: [Sorun])
Kaynak(tur: dosya | email, ad)
Sorun(sutun)

Open(kaynak: Tablo)             Call(ad)
Match(kaynak: Tablo, anahtar)   Keep(kosul)            Remove(kosul)
Add(ad, ifade: Ifade)           Choose(ad, durumlar: [(Sablon, Kosul)], varsayilan: Sablon)
Sort(sutun, azalan: bool)       Total(sutun, gruplar)  Count(gruplar)
Show()                          Save(dosya)
Email(metin, adres, anahtar: sutun?, gun: tamsayı?)

Tablo(tur: dosya | ad, ad)
Kosul(secenekler: [Karsilastirma])                       en az bir
Karsilastirma(sutun, islec, sabit?)
Ifade = Sablon(parcalar: [metin | Alan(sutun)]) | Islem(isaret, sol, sag) | Alan(sutun) | Sabit(tip, deger, ham)
```

Sol birleşme: `a - b - c` = `(a - b) - c`. Parantez AST'de ayrı düğüm değildir.

Parser hatada durmaz: hatalı satırı atlar, sonrakiyle sürer. Bir satır için en çok bir yazım hatası verilir.
Atlanan adımın yerine `Hatali(satir)` düğümü konur.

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

Sütun tipi, boş olmayan hücrelerinin tipidir. Hepsi boşsa `boş`, birden çok tip varsa `karışık`.
`bilinmiyor`, yalnızca hatadan sonra kontrolün kullandığı tiptir (10.3).

**Kod sütunu kuralı:** Bir sütunda yalnızca Sayı ve rakam dizisi metinler (`001` gibi, 7.3) varsa ve en az
bir rakam dizisi bulunuyorsa sütunun tamamı Metin olur; Sayı hücreleri ham yazımlarına döner
(sayı hücresinde kanonik metin, 6.4). Böylece `001, 002, 123` karışık değil, Metin'dir.

### 6.3 Katlama

`katla(s)`: `İ`, `I`, `ı` harflerini `i` yapar, sonra küçük harfe çevirir. `is`, `is not` ve `contains`
Metin karşılaştırırken iki yanı da katlar. Gruplama, `Match` ve `once per` katlamaz.

### 6.4 Gösterim

| Tip | Ekranda, şablonda ve `contains` içinde | Kanonik metin (anahtar ve CSV) |
|---|---|---|
| Sayı | binlik nokta, ondalık virgül, 2 hane (yarım yukarı); tam sayıysa ondalıksız: `12.500,50`, `700` | tam hassasiyet, binliksiz, ondalık virgül: `12500,5` |
| Tarih | `31.12.2026` | aynı |
| Mantık | `evet`, `hayır` | aynı |
| Metin | kendisi | aynı |
| Boş | boş metin | boş metin |

"Tam sayı" denetimi yuvarlamadan sonra yapılır: 4,999 `5` görünür. `-0` yerine `0` yazılır.

## 7. Tablo okuma

### 7.1 Dosya

- **XLSX:** ilk sayfa. Gizli satır ve sütunlar da okunur. Birleştirilmiş hücrede değer sol üsttedir, diğerleri Boş'tur.
- **CSV:** ayırıcı `;`, tırnaklama RFC 4180. Kodlama UTF-8 (BOM olabilir); çözülemezse Windows-1254.
- Dosya yoksa K403, açılamıyor ya da bozuksa K404.
- Hesaplanmış değeri saklanmamış formül hücresi K407, hata hücresi (`#N/A`, `#REF!` ...) K408'dir.
  Sessizce Boş sayılmazlar. Bu iki hata, kullanılmayan sütunda da verilir.

### 7.2 Başlık

1. Tamamen boş satırlar atılır. Satır kalmazsa K405.
2. Kalan ilk 10 satırdan, dolu hücrelerinin hepsi ham olarak metin olanlar adaydır. En çok dolu hücresi
   olan aday başlıktır; eşitlikte üstteki. Aday yoksa K405.
3. Başlıktan önceki satırlar atılır, sonrakiler veridir. Veri satırı olmaması hata değildir.
4. Başlık metni NFC'ye çevrilir, içindeki satır sonu ve art arda boşluklar tek boşluk olur, baş ve son boşluk atılır.
5. Aynı başlık iki kez geçerse K406. Başlığı boş olan sütun okunmaz; verisi varsa B07 bildirilir.
6. Başlığında `]`, `{` ya da `}` bulunan sütuna görevden erişilemez.

### 7.3 Hücre dönüşümü

- Mantık hücresi Mantık'tır. Tarih hücresi Tarih'tir, saat kısmı atılır. Yalnızca saat içeren hücre `SS:DD` metnidir.
- Sayı hücresi 15 anlamlı basamağa yuvarlanıp Sayı olur (Excel'in gösterdiği hassasiyet).
- Metin hücresi ve her CSV hücresi: NFC, baş ve son boşluk atılır, sonra sırayla denenir:

| Sıra | Biçim (tamamı uymalı) | Sonuç |
|---|---|---|
| 1 | boş | Boş |
| 2 | `yes`, `evet`, `no`, `hayır` (katlanmış) | Mantık |
| 3 | geçerli `G.A.YYYY` ya da `YYYY-AA-GG` | Tarih |
| 4 | `0[0-9]+` ya da 15'ten çok rakam | Metin (rakam dizisi) |
| 5 | `-?[1-9][0-9]{0,2}(\.[0-9]{3})+(,[0-9]+)?` | Sayı; nokta binlik, virgül ondalık |
| 6 | `-?[0-9]+(,[0-9]+)?` | Sayı; virgül ondalık |
| 7 | `-?[0-9]+\.[0-9]+` | Sayı; nokta ondalık |
| 8 | diğer | Metin |

Sonuç: `1.250` bin iki yüz elli, `0.250` ve `1.25` ondalıktır. Görev dosyasındaki sabitlerin kuralı
farklıdır (3.4): orada nokta her zaman ondalıktır.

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

- Boş hücre `is empty` ve `is not <sabit>` dışında her koşulda yanlıştır.
- `boş` tipli sütun her işleçle kullanılabilir; tip hatası vermez.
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
| `boş` | herhangi | herhangi | `boş` |

- Başka her birleşim K305, karışık sütun K304'tür.
- İşlenenlerden biri Boş ise sonuç Boş'tur; bu, sıfıra bölmeden önce gelir.
- Sıfıra bölme K501'dir ve kaynak satırı söyler.
- Tek bir sütun ya da sabit de hesaptır: `Add kopya: Tutar`.

### 9.2 Şablon

- `{Ad}` o satırdaki değerin gösterimiyle (6.4) değişir. Adın başındaki ve sonundaki boşluk atılır; `{[Ad]}` da geçerlidir.
- `{{` ve `}}` süslü parantezin kendisidir. Kapanmayan ya da boş `{` ve tek başına `}` K108'dir.
- Alanlardan biri Boş ise sonuç Boş'tur. Sonucun tipi Metin'dir.

## 10. Kontrol

### 10.1 Sıra

1. Parse. 2. Bölüm ve izin kuralları. 3. Kaynak dosyaları okuma. 4. Adım adım şema.

Bütün aşamalar çalışır ve bulunanların hepsi satır, sonra kod sırasıyla listelenir. En az bir hata varsa
`dene`, `debug` ve `calistir` başlamaz. Kontrol yalnızca okur.

### 10.2 Bölüm ve izin kuralları

| Kural | Kod |
|---|---|
| İlk adım `Open` olmalı | K204 |
| Kullanılan her dosya `Use` içinde olmalı | K310 |
| `Email` adımı varsa `Use` içinde `Email` olmalı | K310 |
| `Email` adımı varsa `Ask me before Email` olmalı | K311 |
| `Save` hedefi, görevin `Open` ya da `Match` ile okuduğu bir dosya olamaz (sıradan bağımsız) | K312 |
| Aynı hedefe iki `Save` olamaz; `giden.csv` hedef olamaz | K313 |
| `Problem` var ama `Email` yok | K203 |
| `Use` içindeki kaynak hiç kullanılmıyor | U01 |
| `When` ve `Email` var, `once per` yok | U02 |

Dosyalar, sembolik bağları çözülmüş mutlak yola göre karşılaştırılır. Büyük/küçük harf ayırmayan dosya
sisteminde `Rapor.xlsx` ile `rapor.xlsx` aynı dosyadır.

### 10.3 Şema

Şema, sıralı (sütun, tip) listesidir. Her fiil, giriş şemasını denetler ve çıkış şemasını verir (bölüm 11).

- Olmayan sütun K301'dir. Mesaj benzer bir ad (varsa) önerir ve var olan sütunları sayar. Başlık bulunuyor ama
  parantez gerektiriyorsa (`Tutar (TL)`) parantezli yazılışı önerilir.
- `Hatali` düğümünden ya da şeması bulunamayan bir adımdan sonra şema `bilinmiyor` olur. Bu durumda sütun ve
  tip hatası verilmez. Şeması bilinen bir `Open` ile normale döner.
- `Add` ya da `Choose` içindeki ifade hatalıysa sütun yine eklenir, tipi `bilinmiyor` olur.
- `bilinmiyor` tipli sütun her yerde kabul edilir.
- Tipler süzmeden sonra yeniden hesaplanmaz: `karışık` sütun, `Keep` ile düzelse bile karışıktır.

## 11. Fiiller

Gösterim: `S` giriş şeması, `T` giriş tablosu.

### 11.1 Open

- **Kontrol:** verilen ad daha önceki bir `Call` ile tanımlı olmalı (K302). Dosya için bölüm 7.
- **Şema:** kaynağın şeması. **Sonuç:** kaynağın tablosu; `T` bırakılır.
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

- **Kontrol:** toplanan sütun Sayı ya da `boş` (K303, K304). Toplanan sütun gruplarda olamaz, gruplar tekrar edemez (K308).
- **Şema:** gruplar yazılış sırasıyla + (toplanan sütun, Sayı).
- **Sonuç:** her farklı grup değeri için bir satır, ilk görülme sırasıyla. Boş hücre toplama katılmaz; hepsi Boş ise toplam 0'dır.
- Grup eşitliği tip ve değer olarak birebirdir. Boş kendi grubunu oluşturur.

### 11.9 Count

- **Kontrol:** gruplar var ve tekrar etmiyor; aralarında `count` yok (K308). **Şema:** gruplar + (`count`, Sayı). **Sonuç:** gruptaki satır sayısı.

### 11.10 Show

- **Şema ve sonuç:** `S`, `T`. Tabloyu ekrana yazar. Etki sayılmaz, onay istemez. Gösterilen satır sınırı uygulamaya bağlıdır, ama gizlenen satır sayısı yazılır.

### 11.11 Save

- **Kontrol:** 10.2. **Şema ve sonuç:** `S`, `T`. **Etki:** `T`'nin o anki hâlini yazma (12.3).

### 11.12 Email

- **Kontrol:** metin ve adres sütunları Metin ya da `boş` olmalı (K303, K304). Anahtar ve her `Problem` sütunu `S`'de olmalı (K301). `every` sayısı en az 1 (K203).
- **Şema:** `S`. **Sonuç:** 13. bölümdeki elemelerden kalan satırlar. **Etki:** e-posta (bölüm 13).

## 12. Çalıştırma ve etkiler

### 12.1 İki aşama

1. **Hesap:** Bütün adımlar bellekte, sırayla yürütülür. `Save` ve `Email` kuyruğa etki ekler.
   Hata olursa kuyruk atılır; hiçbir şey yazılmaz.
2. **Etki:** Yalnızca `calistir` komutunda, kuyruk sırasıyla uygulanır.

`dene` ve `debug` etkileri gösterir ama uygulamaz; gönderim geçmişini okur, değiştirmez.

### 12.2 Onay

- Etki uygulanmadan hemen önce, etkinin türü ve kayıt sayısıyla sorulur. Yalnızca `e` ya da `evet` onaydır.
- `Email` her zaman sorar. `Save`, `Ask me` içinde yazıyorsa ya da hedef dosya zaten varsa sorar.
- Uçbirim yoksa cevap hayırdır. Reddedilen etki atlanır ve B06 bildirilir; sonraki etkiler sürer.
- Kaydı kalmayan `Email` sorulmaz.

### 12.3 Save

- Önce aynı klasörde geçici dosyaya yazılır, sonra adı değiştirilir. Yarım dosya kalmaz.
- **XLSX:** tek sayfa, ilk satır başlık. Sayı sayı, Tarih tarih (`GG.AA.YYYY` biçimiyle), Mantık `evet`/`hayır` metni,
  Boş boş hücre. Metin her zaman metin hücresidir; `=` ile başlasa bile formül olmaz.
- **CSV:** UTF-8 (BOM'lu), `;`, CRLF, kanonik metin (6.4).
- Yazma başarısızsa (dosya Excel'de açık olabilir) K503; kalan etkiler uygulanmaz ve tamamlananlar listelenir.

## 13. E-posta

`Email` adımı satırları şu sırayla eler:

1. Her `Problem` sütunu için, o sütunu Boş olan satır atlanır (B01).
2. Metni Boş olan satır atlanır (B01).
3. Adresi Boş satır kaldıysa K504.
4. Adres geçersizse satır atlanır (B04). Geçerli adres: tam bir `@`, iki yanı dolu; boşluk, virgül, noktalı virgül ve denetim karakteri yok.
5. `once per` varsa: anahtarı Boş olan satır atlanır (B01). Kalanlarda aynı anahtar iki kez varsa K505.
6. `once per` varsa: geçmişte bulunan satır atlanır, toplu olarak B05 bildirilir. `every n days` varsa yalnızca
   son gönderimden bu yana `n` günden az geçmişse atlanır.

Kalan her satır bir e-postadır: alıcı adres, konu görevin adı, gövde metin sütunu.

**Gönderim (0.1):** görev klasöründeki `giden.csv` dosyasının sonuna `tarih;adres;konu;metin` eklenir. Dosya yeniyse başlık satırı yazılır.

**Geçmiş:** görev klasöründe `.kostur/gonderilen.json`. Kayıt anahtarı (görev adı, metin sütunu, `once per` sütunu, anahtarın
kanonik metni), değeri son gönderim tarihidir. Her gönderimden hemen sonra yazılır. Dosya bozuksa K506 ile durulur; boş sayılmaz,
çünkü herkese yeniden e-posta giderdi. Görev adı değişirse geçmiş sıfırdan başlar.

## 14. Komutlar

| Komut | Davranış |
|---|---|
| `kostur kontrol <görev>` | bölüm 10; sorun yoksa bunu söyler |
| `kostur acikla <görev>` | yalnızca parse eder, her adımı bir Türkçe cümleyle yazar; Excel gerekmez |
| `kostur dene <görev>` | kontrol + hesap; her adımın satır sayısı, etkiler, bildirimler |
| `kostur debug <görev> [--izle <değer>]` | `dene` gibi; her adımdan sonra tabloyu ve elenen satır sayısını gösterip bekler |
| `kostur calistir <görev>` | kontrol + hesap + etki |
| `kostur sutunlar <dosya>` | satır sayısı, sütunlar, tipler, boş hücre sayısı |

- `--izle <değer>`: herhangi bir hücresinin gösterimi değere (katlanmış) eşit olan kaynak satırları izler; her adımda durduğunu,
  elendiğini ya da bir gruba katıldığını söyler. Değer hiç bulunmazsa bunu yazar.
- `debug`, uçbirim yoksa beklemeden bütün adımları yazar.
- Çıkış kodu: 0 başarı (uyarı, bildirim ve reddedilen onay dahil), 1 görev hatası, 2 yanlış komut kullanımı.
- Sonuçlar standart çıktıya, hatalar standart hataya yazılır.

## 15. Tanı kodları

Biçim: `Satır <n>: <mesaj> [<kod>]`. Hangi durumda hangi kodun verildiği bağlayıcıdır; mesajın kelimeleri değişebilir,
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
| K112 | virgüllü değer tırnak istiyor |
| **2xx** | **Adım kalıbı** |
| K201 | bilinmeyen fiil |
| K202 | ayrılmış kelime, henüz desteklenmiyor |
| K203 | kalıba uymuyor |
| K204 | ilk adım `Open` değil |
| K205 | `Choose` için `otherwise` eksik, yanlış yerde ya da tekrar ediyor |
| **3xx** | **Anlam, izin ve onay** |
| K301 | sütun yok |
| K302 | verilen ad tanımlı değil |
| K303 | tip uyuşmuyor |
| K304 | karışık tipli sütun |
| K305 | bu tiplerle hesap yapılamaz |
| K306 | verilen ad ikinci kez kullanılıyor |
| K307 | sütun zaten var |
| K308 | grup listesi geçersiz |
| K310 | `Use` içinde izin yok |
| K311 | `Ask me before Email` eksik |
| K312 | `Save` kaynak dosyaya yazıyor |
| K313 | `Save` hedefi tekrar ediyor ya da ayrılmış |
| **4xx** | **Dosya** |
| K401 | desteklenmeyen dosya türü |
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
| K503 | dosya yazılamadı |
| K504 | adres boş, `Problem` satırı yok |
| K505 | `once per` anahtarı aynı çalışmada tekrar ediyor; `Total` önerilir |
| K506 | gönderim geçmişi okunamadı |
| **Uyarı** | |
| U01 | `Use` içinde kullanılmayan kaynak |
| U02 | zamanlanmış e-postada `once per` yok |
| U03 | üç ondalıklı sayı binlik sanılmış olabilir |
| **Bildirim** | |
| B01 | boş değer yüzünden satır atlandı |
| B02 | `Match` karşılığı bulunamadı |
| B03 | `Match` ortak sütunu getirmedi |
| B04 | geçersiz adres, satır atlandı |
| B05 | daha önce gönderilmiş, atlandı |
| B06 | onay verilmedi, etki uygulanmadı |
| B07 | başlıksız sütun okunmadı |

## 16. Genişletme

- Yeni fiil bir kayıtla eklenir: ad, parse, kontrol, çalıştır, açıkla ve gerektirdiği izin ile onay. Çekirdek fiil adlarını sabit olarak bilmez;
  10.2'deki izin ve onay kuralları fiilin bildirimine dayanır.
- Fiil adı, büyük harfle başlayan tek ASCII kelimedir; var olan bir fiil, bölüm ya da ayrılmış kelime olamaz.
- Fiil dosyaya ya da ağa doğrudan yazamaz; yalnızca kuyruğa etki ekler.
- Ayrılmış kelimeler: `Import`, `Library`, `Recipe`, `Needs`, `Apply`. Adım ya da bölüm başında K202'dir. Anlamları 0.2'de tanımlanacaktır.
- 0.1'de geçerli bir görev, 0.x sürümlerinde aynı anlamla geçerli kalır.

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

`today` = 31.12.2026. `ornekler/` içindeki iki Excel dosyası kullanılır.

| Durum | Beklenen |
|---|---|
| `tahsilat.task`, `dene` | satır sayıları 7, 6, 5, 5, 5, 5, 5, 5, 5, 5, 3, 3, 5, 3, 3, 3, 2; iki taslak: demir@example.com 12.500,50 TL, ayse@example.com 4.800 TL; B02 M5; bir B01 |
| aynı görev, `dene` | klasörde hiçbir dosya oluşmaz ya da değişmez |
| aynı görev iki kez `calistir`, onaylı | ikincide e-posta yok, B05 2 kayıt |
| 7 gün sonra yeniden | iki e-posta |
| `Save as faturalar.xlsx` | K312, dosya değişmez |
| üç ayrı satırda yazım, sütun ve tip hatası | üçü birden listelenir |
| son satırda yazım hatası | hiçbir adım yürütülmez |
| önce `Save`, sonra sıfıra bölme | K501, dosya yazılmaz |
| `once per Müşteri`, aynı müşteri iki satırda | K505, e-posta yok |
| şehri Boş satır, `Keep şehir is not Aydın` | satır kalır |
| `001, 002, 123` sütunu, `Keep Kod is 123` | bir satır |
| `=1+1` metni, `Save` xlsx | hücre metindir |
| `Total` sonrası düşen sütunu kullanmak | K301 |
| `Apply x` | K202 |
| çekirdeğe dokunmadan kaydedilen deneme fiili | görevde çalışır |
