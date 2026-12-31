# E01 skeleton: tasks

## T01 test-command
status: in_progress | issue: github#4 | branch: feature/E01-T01-test-command | pr: | depends: none
Goal: devflow testleri kendi komutuyla çalıştırır ve her testin sonucunu tek tek görür.
- [ ] E01-T01-C1: Test komutu her test için `passed`, `failed` ya da `skipped` ile başlayan bir satır yazar.
- [ ] E01-T01-C2: Bir test başarısızsa ya da hiç test bulunamazsa komut hata koduyla biter.
- [ ] E01-T01-C3: `kostur` paketi `kostur_libs` paketini hiçbir yerde import etmez; `architecture` kontrolü bunu denetler.
Out of scope: Testleri hızlandırmak ya da yeniden düzenlemek.
Documents: `AGENTS.md` içindeki test komutu

## T02 code-checks
status: planned | issue: | branch: | pr: | depends: T01
Goal: Hatalı, kullanılmayan ya da güvenlik açığı bilinen kod ve bağımlılık birleştirmeden önce görülür.
- [ ] E01-T02-C1: `lint`, `unused_imports` ve `compile` komutları bugünkü kodda hatasız biter.
- [ ] E01-T02-C2: Kullanılmayan bir import eklenen dosyada `unused_imports` komutu hata koduyla biter.
- [ ] E01-T02-C3: Değişen dosyaların satır kapsamı eşiğin altındaysa `coverage` komutu hata koduyla biter.
- [ ] E01-T02-C4: `dependency_scan` komutu projenin çalışma bağımlılıklarını tarar ve bilinen bir açık bulursa hata koduyla biter.
Out of scope: Kodu otomatik biçimlendirmek; tip denetleyicisi.
Documents: `docs/coding-standards.md`

## T03 installed-package
status: planned | issue: | branch: | pr: | depends: T02
Goal: Kullanıcının kuracağı paket, kaynak kod olmadan temiz bir ortamda çalışır.
- [ ] E01-T03-C1: `build` komutu wheel dosyasını üretir ve bütün standart kütüphanelerin `.lib` dosyaları içindedir.
- [ ] E01-T03-C2 [epic]: Paket temiz ortama kurulur; Excel'den okuyup müşteri başına toplayan ve taslak e-posta yazan görev beklenen `giden.csv` dosyasını üretir.
- [ ] E01-T03-C3: `functional` komutu bütün örnek görevleri çalıştırır ve her birinin sonucunu ayrı satırda yazar.
Out of scope: PyPI yayını; sürümde derlenmiş dosya dağıtmak.
Documents: `docs/README.md` içindeki geliştirici komutları
