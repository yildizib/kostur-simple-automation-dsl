# Oturum notları

En yeni oturum üstte. Geçerli kararların listesi: [MEMORY.md](MEMORY.md).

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
- `samples/`: altı kategoride 12 görev ve 3 kütüphane; testler hepsini çalıştırır.
- Haftalık tahsilat örneği spec 17.4'teki satır sayılarını ve iki taslağı aynen verdi.
- 12.000 bozulmuş görevle yapılan denemede çökme çıkmadı. 50.000 satırlık csv görevi yaklaşık 1 saniye sürdü.
- csv ayırıcısı artık dosyadan bulunuyor (`;`, sekme, `,`); yazarken bölge biçimine uyuyor.

**Sıradaki (karar bekliyor):** zamanlayıcı, gerçek e-posta (`smtp`), WebAssembly denemesi.

**Bilinen sınırlar**

- Başlık, ilk 10 satırdaki en dolu metin satırıdır. Bir başlık boşsa ve ilk veri satırı tamamen metinse veri satırı başlık sanılabilir.

**Denenmeyenler**

- AI skill dosyası ayrı bir AI ile sınanmadı.
