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
| 0.1'de e-posta gerçekten gitmez, `giden.csv` dosyasına yazılır | gerçek gönderim (`smtp`) sonra yalnızca sürücü değişerek gelir |
