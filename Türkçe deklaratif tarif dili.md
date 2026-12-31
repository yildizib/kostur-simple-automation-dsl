# Türkçe deklaratif tarif dili

- **Agent:** Claude Code
- **Model:** Opus 5.6

## You

```text
konuşma diline yakıın imperative değil declerative bir dil olmasını istiyorum. 
kodlar sanki konuşma dilinde gibi okunsun 🙂  basit anlaşılır...
hazır fonksiyonlar ile kolayca işleri halletmek. fonksiyonel dillerdeki gibi. foreach yerine map 🙂 
programlama bilmeyen ama kendileri hergün yaptıkları bazı işleri otomatize etmek isteyen bireyler. 
okuyunca az da olsa fikri olacak 🙂 AI deskteli çoğu zaman kullanacaklar. 
Derlenirse harika olur. ama önerilere açığım. 
memory kontrol vs anlamamaları lazım dil bunu kendi halletmeli.

Bu tanım tasarıma yön verecek kadar net. Tek bir itirazım var: tam konuşma dili hedeflemeyin. AppleScript gibi dillerin gösterdiği sorun şu: okuması kolay, yazması zor, çünkü hangi cümlenin geçerli olduğu tahmin edilemiyor. Bence doğru hedef az sayıda sabit cümle kalıbı: AI yazar, insan okuyup onaylar.

Nasıl okunabilir? (taslak)
görev: Geciken faturaları hatırlat

al      faturalar  = "faturalar.xlsx" dosyasındaki satırlar
seç     gecikenler = faturalar içinden  son_ödeme < bugün  ve  ödendi = hayır
dönüştür mesajlar  = gecikenler her biri için  "Sayın {müşteri}, {tutar} ödemeniz gecikti."
göster  mesajlar
onayla sonra gönder mesajlar e-posta ile
Döngü yok: seç, dönüştür, topla, sırala var (filter, map, reduce, sort).
Değerler değişmiyor, her satır yeni bir sonuç üretiyor.
Bellek, tip bildirimi ve pointer görünmüyor. Tipleri derleyici çıkarıyor.
Suffix'lerden (-den, -leri) anlam çıkarılmıyor. Türkçe ekleri ayrıştırmak başlı başına bir proje olur.
İlkeler (öncelik sırasıyla)
Okunabilir: programlama bilmeyen ne yapacağını anlasın.
Güvenli: silme ve gönderme işlemleri önce önizlensin, onaysız çalışmasın.
Kolay: sık işler hazır fonksiyonla tek satırda yapılsın.

Hız şimdilik ilk üçte yok, çünkü bu işlerde zamanın çoğu dosya ve ağ beklemekle geçer.

Derleme önerim
Yol	Artısı	Eksisi
Java koduna çevir (önerim)	GC hazır, Excel ve e-posta kütüphaneleri hazır, GraalVM ile native binary	native derleme yavaş, bazı kütüphaneler ek ayar ister
LLVM	tam kontrol, çok öğretici	GC, string, dosya, e-posta için runtime'ı siz kurarsınız
Yorumlayıcı	en hızlı başlangıç	tek dosya binary vermez

LLVM öğrenme hedefiniz için ikinci bir arka uç olarak sonra eklenebilir. Ön uç (parser ve kontroller) aynı kalır.

Büyük resim
İstek (konuşarak) ─▶ AI ─▶ görev dosyası ─▶ derleyici kontrolü
                              ▲                    │
                              └── hata mesajı ◀────┤
                                                   ▼
                              kullanıcı önizleme ve onay ─▶ çalıştır

Bu yüzden hata mesajları hem insana hem AI'a anlaşılır olmalı.

Karar vermeniz gereken üç şey
Anahtar kelimeler Türkçe mi, İngilizce mi? Önerim: önce tek dil, Türkçe.
İlk üç gerçek iş ne? Örneğin Excel raporu, dosya düzenleme, e-posta hatırlatma. Dili bunlar şekillendirecek.
Nerede çalışacak? Windows, macOS ya da ikisi.

Özellikle 2. soruda tanıdığınız birinin her gün elle yaptığı gerçek bir işi anlatırsanız, örnekleri onun üzerinden yazalım. Kararlar netleşince bunları tek bir tasarım belgesinde toplayabilirim.

dönüştür mesajlar  = gecikenler her biri için  "Sayın {müşteri}, {tutar} ödemeniz gecikti." -> bu da olsun ama 
haskell de olsa bunu çok daha kısa bir fonksiyonla yapardık dimi

Evet, Haskell'de map ile tek ifade olur:

haskell
mesajlar = map (\f -> "Sayın " ++ f.musteri ++ ", " ++ show f.tutar ++ " ödemeniz gecikti.") gecikenler

(f.musteri yazımı için OverloadedRecordDot gerekir.)

Fikir aynı ama Haskell'i kısaltan şey, hedef kullanıcınızın anlamayacağı \f ->, ++ ve show. Bizim dilde bunlar olmadan daha da kısa yazılabilir:

mesajlar = gecikenler → "Sayın {müşteri}, {tutar} ödemeniz gecikti."

"Gecikenlerin her biri şu metne dönüşür" demek; yani map. Döngü değişkeni yok, {müşteri} o anki satırdan geliyor, sayıyı metne çevirmek de otomatik.

→ klavyede olmadığı için -> de kabul edilir. Sembol istemeyen için sözlü hali de kalabilir:

mesajlar = her geciken için "Sayın {müşteri}, {tutar} ödemeniz gecikti."

Ben ikisinden yalnızca birini seçerdim. Aynı işin iki yazımı, yeni başlayanın kafasını karıştırır. Hedef kitleniz için sözlü halini öneririm.

Zincir de aynı mantıkla kurulabilir:

faturalar -> seç gecikmiş -> her biri "Sayın {müşteri}..." -> gönder

Bunda gönder yine önce önizleme gösterip onay ister.

fold ?

fold (reduce), bir listeyi tek bir sonuca indirir: bir başlangıç değeri alır ve her elemanı sırayla ona ekler.

tutarlar: [100, 250, 50]

0 ──+100──▶ 100 ──+250──▶ 350 ──+50──▶ 400

Haskell'de:

haskell
toplam = foldl' (+) 0 tutarlar     -- import Data.List (foldl')

Bizim dilde fold görünmesin derim. map "her biri şuna dönüşsün" diye kolay anlatılır. fold'da ise "biriken değer" kavramı var ve programlama bilmeyen biri orada takılır. Bunun yerine en sık kullanımları hazır kelimeler olsun:

toplam   = gecikenler içinde tutar toplamı
adet     = gecikenler sayısı
en_büyük = gecikenler içinde en yüksek tutar
liste    = gecikenler içinde müşteri, virgülle birleştir

Günlük otomasyonda ihtiyaçların çoğu toplamak, saymak, en büyüğü ya da küçüğü bulmak ve birleştirmektir. Bir de gruplama önemli, çünkü Excel kullananlar bunu "özet tablo"dan bilir:

özet = faturalar, müşteriye göre grupla, tutar toplamı

Derleyicinin içinde bunların hepsi tek bir fold ile gerçeklenebilir. Kullanıcı görmez, siz de kodu bir kez yazarsınız.

Genel fold gerçekten gerekirse sonra "ileri" bir özellik olarak eklenir. v0.1'e koymazdım: eklemek kolaydır, kullanıcılar yazmaya başladıktan sonra kaldırmak zordur.

dizi içinde tek tek ilgili fonksiyonu uygula ve sonuç diziyi getir ne idi haskell de

map. Verdiğiniz fonksiyonu listedeki her elemana uygular ve sonuçlardan yeni bir liste döndürür:

haskell
map (*2) [1, 2, 3]      -- [2,4,6]

Aynı işi list comprehension ile de yazabilirsiniz:

haskell
[x * 2 | x <- [1, 2, 3]]

Bizim dildeki "her biri için" ifadesi bunun karşılığı. fold'dan farkı: map listeden yine liste, fold ise listeden tek bir sonuç üretir.

bunu daha da anlaşılır kendi dimizde nasıl uygularız

Hedef kitleniz map'i aslında biliyor: Excel'de formülü yazıp aşağı çekmek. Dili bu benzetmenin üzerine kurardım, map kelimesi hiç görünmesin.

gecikenler                      mesajlar
Ayşe   | 500   ──her biri──▶   "Sayın Ayşe, 500 TL..."
Mehmet | 300   ──her biri──▶   "Sayın Mehmet, 300 TL..."
Tek kalıp: liste, her biri için sonuç
mesajlar = gecikenler, her biri için "Sayın {müşteri}, {tutar} ödemeniz gecikti."
kdvler   = faturalar, her biri için tutar * 0.20
isimler  = müşteriler, her biri için büyük_harf(ad)
ikikatı  = sayılar, her biri için değer * 2
Satırın sütunları (müşteri, tutar) doğrudan adıyla yazılır.
Liste sütunsuzsa, yani düz sayı ya da metinse, elemanın adı hep değer olur.
Orijinal liste değişmez, yeni bir liste oluşur.
Tabloya sütun eklemek için ikinci kalıp

Kullanıcı çoğu zaman yeni liste değil, aynı tabloya bir sütun ister:

faturalar2 = faturalar, sütun ekle kdv = tutar * 0.20

Bu da içeride map, ama diğer sütunlar korunur.

Önceki önerimde bir düzeltme

her geciken için yazmıştım. Bu, derleyicinin "gecikenler" ile "geciken" arasındaki ilişkiyi bilmesini gerektirir; oysa ekleri ayrıştırmayacağız demiştik. her biri için sabit olduğundan bu sorun kalkıyor. Aynı nedenle müşteriye göre grupla yerine grupla: müşteri daha doğru olur.

Derleyicide karşılığı
gecikenler, her biri için İFADE   →   map (\satır -> İFADE) gecikenler

Parser her biri için kalıbını görünce sağdaki ifadeyi gizli bir fonksiyona çevirir. İfadedeki isimleri önce satırın sütunlarında, sonra dışarıdaki değişkenlerde arar. İsim ikisinde de varsa sessizce seçmek yerine hata vermesini öneririm.

Sizin kararınız: 200 satırdan birinde müşteri boşsa ne olsun? Önerim, işi durdurup "17. satırda müşteri boş" demesi ve o satırı atlamayı teklif etmesi. "Sayın , 500 TL..." diye bir e-posta gitmesinden iyidir. Size uyar mı?

bunu TR kurmak dil yapısıyla nedeniyle zor ama ingilizce olarak kurgulasak. istediğim aynı 🙂

Olur, bence daha doğru karar. İngilizcede kelimeler ek almadığı için sabit kalıplar hem doğal okunuyor hem de kolay ayrıştırılıyor. "Önce Türkçe" önerimi geri alıyorum.

Aynı görev, İngilizce
task "Remind late invoices"

invoices      = rows from "faturalar.xlsx"
late_invoices = invoices where due_date < today and paid is no
messages      = from late_invoices make "Sayın {customer}, {amount} ödemeniz gecikti."

show messages

map için kalıp: from LİSTE make SONUÇ. "Geciken faturalardan şunu üret" diye okunuyor. Döngü, x değişkeni ya da \f -> yok.

Bütün çekirdek
İş	Bizim dil	Haskell karşılığı
Süz	invoices where amount > 1000	filter
Dönüştür	from invoices make amount * 0.20	map
Sütun ekle	invoices with vat = amount * 0.20	map + kayıt
Topla	sum of amount in invoices	sum / fold
Say	count of invoices	length
Grupla	sum of amount in invoices by customer	Map.fromListWith (+)
Sırala	invoices sorted by amount, highest first	sortOn
E-posta gönderme

İlk taslağımda bir eksik vardı: gönder mesajlar kime gideceğini söylemiyordu. Şöyle olmalı:

send email for each late_invoices
  to      email
  subject "Ödeme hatırlatması"
  body    "Sayın {customer}, {amount} ödemeniz gecikti."

send yine önce önizleme gösterir, onay almadan göndermez.

İngilizce bilmeyen kullanıcı ne olacak?
Ezberlenecek kelime az: where, make, with, sum, by gibi 15-20 kelime.
Metinler ve sütun adları Türkçe olabilir: müşteri, tutar sorunsuz çalışır.
Açıklama Türkçe olabilir: Kalıplar sabit olduğu için araç her satırı AI'a gerek kalmadan Türkçe anlatabilir:
late_invoices = invoices where due_date < today
└─ "Son ödeme tarihi bugünden önce olan faturaları seç"

Hata mesajları da Türkçe verilebilir. Yani kod İngilizce, etrafındaki her şey kullanıcının dilinde olur.

Uygunsa sıradaki adım, bu yedi kalıbın gramerini yazıp örnek bir CSV üzerinde çalışan küçük bir prototip yapmak. Başlayayım mı?

dili sıfırdan düşün. daha basit herkes okuyunca anlayabiilecek bir yapı

Sıfırdan bakınca önceki taslağın hâlâ programcı işi olduğunu görüyorum: =, değişken adları, from ... make .... Oysa herkesin zaten okuyabildiği bir "program" biçimi var: yemek tarifi. Bir malzeme, sırayla kısa adımlar, sonunda bir sonuç.

Yeni hali
Remind late customers

Open   faturalar.xlsx
Keep   due date before today
Keep   paid is no
Add    message: "Sayın {customer}, {amount} ödemeniz gecikti."
Show
Email  message to email

Tek kural: her satır bir fiille başlar ve bir önceki satırın sonucuyla çalışır.

faturalar.xlsx      200 satır
   │ Keep due date before today
   ▼                 35 satır
   │ Keep paid is no
   ▼                 12 satır
   │ Add message
   ▼                 12 satır + yeni sütun
   │ Email
   ▼                 önizleme → onay → gönder

Değişken, =, döngü ve fonksiyon yok. map da kayboldu: Add zaten her satıra uygulanıyor, Excel'de sütun eklemek gibi.

Bütün dil: 10 fiil
Fiil	Örnek	Arka planda
Open	Open faturalar.xlsx	oku
Keep	Keep amount over 1000	filter
Remove	Remove city is empty	ters filter
Add	Add vat: amount * 0.20	map
Sort	Sort by amount, highest first	sortBy
Total	Total amount by customer	fold + grupla
Count	Count by city	fold + grupla
Show	Show	ekranda göster
Save	Save as rapor.xlsx	yeni dosya
Email	Email message to email	önizle, onayla, gönder

İkinci bir örnek, aylık rapor:

Monthly sales report

Open   satislar.xlsx
Keep   date in last month
Total  amount by customer
Sort   by amount, highest first
Save   as rapor.xlsx
Neden daha iyi?
Hata yeri belli: Her satırdan sonra tablo gösterilebilir. Kullanıcı "35 satır kalmalıydı, 3 kalmış" diye yanlış adımı kendisi bulur.
AI için güvenli: 10 fiil dışında bir şey yazamaz, derleyici reddeder.
Declarative kalıyor: Adımlar sıralı, ama nasıl yapılacağını değil ne istendiğini söylüyor. Veri de yerinde değişmiyor.
Bedeli
Tek akış var. İki dosyayı birleştirmek için 11. bir fiil gerekecek: Match with musteriler.xlsx by customer.
Karmaşık mantık yazılamaz. Bence bu bilinçli bir sınır olmalı. Dil her şeyi yapmaya çalışırsa sadeliğini kaybeder.
Boşluklu sütun adları (due date) parser'ı biraz zorlaştırır. Çözümü, dosyanın başlıklarını önceden okuyup adları oradan tanımak.

Küçük bir test önerim: İlk örneği, hiçbir açıklama yapmadan programlama bilmeyen birine okutup "bu ne yapıyor?" diye sorun. Takıldığı kelimeyi değiştiririz.

Bu yön içinize sinerse, 10 fiilden Email dışındakileri gerçek bir dosya üzerinde çalıştıran küçük bir prototip yazabilirim.

Dili günlük işlerini hızlı ve otomatize etmek isteyen kişi ve çalışanlar olarak düşün. AI destekli ilerleyecekler. Tekrar düşün .

Bu açıdan bakınca sorun değişiyor: kodu AI yazacaksa dilin asıl işi yazmayı kolaylaştırmak değil, kişinin AI'ın ne yapacağını okuyup güvenle onaylaması. Yani dil, çalışan ile AI arasında kısa bir iş anlaşması.

Kişi anlatır ─▶ AI yazar ─▶ kişi okur, dener ─▶ onaylar ─▶ kendi kendine çalışır
     ▲                                                              │
     └──────────────── "şunu da ekle" / bir sorun çıktı ◀───────────┘

Tarif fikri kalıyor, ama önceki taslakta dört şey eksikti: ne zaman çalışacağı, neye erişeceği, nerede soracağı ve sorun çıkınca ne yapacağı.

Yeni yapı
Late invoice reminders

When     every weekday at 09:00
Use      faturalar.xlsx, Outlook

Do
  Open   faturalar.xlsx
  Keep   due date before today
  Keep   paid is no
  Add    message: "Sayın {customer}, {amount} ödemeniz gecikti."
  Email  message to email

Ask me   before Email
Problem  email is empty: skip and tell me
Bölüm	Kişinin sorusu
When	Ne zaman çalışacak?
Use	Nelere dokunabilir? Burada yazmayan hiçbir şeye erişemez.
Do	Ne yapacak?
Ask me	Bana nerede soracak?
Problem	Ters giderse ne olacak?
Kesin kuralla yapılamayan işler

Bir PDF'ten tutar okumak veya e-postayı sınıflandırmak yorum ister. Bunlar AI ile açıkça işaretlenir:

Save incoming invoices

When     new email in Inbox with attachment
Use      Outlook, faturalar.xlsx

Do
  Keep     subject contains "fatura"
  AI read  customer, amount, due date from attachment
  Check    amount over 0
  Append   to faturalar.xlsx

Ask me   before Append

Buradaki temel ilke: AI görevi bir kez yazar, sonra her gün aynı kurallar çalışır. AI'ın yanılabileceği yerler yalnızca AI ile başlayan satırlardır. Böylece sonuçlar tutarlı, maliyet düşük olur ve hatanın nerede aranacağı bellidir.

Bu, teknik kararları da değiştiriyor
Native derleme öncelik değil. Kullanıcı hız farkını görmez. Asıl iş zamanlayıcı, Excel ve e-posta bağlantıları, önizleme ve çalışma geçmişi. Yorumlayıcıyla başlardım.
"Dene" modu şart: gerçek veriyle çalışır, ama hiçbir şey göndermez ya da kaydetmez.
En büyük risk dil değil, rekabet. Power Automate, Zapier ve n8n benzer işleri yapıyor. Sizin farkınız, akışın kutular yerine herkesin okuyabildiği yarım sayfalık bir metin olması ve onayların dilin içinde bulunması.

Bu iki örnek benim uydurmam. Tasarımı asıl sınayacak olan gerçek bir iş: sizin ya da tanıdığınız bir çalışanın her hafta elle yaptığı, sıkıcı bulduğu bir iş nedir? Adımlarını aklınıza geldiği gibi yazın, bu dile çevirip nerede tıkandığına bakalım.

bir otomasyon dili  🙂 gibi dimi

Evet, tam olarak öyle 🙂 Teknik adıyla alana özel dil (DSL): genel amaçlı bir programlama dili değil, tek bir işi, yani günlük iş otomasyonunu iyi yapan küçük bir dil.

En yakın benzeri SQL. O da "veriyi nasıl bulacağını" değil "ne istediğini" söyler. Bizimki aynı fikri dosya, e-posta ve takvim işlerine taşıyor:

	Ne için	Kim okuyabilir
Java, Python	her şey	programcı
SQL	veri sorgulama	biraz eğitim almış kişi
Bizim dil	günlük işleri otomatize etme	hedefimiz: herkes

Bir cümleyle tanımlarsak:

AI'ın yazdığı, insanın okuyup onayladığı otomasyon dili.

Bu tanım kapsamı da belirliyor. Yeni bir özellik geldiğinde tek soru yeterli: "Bu, günlük bir işi otomatize etmeye yarıyor ve okuyan anlıyor mu?" Cevap hayırsa dile girmez. Oyun, web sitesi ya da mobil uygulama yazmak bu dilin işi değil.

Sizin için iyi tarafı da şu: DSL yapmak genel amaçlı bir dil yapmaktan çok daha küçük bir iş. Lexer, parser ve hata kontrolünü yine öğrenirsiniz, ama tip sistemi basit kalır, bellek yönetimi de altta kullandığınız dilden (örneğin Java) hazır gelir.

devam et detayları ver

Ayrıntıları kâğıt üzerinde bırakmamak için küçük bir prototip yazıp tasarımı örnek veriyle sınıyorum.

Dilin ilk hali artık çalışıyor: yaklaşık 200 satırlık bir prototip iki örnek görevi de doğru yürüttü. Dört dosyayı aynı klasöre koyup deneyebilirsiniz:

bash
python3 tarif.py hatirlat.task          # dene: hiçbir şey göndermez
python3 tarif.py hatirlat.task --run    # onay sorar, sonra çalıştırır

Çıktısı (kısaltılmış):

5 satır  faturalar.csv dosyasını aç
4 satır  Yalnızca şunlar kalsın: due date şundan önce: 31.12.2026
3 satır  Yalnızca şunlar kalsın: paid şu: hayır
2 satır  'message' metnini 'email' adresine gönder, her invoice no için bir kez
! 'email' boş, atlandı: F-103
Tasarımda bulduğum ciddi bir hata

Önceki örnek her sabah 09:00'da çalışıyordu. Bu haliyle aynı müşteriye ödeyene kadar her gün aynı e-posta giderdi. Çözüm olarak once per ekledim:

Email  message to email, once per invoice no

İkinci çalıştırmada "2 kayda daha önce gönderilmiş, tekrar gönderilmedi" dedi.

Dilin kuralları
Konu	Kural
Akış	Her satır bir önceki tablonun üzerinde çalışır.
Tipler	Metin, sayı, tarih, evet/hayır ve boş. Kullanıcı yazmaz, veriden anlaşılır.
Türkçe veri	1.250,50 ve 15.12.2026 doğru okunur.
Karşılaştırma	is, is not, before, after, over, under, contains, is empty, is not empty
"Ve"	Alt alta iki Keep yazılır. "Veya" henüz yok.
İzin	Use satırında olmayan dosyaya ya da e-postaya erişilemez.
Onay	Ask me before Email yoksa görev hiç başlamaz.
Hata mesajları

Bunları hem kişi hem AI okuyacağı için satırı ve çözümü söylüyorlar:

Satır 8: 'due date' sütununda tarih var (10.12.2026), ama sayı ile karşılaştırılıyor (100)
Satır 11: 'Email' için izin yok. Use satırına ekleyin.
Satır 9: 'Delete' diye bir fiil yok. Fiiller: Open, Keep, Remove, ...
Henüz olmayanlar
E-posta gerçekten gitmiyor, giden.csv dosyasına yazılıyor.
When okunuyor ama zamanlayıcı yok.
Excel yerine noktalı virgüllü CSV okuyor.
AI read, Check, Append ve Match yok.
Sıradaki kararlar
Onay ve otomasyon çelişkisi: Sabah 09:00'da bilgisayar başında değilseniz ne olsun? Önerim, görevin beklemesi ve telefona ya da e-postaya "2 mesaj onay bekliyor" bildirimi gelmesi.
Sonraki parça: Önerim Excel desteği, çünkü gerçek bir dosyayla denemenin önündeki en büyük engel o.
Dilin adı: Prototipe geçici olarak tarif dedim. Aklınızda bir isim var mı?
Tarif
Code
·PY
Hatirlat
TASK
Rapor
TASK
Faturalar
Table
·CSV

bu fena değil sanki biraz daha karmaşık bir şeyler yapsak. bir de soru nereden biliyor exceldeki kolonların bilgilerini

Thought for 12s

Deciding how the spreadsheet columns get read.

Planning the Excel import and header detection.

Planning a report over several spreadsheets with branches.

Önce bu iki şeyi prototipe ekleyip deniyorum: gerçek Excel dosyası okumak ve iki dosyalı, daha gerçekçi bir görev.

Excel'deki sütunları nereden biliyor?

Dosyanın başlık satırını okuyor. Önceki örnekte due date yazabilmemin nedeni, CSV'nin ilk satırında o adın olmasıydı. Artık gerçek Excel dosyalarını da okuyor; üstte "2026 Fatura Listesi" gibi bir başlık olsa bile sütun satırını buluyor:

$ python3 tarif.py --columns faturalar.xlsx
faturalar.xlsx: 7 satır
  Fatura No        metin
  Tutar            sayı
  Son Ödeme        tarih
  Ödendi           evet/hayır

Tipleri de hücrelerden anlıyor. Bu bilgi iki yerde kullanılıyor:

Yazarken:    Excel ─▶ sütun adları + tipler ─▶ AI doğru adlarla görevi yazar
Çalışırken:  Excel ─▶ sütunlar hâlâ aynı mı? ─▶ değilse durur ve söyler

AI'a yalnızca ad ve tip vermek yeterli; müşteri verisini görmesi gerekmez. Yanlış adda da öneri geliyor: 'Temsilcı' sütunu yok. 'Temsilci' mı demek istediniz?

Daha karmaşık görev: haftalık tahsilat takibi

İki Excel'i birleştiriyor, gecikmeyi hesaplıyor, sınıflandırıyor, rapor ve e-posta üretiyor:

Do
  Open   faturalar.xlsx
  Keep   Ödendi is no
  Keep   Son Ödeme before today
  Add    gecikme: today - Son Ödeme
  Match  with musteriler.xlsx by Müşteri Kodu
  Choose durum
    "acil"        when gecikme over 60
    "uyarı"       when gecikme over 30
    "hatırlatma"  otherwise
  Call   it geciken faturalar

  Sort   by gecikme, highest first
  Save   as tahsilat.xlsx

  Open   geciken faturalar
  Keep   durum is acil or durum is uyarı
  Total  Tutar by Müşteri, E-posta
  Add    mesaj: "Sayın {Müşteri}, 30 günden fazla gecikmiş {Tutar} TL ödemeniz var."
  Email  mesaj to E-posta, once per Müşteri every 7 days
Yeni	Ne yapar	Excel'deki benzeri
Match with	iki dosyayı birleştirir	DÜŞEYARA
Choose	duruma göre değer seçer	iç içe EĞER
Call it	sonuca ad verir, sonra oradan devam edilir	ayrı sayfa
or	"veya"	YADA
every 7 days	aynı kişiye sık yazmaz	yok

Örnek veride 5 geciken faturadan 2 e-posta taslağı çıkardı. Kartı bulunmayan M5 müşterisini de sessizce geçmeyip bildirdi. E-postalar hâlâ gerçekten gitmiyor, giden.csv dosyasına yazılıyor. Çalıştırmak için pip install openpyxl gerekiyor.

Bu denemenin öğrettiği

İlk yazdığım mesaj "toplam 12.500,50 TL gecikmiş ödemeniz var" diyordu. Demir Ltd'nin 20 gün gecikmiş 3.000 TL'si daha vardı, ama Keep onu elemişti. Görev hatasız çalışıyor, cümle yanlış bilgi veriyordu. Derleyici bunu yakalayamaz. AI de aynı hatayı yapabilir, bu yüzden "dene" ekranı dilin kendisi kadar önemli.

Bence sadelik sınırına da yaklaştık: bu görev artık bir bakışta okunmuyor. Daha büyük işleri tek dosyada uzatmak yerine küçük görevlere bölmek daha doğru olur.

Şimdi en öğretici adım bunu sizin gerçek bir Excel'inizle denemek. Elinizde böyle bir iş varsa --columns çıktısını ve ne yapmak istediğinizi yazmanız yeterli, görevi birlikte yazarız.

Tarif
Code
·PY
Tahsilat
TASK
Faturalar
Spreadsheet
·XLSX
Musteriler
Spreadsheet
·XLSX

dsl tüm syntax ını bir listelesene

Prototipte şu an çalışan sözdiziminin tamamı bu.

Görevin iskeleti
Görev adı                              ← ilk satır

When     every Monday at 09:00
Use      dosya1.xlsx, dosya2.xlsx, Email

Do
  ...adımlar...

Ask me   before Email, Save
Problem  <sütun> is empty: skip and tell me
Bölüm	Zorunlu mu	Not
When	hayır	Yalnızca okunuyor, zamanlayıcı henüz yok
Use	dosya veya e-posta varsa	İzin listesi
Do	evet	Adımlar yukarıdan aşağıya
Ask me	Email varsa	Save için isteğe bağlı
Problem	hayır	Şimdilik tek kalıp, Email adımında uygulanır
13 fiil
Fiil	Yazılışı
Open	Open dosya.xlsx · Open <verilen ad>
Call	Call it <ad>
Match	Match with <dosya veya ad> by <sütun>
Keep	Keep <koşul>
Remove	Remove <koşul>
Add	Add <ad>: <hesap veya "metin">
Choose	Choose <ad> ve altında seçenekler
Sort	Sort by <sütun> · Sort by <sütun>, highest first
Total	Total <sütun> by <sütun>, <sütun>
Count	Count by <sütun>, <sütun> (sonuç sütunu: count)
Show	Show
Save	Save as dosya.xlsx · Save as dosya.csv
Email	Email <metin sütunu> to <adres sütunu>
..., once per <sütun>
..., once per <sütun> every 7 days

Choose seçenekleri (otherwise zorunlu ve sonda):

Choose durum
  "acil"   when gecikme over 60
  "normal" otherwise
Koşullar
<sütun> is <değer>          <sütun> is not <değer>
<sütun> over <sayı>         <sütun> under <sayı>
<sütun> before <tarih>      <sütun> after <tarih>
<sütun> contains <metin>
<sütun> is empty            <sütun> is not empty
Veya: Keep şehir is Aydın or şehir is İzmir
Ve: alt alta iki Keep
Değerler
Tip	Örnek
Sayı	1000 · 0.20 · 1.250,50
Tarih	31.12.2026 · 2026-12-31 · today · 30 days ago
Evet/hayır	yes / no · evet / hayır
Metin	Aydın · "Aydın"
Hesap ve metin
Add kdv: Tutar * 0.20              + - * / , satırda tek işlem
Add gecikme: today - Son Ödeme     tarih farkı, gün olarak
Add mesaj: "Sayın {Müşteri}..."    {sütun} yerine değeri gelir
Bilinmesi gereken tuhaflıklar

Listeyi çıkarırken gördüğüm, düzeltilmesi gereken noktalar:

1.250 bin iki yüz elli okunur, 1.25 ise bir virgül yirmi beş. Tek bir ondalık kuralı seçmeliyiz.
Boş hücreler is not ile de elenir. Keep şehir is not Aydın, şehri boş olan satırları da atar.
Save var olan dosyanın üzerine yazar, kaynak dosya olsa bile. Bence dil bunu engellemeli.
Büyük/küçük harf is için önemli, contains için değil.
Yorum satırı yok.
Konuşulan ama henüz olmayanlar

AI read, Check, Append, parantezli ya da çok işlemli hesap, gerçek e-posta gönderimi ve zamanlayıcı.

Sıradaki iş olarak bu tuhaflıkları düzeltmeyi öneririm. En acili Save, çünkü veri kaybettirebilir. Düzelteyim mi?

bunu python ile gerçekledin. ama python ile genel bir interpreter yapmak mümkün mü_

Evet, mümkün. tarif.py zaten bir interpreter: metni okuyor, adımları çıkarıyor ve makine kodu üretmeden çalıştırıyor. Yalnızca genel amaçlı değil, çünkü değişken, fonksiyon ve özyineleme yok.

Genel amaçlı bir dilin çekirdeği

Aşağıdaki kadarı bile fonksiyon tanımlayıp özyineleme yapabiliyor (çalıştırıp denedim):

python
import operator as op
OPS = {"+": op.add, "-": op.sub, "*": op.mul, "<": op.lt}

def run(node, env):
    match node:
        case int() | bool(): return node                     # değer
        case str(): return env[node]                         # değişken
        case ("let", name, value): env[name] = run(value, env)
        case ("if", cond, a, b): return run(a if run(cond, env) else b, env)
        case ("fn", params, body):
            return lambda *args: run(body, {**env, **dict(zip(params, args))})
        case ("call", f, *args): return run(f, env)(*[run(a, env) for a in args])
        case (o, a, b): return OPS[o](run(a, env), run(b, env))

Buna tree-walking interpreter denir: ağacı (AST) dolaşır ve her düğümü çalıştırır. Önüne lexer ve parser eklenince gerçek bir dil olur.

Bedeli: hız

Bununla fib(22) yaklaşık 85 kat daha yavaş çalıştı (0,18 sn, düz Python'da 0,002 sn). Nedeni üst üste iki yorumlayıcı olması:

sizin diliniz ─▶ sizin interpreter'ınız (Python) ─▶ CPython (C) ─▶ işlemci
"Her dili çalıştıran" bir interpreter olur mu?

Kısmen. Parser genelleştirilebilir: Lark gibi araçlara grameri verirsiniz, ağacı o üretir. Ama ağacın ne anlama geldiğini her dil için sizin yazmanız gerekir; Keep ile if aynı şeyi yapmaz.

Bizim DSL için yeterli mi?

Evet. Zaman dosya ve e-posta beklemekle geçer, bu yavaşlık hissedilmez. Asıl sorun mimaride: şu an metni anlamak ile işi yapmak iç içe. Örneğin Email satırındaki yazım hatası, ancak önceki adımlar çalıştıktan sonra ortaya çıkıyor. Doğrusu şu:

metin ─▶ parser ─▶ AST ─▶ kontrol ─┬─▶ dene
                                   ├─▶ çalıştır
                                   ├─▶ Türkçe açıklama
                                   └─▶ ileride: Java kodu / native

Böylece hatalar iş başlamadan bulunur, ileride Java'ya geçerseniz de dilin tanımı aynı kalır.

tarif.py'yi bu yapıya geçirmemi ister misiniz? Save'in kaynak dosyanın üzerine yazmasını da aynı anda düzeltirim.

bunu llvm ile mi python ile ilerletmek lazım

Python ile ilerletin. LLVM bu dilin sorununu çözmüyor.

	Python	LLVM
Excel, e-posta, tarih	hazır kütüphaneler	hepsini siz yazar ya da bağlarsınız
Bellek yönetimi	hazır	runtime'ı siz kurarsınız
Yeni bir fiil eklemek	genelde kısa bir iş	kod üretimi + runtime işi
Hız kazancı	-	hissedilmez, zaman dosya ve ağda geçiyor
Tek dosya program	PyInstaller ile olur	doğal olarak olur

LLVM, yoğun hesap yapan ya da donanıma yakın diller için anlamlı: oyun motoru, sayısal hesap, sistem programlama gibi.

Dil henüz değişiyor

Bugün Türkçeden İngilizceye geçtik, yapıyı sıfırdan kurduk, sonra Match ve Choose ekledik. Bu aşamada en değerli şey hızlı değiştirebilmek, onu da Python veriyor.

Önerdiğim yol
1. Python       dil oturana kadar: gerçek işler, gerçek kullanıcılar
      │
      ▼
2. Karar        dağıtım, güvenlik ya da kurumsal ihtiyaç zorluyor mu?
      │
      ├─ hayır ─▶ Python'da kal
      └─ evet ──▶ Java + GraalVM
adım için Java diyorum, çünkü 20 yılı aşkın deneyiminiz orada ve kurumsal kütüphaneleri güçlü. Dilin tanımını (gramer, AST, testler) ayrı tutarsak geçişte yalnızca çalıştıran kısım yeniden yazılır.
LLVM'i bırakmayın, ayırın

Dil geliştiriciliğini öğrenmek için LLVM hâlâ doğru araç, ama onu mini üzerinde öğrenin:

tarif → ürün: Python, insanlar kullansın.
mini → okul: LLVM, siz öğrenin.

İkisini birleştirirseniz ürün yavaşlar, öğrenme de Excel ayrıntılarında boğulur. Lexer, parser ve AST bilgisi zaten ikisinde de ortak.

tarif için sıradaki adım, AST'yi ayırıp Save hatasını düzeltmek. Onaylarsanız oradan başlıyorum.
```
bunları konuştuk. 
dili biraz netleştirip python ile generic bir interpreter yazsak mı? virtual env ile python kullan ltf.

