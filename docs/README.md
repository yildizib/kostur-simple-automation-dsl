# Koştur belgeleri

> Durum: 0.1 çalışıyor: kontrol, deneme, debug, çalıştırma, sonradan onay, zamanlama (macOS ve Linux) ve standart kütüphaneler hazır. Gerçek e-posta `Import smtp` ile gönderilir.

Kurulum ve ilk deneme, proje kökünden:

```
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/kostur dene samples/temel/borc-raporu.task
```

Geliştirirken:

| Komut | Ne yapar? |
|---|---|
| `sh checks/setup.sh` | `.venv` ortamını hazırlar; bağımlılık değişince yeniden çalıştırın |
| `.venv/bin/pytest` | bütün testler |
| `.venv/bin/python checks/run_tests.py tests/test_samples.py::test_sample` | bütün örnek görevler, her biri ayrı satırda |
| `.venv/bin/python -m build` | paketi `dist/` klasörüne üretir |
| `.venv/bin/python checks/run_tests.py tests/installed_package.py` | paketi temiz ortama kurup dener; internet ister |
| `.venv/bin/python checks/run_coverage.py 80` | testlerin kapsamı |

Bütün kontrollerin komutları `.devflow/config.yml` dosyasındadır.

| Belge | Kime? | İçinde ne var? |
|---|---|---|
| [dil/spec.md](dil/spec.md) | yorumlayıcıyı yazan | gramer, AST, tipler, fiil davranışı, hata kodları, uyum testleri; İngilizce, **bağlayıcı kaynak** |
| [dil/spec_tr.md](dil/spec_tr.md) | yorumlayıcıyı yazan | `spec.md` belgesinin Türkçe çevirisi |
| [dil/tanim.md](dil/tanim.md) | herkes | dilin anlatımı: kurallar, değerler, çalışma biçimi |
| [dil/fiiller.md](dil/fiiller.md) | herkes | çekirdekteki 13 fiilin yazılışı ve davranışı |
| [dil/kutuphaneler.md](dil/kutuphaneler.md) | kütüphane yazan | `Import`, `Step`, `File`, `Native`; hazır kütüphaneler |
| [dil/hatalar.md](dil/hatalar.md) | herkes | hata mesajları ve çözümleri |
| [dil/ornekler.md](dil/ornekler.md) | herkes | beş örnek: rapor, e-posta, birleşik iş, kendi kütüphanen, maskeleme |
| [../libs/](../libs/README.md) | kütüphane yazan | standart kütüphaneler ve yenisini ekleme |
| [../samples/](../samples/README.md) | herkes | çalıştırılabilir örnekler, kategorilere ayrılmış |
| [skills/writing-kostur-tasks/SKILL.md](skills/writing-kostur-tasks/SKILL.md) | AI | görev yazmak için tek başına yeterli özet |
| [superpowers/specs/](superpowers/specs/) | dili geliştiren | yorumlayıcının tasarımı |
| [superpowers/plans/](superpowers/plans/) | dili geliştiren | uygulama planları |
| [MEMORY.md](MEMORY.md) | herkes | geçerli kararlar ve nedenleri |
| [SESSIONS.md](SESSIONS.md) | herkes | oturum notları |

Dil değişince önce `spec.md`, sonra `spec_tr.md`, `tanim.md`, `fiiller.md`, `kutuphaneler.md` ve `SKILL.md` güncellenir.

Skill'i Claude Code'da kullanmak için `skills/writing-kostur-tasks` klasörünü projenin `.claude/skills/` klasörüne kopyalayın.
