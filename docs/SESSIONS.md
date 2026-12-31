# Oturum notları

En yeni oturum üstte. Geçerli kararların listesi: [MEMORY.md](MEMORY.md).

## 2026-12-31 20:49: kod incelemesi bulguları

**Durum: kullanıcıyla konuşulacak.** Hiçbiri karara bağlanmadı; kod, spec ve diğer belgeler değiştirilmedi.

**Bellekte denenip doğrulanan sorunlar**

1. **Geç onay sonraki haftayı atlatıyor.** `When every Monday` ve `every 7 days` birlikteyken 4 Ocak pazartesi hazırlanan iş 6 Ocak çarşamba
   onaylandı; 11 Ocak hazırlığında 5 gün geçmiş sayıldı ve kişi B05 ile atlandı. Geçmişe hazırlık günü değil onay günü yazılıyor.
   `samples/eposta/haftalik-tahsilat.task` aynı kalıpta.
2. **Görev adı değişince gönderim geçmişi sıfırlanıyor.** `Reminder` adı `Reminders` yapılınca aynı kişilere yeniden gönderildi. `spec.md` 13.3
   bunu kural olarak yazıyor, ama `tanim.md` ve skill dosyasında uyarı bulunamadı.
3. **`once per` büyük/küçük harfe bakıyor.** `a@x.com` ile `A@X.com` iki ayrı kişi sayıldı, ikisine de gönderildi. Dilde `is` harf farkına bakmıyor.

**Konuşulacak sorular**

- "7 gün" onay gününden mi, hazırlık gününden mi sayılmalı? İncelemenin önerisi: hazırlık günü, çünkü haftalık ritim onayın gecikmesinden etkilenmez.
- Okuyan kişi Türkçe konuşuyor ve programcı değil, görev ise İngilizce. Kişi neyi onaylıyor: görevi mi, `acikla` çıktısını mı?
- Hatasız çalışan ama anlamı yanlış görev (yanlış süzgeç, yanlış cümle) yalnızca kişinin dikkatine kalıyor. Araç burada yardım edebilir mi?
- "Geçen ay" ve e-posta eki yok; aylık raporlarda gerekebilir. Eklenmeli mi?

## 2026-12-31: dilin tasarımı ve belgeleri

**Yapılanlar**

- `tarif.py` prototipi incelendi. Bilinen üç sorun: hatalar geç görülüyor, `Save` kaynak dosyanın üzerine yazabiliyor,
  `once per` aynı çalıştırmadaki tekrarı kaçırıyor.
- Dil belgeleri yazıldı: tanım, fiiller, kütüphaneler, hatalar, örnekler ve AI skill dosyası.
- Bağlayıcı spec İngilizce yazıldı (`spec.md`), Türkçesi `spec_tr.md` oldu.
- Tasarım kütüphaneli yapıya göre yenilendi.

**Yolda değişenler**

- Excel, CSV ve e-posta çekirdekten çıktı, kütüphane oldu. `Email x to y` satırı alanlı biçime döndü.
- `Type/Effect/Format/Recipe` modeli `Step` ve `File` olarak sadeleşti; `Apply` kaldırıldı.
- Maskeleme ve regex için `Mask`, `Rewrite`, `Extract` kütüphaneleri, `pattern` parametre tipi ve `Only` fiili eklendi.

- Bölgeye göre değişen sayı ve tarih yazımı için `Format` tanımı eklendi (`tr`, `en-us`).
- `Keep a is x and b is y` artık hata (K112); eskiden sessizce metinle karşılaştırılırdı.
- Gramer, AST ve sözdizimi kalıpları bütün belgelerde İngilizce oldu.

**Kod: 1. aşama bitti**

- `kostur/`: değerler, bölge biçimi, ad ve metin okuma, koşul ve hesap, `.task` ve `.lib` parser'ı.
- Testler `spec.md` içindeki 17.1, 17.2, 17.3 ve 17.6 tablolarını doğrudan okur; belgelerdeki bütün örnekler ayrıştırılır.
- Çalıştırma: `.venv/bin/pytest`

**Kod: 2-6. aşamalar bitti**

- Parser modüllere bölündü, her çekirdek fiil kendi dosyasına taşındı (`kostur/verbs/`).
- Kütüphane yükleme, kontrol, motor, onay, gönderim geçmişi ve komutlar yazıldı; standart kütüphaneler `libs/<ad>/` içinde (Python paketi `kostur_libs`).
- `samples/`: altı kategoride 14 görev ve 3 kütüphane; testler hepsini çalıştırır.
- Haftalık tahsilat örneği spec 17.4'teki satır sayılarını ve iki taslağı aynen verdi.
- 12.000 bozulmuş görevle yapılan denemede çökme çıkmadı. 50.000 satırlık csv görevi yaklaşık 1 saniye sürdü.
- csv ayırıcısı artık dosyadan bulunuyor (`;`, sekme, `,`); yazarken bölge biçimine uyuyor.

**Gerçek e-posta: `smtp`**

- `libs/smtp/` yazıldı; ayarlar `eposta.toml` dosyasında, şifre Anahtar Zinciri'nde ya da `KOSTUR_SMTP_SIFRE` içinde.
- Sürücü sözleşmesine `prepare` ve `drafts` eklendi (spec 16.6); taslak ve gerçek gönderim geçmişi ayrıldı.
- Testler bu bilgisayarda açılan TLS'li küçük bir sunucuyla yapılır. Gerçek bir posta sunucusuyla ve gerçek Anahtar Zinciri kaydıyla henüz denenmedi.