## Claude Code

Tasarımı netleştirmek için brainstorming skill'ini kullanıyorum, bir yandan da klasörün durumuna bakıyorum.

- Load skill: superpowers:brainstorming
- Run `ls -la && python3 --version; ls ~/.claude/projects/-Users-yildizib-Projects-Personal-simple-automation-dsl-/memory/ 2>/dev/null; ls ~/Downloads 2>/dev/null | g…` (in `/Users/yildizib/Projects/Personal/simple-automation-dsl`)
- task-tracker: task_list
- Run `ls -la "/Users/yildizib/Projects/Personal/" | grep -i automation | cat -A 2>/dev/null || ls /Users/yildizib/Projects/Personal/; ls -la "/Users/yildizib/Project…`
- Run `ls -la && cat tahsilat.task tarif.py` (in `/Users/yildizib/Downloads/untitled folder`)

Elinizde sağlam bir taslak var. Netleşen dil şu: **AI'ın yazdığı, programlama bilmeyen birinin okuyup onayladığı, fiille başlayan satırlardan oluşan bir otomasyon dili.** Şimdi kurallarını sabitleyip Python ile, sanal ortamda (`.venv`) düzgün bir yorumlayıcı yazmak istiyorsunuz. Bence amaç, dili büyütürken her seferinde baştan yazmamak.

