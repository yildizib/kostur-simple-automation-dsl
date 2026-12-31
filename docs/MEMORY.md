# Proje hafızası

Geçerli kararlar ve nedenleri. Karar değişince satır güncellenir; eski hâli [SESSIONS.md](SESSIONS.md) içinde kalır.
Dilin kuralları burada tekrarlanmaz, [dil/spec.md](dil/spec.md) içindedir.

## Çalışma biçimi

- Sıra: önce karar, sonra belge, sonra kod.
- `spec.md` İngilizce ve bağlayıcı, `spec_tr.md` Türkçe çevirisi. Bölüm numaraları ve tanı kodları aynı kalır.
- Gramer, AST, tip adları, sözdizimi kalıpları ve kod tanımlayıcıları her belgede İngilizce, Türkçe belgelerde de. Derleyici, `spec.md` adlarını aynen kullanır.
- Oturum notları `SESSIONS.md` dosyasına, kararlar bu dosyaya yazılır.
- Kullanıcıya dönük mesajlar ve komut adları Türkçe (komutlarda Türkçe harf yok), dilin kelimeleri İngilizce.

## Kararlar

| Karar | Neden |
|---|---|
| Dilin adı Koştur | "tarif" kullanıcının istediği ad değildi |
| Genel amaçlı dil değil, otomasyon dili: AI yazar, programcı olmayan okuyup onaylar | değişken, döngü ve fonksiyon girerse okunurluk kaybolur |
| Python 3.11+ yorumlayıcı, `.venv`, elle yazılmış parser | dil hâlâ değişiyor; Türkçe ve anlaşılır hata vermek kolay |
| Çekirdekte Excel, CSV ve e-posta yok; hepsi `Import` edilen kütüphane | çekirdek küçük kalır, yeni iş çekirdeğe dokunmadan eklenir |
| Kütüphanede iki tanım var: `Step` ve `File` | önceki `Type/Effect/Format/Recipe` modeli gereğinden karmaşıktı |
| Kütüphane adımı kendi kelimesiyle çağrılır, `Apply` yok | import edilen `Email` doğrudan tanınmalı |
| En alt iş `Native` ile kurulu Python sürücüsüne bağlanır, `.lib` içinde Python kodu olmaz | kütüphane dosyası okumakla denetlenebilir kalır |
| İzin, onay, `once per` ve geçmiş çekirdekte; kütüphane izin veremez | görevi onaylayan kişi bütün etkileri görevin kendisinde görür |
| Kütüphaneleri kullanıcı ve AI yazar, günlük kullanıcı yalnızca import eder | belgeler buna göre ikiye ayrıldı |
| Önce normal Python; çekirdek dosya, ağ, saat ve uçbirime yalnızca ortam nesnesiyle erişir | sonradan WebAssembly üzerinde de çalışabilsin |
| Maskeleme (`Mask`) ve regex birer kütüphane; maskeleme desene dayanmaz | desen tutmadığında veri açıkta kalmasın |
| Bölge biçimi (`Format`) kütüphaneden gelir: `Import tr`, `Import en-us`; yazılmazsa `tr` | verideki sayı ve tarih yazımı bölgeye göre değişiyor; görevdeki sabitler değişmez ki görev her yerde aynı anlama gelsin |
| `Only` çekirdek fiili eklendi | maskelemeden sonra asıl sütun dosyada kalmasın |
| Her çekirdek fiil tek dosya (`kostur/verbs/`): parse, check, run, explain bir arada | yeni fiil eklemek bir dosya ve bir satır; başka modül değişmez |
| Sürücüler ve standart kütüphaneler Python paketlerinin entry point'leriyle bulunur | çekirdek `kostur_libs` paketini hiç tanımaz, başka paketler aynı yoldan eklenir |
| Standart kütüphaneler `libs/<ad>/` içinde, `.lib` dosyası ve sürücüsü yan yana; yalnızca bir göreve ait olanlar görevin yanındaki `lib/` klasöründe | bir kütüphanenin her şeyi tek yerde; eklemek ve çıkarmak kolay |
| csv ayırıcısı okurken dosyadan bulunur; yazarken ondalık virgülse `;`, noktaysa `,` | Excel de bölgeye göre böyle yapıyor; görev ayırıcıyla uğraşmaz |
| Çalıştırılabilir örnekler `samples/<kategori>/` içinde, her biri kendi verisiyle; testler hepsini çalıştırır | örnekler dil değişince sessizce bozulmasın |
| Örneklerin beklenen sonuçları `tests/expected/` içinde; yenilemek ayrı komut ister (`KOSTUR_UPDATE=1`) | dil ya da spec değişince sonucun sessizce değişmesi testte görünsün |
| `Import email` taslak yazar, `Import smtp` gerçekten gönderir | gerçek gönderim görevi okuyanın gözü önünde, `Import` satırında olsun |
| Sunucu ve gönderen `eposta.toml` dosyasında, şifre yalnızca Anahtar Zinciri'nde ya da ortam değişkeninde | şifre görev, kütüphane dosyalarına ve git'e girmesin |
| Taslak ve gerçek gönderimin geçmişi ayrı | taslağı yazılan kişi "gönderildi" sanılıp gerçek gönderimde atlanmasın |
| Sürücü hazırlığı (`prepare`) ilk sorudan önce yapılır | ayar eksikse yarım iş kalmasın |
| Zamanlanan çalışma yalnızca hazırlar (`hazirla`), hiçbir zaman göndermez; onay sonra `onayla` ile verilir | başında kimse yokken e-posta gitmesin |
| Onaylanan, hazırlıkta saklanan içeriktir; görev ya da `lib/` dosyası değiştiyse onay reddedilir (K510) | kişi gördüğünden başka bir şeyi onaylamasın |
| Her kayıttan sonra bekleyen dosyası yeniden yazılır, gönderilen kayıt önce geçmişe girer | yarıda kesilen onay aynı e-postayı iki kez göndermesin |
| `When` dört kalıptır, ayın günü en çok 28 | kişi okuyunca anlasın; bazı aylar sessizce atlanmasın |
| Her sistem kendi zamanlayıcısını kullanır: macOS `launchd`, Linux `systemd`; ortak arayüzün arkasında birer modül. `cron` ve sürekli açık süreç yok | `cron` uykuda kaçanı telafi etmez, açık süreç kapanınca hiçbir şey çalışmaz; ek program kurulmaz |
| Windows sonraya bırakıldı | bildirim ve kilit için ayrı kod ve deneyecek bir Windows bilgisayar gerekir; arayüze tek modül olarak eklenir |
| GitHub CI yalnızca Linux'ta, en eski ve en yeni Python ile bütün testler; hepsi geçerse paket oluşturulur ve temiz ortamda denenir. PyPI'a yayımlamaz | bozuk sürüm paketlenmesin; yayımlamak geri alınamaz, ayrı karar ister |
| Kurulum betiği yalnızca kullanıcının klasörüne kurar (`~/.local`), başkasının `kostur` dosyasını değiştirmez | yönetici izni gerekmesin, kaldırması iki yolu silmek olsun |
| Tanıtım sayfası ayrı ve kaynak kodsuz `gh-pages` dalında, dış servis kullanmaz | site kodu dille karışmasın; ziyaretçi verisi üçüncü tarafa gitmesin |
| Sürüm, `develop` → `main` PR'ı ile çıkar; CI geçmeden birleştirilmez. İlk sürüm 0.1.0 | `main` her zaman denenmiş sürümü göstersin |
| Sürüm GitHub Releases'ta yayımlanır, PyPI'a yayımlanmaz | PyPI yayını geri alınamaz, ayrı karar ister |
| GitHub'da varsayılan dal `develop`, yayımlanan sürüm `main`'de | günlük iş `develop`'ta; kurulum adresleri `main`'i gösterir |