**Örneklerin toplu testi**

- `tests/test_samples.py` her örneğin çıktısını ve yazdığı dosyaları `tests/expected/` ile karşılaştırır.
- Her fiilin ve hazır kütüphanenin bir örneği olması zorunlu; bu denetim `Remove` ve `tr` eksiğini buldu, `stok-degeri.task` eklendi.

**AI skill dosyası sınandı**

- Projeyi bilmeyen iki ajan aynı 7 yeni isteği yalnızca skill dosyasına bakarak yazdı; sonuçlar ayrı bir hesapla karşılaştırıldı: sonnet 7/7, haiku 6/7.
- Haiku'nun tek yanlışı dosyadaki "ortalama yoktur" cümlesinden geldi; ortalama tarifi eklendi.
- Sınama bir yorumlayıcı hatası da buldu: `Rewrite ... with ""` sütunun tamamını boşaltıyordu.

**Sonradan onay ve zamanlama**

- `hazirla`, `onayla`, `bekleyenler` (`kostur/pending.py`, `kostur/approval.py`) ve `zamanla` (`kostur/scheduler/`: `launchd.py`, `systemd.py`) yazıldı; `When` dört kalıba bağlandı.
- Onay iki kayıt arasında `SIGKILL` ile kesildi; ikinci onay yalnızca kalan kaydı işledi.
- 664 test macOS'ta geçiyor; Linux'ta 663'ü geçiyor, macOS'a özgü 1 test atlanıyor.
- Linux gerçek `systemd` ile denendi (Debian kapsayıcısı): saatinde hazırladı; boşluk, `%`, `$`, tırnak ve Türkçe harf içeren klasörde çalıştı; kaçan
  çalışmayı oturum açılınca bir kez yaptı; yeniden zamanlama geçmiş saati telafi etmedi; kaldırınca dosya kalmadı.
- macOS'ta kayıt kuruldu, kaldırıldı; `launchctl kickstart` ile başlatılınca hazırlık doğru çalıştı. **Saatinde kendiliğinden başlamadı:** aynı anda kurulan,
  yalnızca `touch` çalıştıran iki deneme kaydı da başlamadı, yani neden Koştur değil o bilgisayarın `launchd`'si. Oturum 26 gündür açıktı.

**AI skill dosyası ikinci kez sınandı**

- Haiku, 5 yeni istekte 4/5: `Ask me` satırını `Do`'nun önüne yazdı, `kontrol` bunu K103 ile yakaladı. "500 ve üstü" için de `499.99` yazdı.
- Kılavuza bölüm sırası, `Choose` ile "ve üstü" tarifi ve yinelenen satırları atma tarifi eklendi. Başka bir haiku ajanı 4 yeni görevde 4/4 doğru yazdı.

**Yayın hazırlığı ve tanıtım sayfası**

- `README.md` (Türkçe, İngilizce), Apache 2.0 lisansı, GitHub CI ve `install.sh` eklendi. `curl` kurulumu, yeniden çalıştırma ve `uv tool install` temiz bir ev dizininde denendi.
- Tanıtım sayfası `gh-pages` dalında: https://ibrahimyildiz.dev/kostur-simple-automation-dsl/. Elle yazılmış HTML, CSS ve JavaScript; derleme adımı yok, yazı tipleri dalın içinde.
- Sayfadaki komutlar ve örnek çıktılar `main`'e bağlıdır: `samples/` ya da komut adı değişirse sayfa da güncellenmeli.

- Sitenin açılışında beş görev sekmeli olarak kendi kendine ilerler; kişi araya girince durur. Tablolar (`tasks.js`) yorumlayıcının adım çıktılarından alındı.

**`launchd` ikinci deneme**

- `kickstart` ile hazırlık ve ardından onay doğru çalıştı. Takvimli çalışma (20:55) yine başlamadı (`runs = 1`, yalnızca elle başlatma). Bilgisayar yeniden başlatılmamıştı; geçici kayıt silindi.

**Sürüm 0.1.0 yayımlandı**

- PR #1 (`develop` → `main`) CI geçince birleştirildi, `main` ana dal oldu, `v0.1.0` etiketi ve GitHub Release yayımlandı: https://github.com/yildizib/kostur-simple-automation-dsl/releases/tag/v0.1.0
- Sürümdeki paket, `main`'in CI çalışmasında denenen paketin aynısıdır. `install.sh` ve paketten kurulum temiz ortamda denendi. PyPI'a yayımlanmadı.
- macOS'ta saatli başlama doğrulanmadan çıkıldı; sürüm notunda yazıyor.
- Sitedeki ve README'deki adresler `main`'i gösteriyor.

**Sıradaki (karar bekliyor):** oturum yeniden açıldıktan sonra `launchd` denemesini yinelemek, Windows zamanlayıcısı, gerçek bir posta sunucusuyla tek ileti, WebAssembly denemesi.

**Bilinen sınırlar**

- Başlık, ilk 10 satırdaki en dolu metin satırıdır. Bir başlık boşsa ve ilk veri satırı tamamen metinse veri satırı başlık sanılabilir.

**Denenmeyenler**

- macOS'ta takvimle kendiliğinden başlama doğrulanmadı. Bildirimlerin ekranda göründüğü iki sistemde de doğrulanmadı.