İndirilenler klasöründeki `tarif.py`'yi okudum:
- **Hatalar geç çıkıyor.** Satırı anlamak ve işi yapmak iç içe. Son satırdaki yazım hatası, önceki adımlar çalıştıktan sonra görülüyor.
- **`Save` kaynak Excel'in üzerine yazabiliyor.**
- **Yeni bulduğum hata:** `once per Müşteri` yalnızca önceki çalıştırmalara bakıyor. Aynı müşteri tabloda iki satırsa aynı anda iki e-posta gider.

Proje klasörünüzün adının sonunda da bir boşluk var (`simple-automation-dsl `). Komutlarda sorun çıkarır, düzeltmenizi öneririm.

**Sorum: "generic" derken hangisini kastediyorsunuz?**
- **A) Genişletilebilir otomasyon dili (önerim):** Çekirdek geneldir, her fiil ayrı bir parça olarak eklenir. Dil sade kalır.
- **B) Genel amaçlı dil:** Değişken, fonksiyon ve özyineleme de olur. Her şey yazılabilir, ama "herkes okuyunca anlasın" hedefi zayıflar.

**Bana kalsa A'yı şöyle yapardım:**

```
metin ─▶ parser ─▶ AST ─▶ kontrol ─┬─▶ açıkla (Türkçe)
                                   ├─▶ dene
                                   └─▶ çalıştır (onaylı)
```

