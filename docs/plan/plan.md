# Plan

Status: accepted (2026-12-31)

## Release 0.2.0: belge üretme, gönderme ve okuma

Must have:
- Müşterinin bütün kalemleri, sayı sınırı olmadan tek metinde birleşir.
- Her satır için Word şablonundan o müşteriye ait belge üretilir.
- Belge onaydan sonra aynı müşterinin e-postasına eklenir; onaysız ya da ikinci kez gönderilmez.
- 0.1.0 için yazılmış görevler değişmeden çalışır.
- Tutar yazıyla yazılır; IBAN, TCKN ve VKN denetlenir.
- `.txt` dosyası okunur ve yazılır.
- Metin içeren PDF'lerdeki tablo ve e-fatura XML dosyası tablo olarak açılır.
- Taranmış belgeden okunan değerler, kullanılmadan önce kişinin kontrolüne sunulur.

### E01 skeleton
status: completed | depends: none
Goal: Var olan akış (Excel oku, topla, e-posta taslağı yaz) kurulu paketle baştan sona çalışır ve devflow her kontrolü kendi komutuyla yapar.
Out of scope: Yeni dil özelliği; `Join`, `word` ve ek sonraki epic'lerdedir.
Notes: Kontrol komutları `.devflow/config.yml` dosyasına girer. Geliştirme bağımlılığı olarak `ruff`, `pytest-cov` ve `pip-audit` önerilir.

### E02 join
status: in_progress | depends: E01
Goal: Kişi `Join` ile bir müşterinin bütün kalemlerini tek metinde görür ve e-postaya koyabilir.
Out of scope: Seçilebilir ayırıcı, en büyük ve en küçük değer, ortalama.
Notes: Karar 0001. Sıra: iki spec, belgeler, AI kılavuzu, kod, örnek.

### E08 english-interface
status: planned | depends: E02
Goal: A person reads the messages, the commands and the sample tasks of Koştur in English, and what was set up with 0.1.0 keeps working.
Out of scope: A choice of language for the messages; the keywords of the language, which are English already; the Turkish `Format` and the reading of Turkish data.
Notes: Decided by the developer on 2027-01-01. The commands get English names; the old names (`dene`, `calistir`, `onayla` and the others) keep working for a while, so that installed schedules do not break. It comes before E03, so that later messages and samples are written in English from the start.

### E03 word-documents
status: planned | depends: E08
Goal: Kişi bir Word şablonu verir; `dene` her müşteri için hangi belgenin hazırlandığını gösterir ve belgeler doğru doldurulur.
Out of scope: Word'den tablo okuma, PDF üretme, belgede satırları çoğalan tablo ve resim.
Notes: Kararlar 0002 ve 0004. Şablon müşteri türüne göre seçilebilir. Belge bu epic'te yalnızca testlerde ve örnekte görülür, gönderim E04'tedir.

### E04 email-attachment
status: planned | depends: E03
Goal: Kişi her müşteriye kendi belgesini ekleyip onaydan sonra gönderir; `Import email` ile belgeleri önce klasörde inceler.
Out of scope: Birden çok ek, HTML e-posta, belge dışında dosya ekleme.
Notes: Karar 0003. Yüzlerce satırlık veriyle uçtan uca test içerir. Programcı olmayan birinin görevi okuması elle denenir.

### E05 turkce-and-txt
status: planned | depends: E04
Goal: Kişi tutarı yazıyla gösterir, hatalı kimlik ve hesap numaralarını ayırır ve düz metin dosyasıyla çalışır.
Out of scope: Numaranın gerçekten var olduğunu bir servisten sormak; satır başına ayrı `.txt` dosyası.

### E06 pdf-and-xml
status: planned | depends: E05
Goal: Kişi gelen PDF ya da e-fatura dosyasını Excel gibi açıp aynı fiillerle işler.
Out of scope: Taranmış PDF, PDF yazma, e-fatura gönderme.
Notes: Klasördeki bütün dosyaları açmak ayrı bir dil kararı ister; epic açılmadan önce alınır.

### E07 ocr
status: planned | depends: E06
Goal: Kişi taranmış belgeleri tabloya çevirir ve sonucu Excel'de kontrol eder.
Out of scope: OCR sonucunu kontrol edilmeden göndermek; el yazısı.
Notes: Kullanılacak OCR aracı epic açılmadan önce kararlaştırılır.

## Change log

- 2027-01-01: E03, E08: The developer decided that messages, commands and samples become English, before E03 adds new ones
