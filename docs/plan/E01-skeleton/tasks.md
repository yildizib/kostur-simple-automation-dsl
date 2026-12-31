# E01 skeleton: tasks

## T01 test-command
status: completed | issue: github#4 | branch: feature/E01-T01-test-command | pr: #5 (8454e89) | depends: none
Goal: devflow testleri kendi komutuyla çalıştırır ve her testin sonucunu tek tek görür.
- [x] E01-T01-C1: Test komutu her test için `passed`, `failed` ya da `skipped` ile başlayan bir satır yazar.
- [x] E01-T01-C2: Bir test başarısızsa ya da hiç test bulunamazsa komut hata koduyla biter.
- [x] E01-T01-C3: `kostur` paketi `kostur_libs` paketini hiçbir yerde import etmez; `architecture` kontrolü bunu denetler.
Out of scope: Testleri hızlandırmak ya da yeniden düzenlemek.
Documents: `AGENTS.md`

## T02 code-checks
status: completed | issue: github#6 | branch: feature/E01-T02-code-checks | pr: #7 (8fa6a4c) | depends: T01
Goal: Hatalı, kullanılmayan ya da güvenlik açığı bilinen kod ve bağımlılık birleştirmeden önce görülür.
- [x] E01-T02-C1: `lint`, `unused_imports` ve `compile` komutları bugünkü kodda hatasız biter.
- [x] E01-T02-C2: Kullanılmayan bir import eklenen dosyada `unused_imports` komutu hata koduyla biter.
- [x] E01-T02-C3: Değişen dosyaların satır kapsamı eşiğin altındaysa `coverage` komutu hata koduyla biter.
- [x] E01-T02-C4: `dependency_scan` komutu projenin çalışma bağımlılıklarını tarar ve bilinen bir açık bulursa hata koduyla biter.
Out of scope: Kodu otomatik biçimlendirmek; tip denetleyicisi.
Documents: `docs/coding-standards.md`

## T03 installed-package
status: completed | issue: github#8 | branch: feature/E01-T03-installed-package | pr: #9 (0730d88) | depends: T02
Goal: Kullanıcının kuracağı paket, kaynak kod olmadan temiz bir ortamda çalışır.
- [x] E01-T03-C1: `build` komutu wheel dosyasını üretir ve bütün standart kütüphanelerin `.lib` dosyaları içindedir.
- [ ] E01-T03-C2 [epic]: Paket temiz ortama kurulur; Excel'den okuyup müşteri başına toplayan ve taslak e-posta yazan görev beklenen `giden.csv` dosyasını üretir.
- [x] E01-T03-C3: `functional` komutu bütün örnek görevleri çalıştırır ve her birinin sonucunu ayrı satırda yazar.
Out of scope: PyPI yayını; sürümde derlenmiş dosya dağıtmak.
Documents: `docs/README.md`

## T04 epic-proof
status: completed | issue: github#10 | branch: feature/E01-T04-epic-proof | pr: #11 (fe4fe5d) | depends: T03
Goal: E01'in kendi maddelerinin her birini bir test kanıtlar.
- [x] E01-T04-C1: `.devflow/config.yml` içindeki bir kontrolün ne komutu ne gerekçesi varsa test başarısız olur.
- [ ] E01-T04-C2 [epic]: Kurulu paket testi `E01-C1` maddesinin kanıtı olarak görünür.
Out of scope: `docs/coding-standards.md`; Koştur'un davranışı.
Documents: `AGENTS.md`