- **Komutlar:** `tarif kontrol`, `tarif acikla`, `tarif dene`, `tarif calistir`, `tarif sutunlar`.
- **Kapsam:** Mevcut 13 fiil ve bölümler aynen kalır, `tahsilat.task` değişmeden çalışır. Yeni fiil eklemek için çekirdeğe dokunulmaz.
- **Kontrol:** Yazım, sütun adı, tip ve izin hatalarının hepsi iş başlamadan, satır numarasıyla birlikte listelenir.
- **Sayılar:** Görev dosyasında ondalık ayırıcı yalnızca noktadır (`0.20`, `1250.50`). CSV verisinde Türkçe biçim (`1.250,50`) okunur.
- **Karşılaştırma:** `is` büyük/küçük harfe bakmaz (İ/ı dahil). `is not Aydın`, şehri boş olan satırları tutar.
- **Hesap:** Çok işlem ve parantez olur: `(Tutar - İndirim) * 1.20`.
- **Yorum:** `#` ile başlayan satır.
- **Güvenlik:** `Save`, görevin okuduğu dosyanın üzerine asla yazmaz. `once per` aynı çalıştırmadaki tekrarları da yakalar.
- **Şimdilik yok:** gerçek e-posta (`giden.csv`'ye yazmaya devam eder), zamanlayıcı ve `AI read`.
- **Teknik:** Parser'ı elle yazardım, çünkü anlaşılır Türkçe hata mesajı vermek böyle daha kolay. Tek dış bağımlılık `openpyxl`, testler `pytest` ile.

Bu size uyuyorsa "tamam" deyin, kısa tasarım belgesini yazıp plana ve koda geçeyim.
