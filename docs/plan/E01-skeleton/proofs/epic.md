# E01 skeleton: proof

Written by `devflow epic verify` on 2027-01-01. It is never edited by hand.

Fingerprint: 8762f17166e84d5e9315f7d33af015d6d293b26d

## Criteria

| Criterion | What it shows | Tests | Result |
|---|---|---|---|
| E01-T01-C1 | Test komutu her test için `passed`, `failed` ya da `skipped` ile başlayan bir satır yazar. | tests/test_checks.py::test_e01_t01_c1_one_line_per_test | green |
| E01-T01-C2 | Bir test başarısızsa ya da hiç test bulunamazsa komut hata koduyla biter. | tests/test_checks.py::test_e01_t01_c2_exit_code[all pass]<br>tests/test_checks.py::test_e01_t01_c2_exit_code[one fails]<br>tests/test_checks.py::test_e01_t01_c2_exit_code[file does not load]<br>tests/test_checks.py::test_e01_t01_c2_exit_code[no test] | green |
| E01-T01-C3 | `kostur` paketi `kostur_libs` paketini hiçbir yerde import etmez; `architecture` kontrolü bunu denetler. | tests/test_checks.py::test_e01_t01_c3_architecture_forbids_libs_in_the_core[-False]<br>tests/test_checks.py::test_e01_t01_c3_architecture_forbids_libs_in_the_core[import kostur_libs-True]<br>tests/test_checks.py::test_e01_t01_c3_architecture_forbids_libs_in_the_core[from kostur_libs.csv import driver-True] | green |
| E01-T02-C1 | `lint`, `unused_imports` ve `compile` komutları bugünkü kodda hatasız biter. | tests/test_checks.py::test_e01_t02_c1_the_code_of_today_is_clean[format]<br>tests/test_checks.py::test_e01_t02_c1_the_code_of_today_is_clean[lint]<br>tests/test_checks.py::test_e01_t02_c1_the_code_of_today_is_clean[unused_imports]<br>tests/test_checks.py::test_e01_t02_c1_the_code_of_today_is_clean[compile] | green |
| E01-T02-C2 | Kullanılmayan bir import eklenen dosyada `unused_imports` komutu hata koduyla biter. | tests/test_checks.py::test_e01_t02_c2_an_unused_import_is_found[kostur/run_x.py]<br>tests/test_checks.py::test_e01_t02_c2_an_unused_import_is_found[libs/csv/x.py]<br>tests/test_checks.py::test_e01_t02_c2_an_unused_import_is_found[checks/x.py]<br>tests/test_checks.py::test_e01_t02_c2_an_unused_import_is_found[tests/test_x.py] | green |
| E01-T02-C3 | Değişen dosyaların satır kapsamı eşiğin altındaysa `coverage` komutu hata koduyla biter. | tests/test_checks.py::test_e01_t02_c3_coverage_of_the_changed_files[below]<br>tests/test_checks.py::test_e01_t02_c3_coverage_of_the_changed_files[at the threshold]<br>tests/test_checks.py::test_e01_t02_c3_coverage_of_the_changed_files[other file is low]<br>tests/test_checks.py::test_e01_t02_c3_coverage_of_the_changed_files[never imported]<br>tests/test_checks.py::test_e01_t02_c3_coverage_of_the_changed_files[nothing measured]<br>tests/test_checks.py::test_e01_t02_c3_coverage_of_the_changed_files[whole project]<br>tests/test_checks.py::test_e01_t02_c3_a_failing_test_fails_the_coverage | green |
| E01-T02-C4 | `dependency_scan` komutu projenin çalışma bağımlılıklarını tarar ve bilinen bir açık bulursa hata koduyla biter. | tests/test_checks.py::test_e01_t02_c4_a_known_hole_in_a_runtime_dependency[holes-True]<br>tests/test_checks.py::test_e01_t02_c4_a_known_hole_in_a_runtime_dependency[clean-False] | green |
| E01-T03-C1 | `build` komutu wheel dosyasını üretir ve bütün standart kütüphanelerin `.lib` dosyaları içindedir. | tests/test_checks.py::test_e01_t03_c1_the_wheel_holds_every_standard_library | green |
| E01-T03-C2 [epic] | Paket temiz ortama kurulur; Excel'den okuyup müşteri başına toplayan ve taslak e-posta yazan görev beklenen `giden.csv` dosyasını üretir. | tests/installed_package.py::test_e01_t03_c2_from_excel_to_the_draft_of_an_email | green |
| E01-T03-C3 | `functional` komutu bütün örnek görevleri çalıştırır ve her birinin sonucunu ayrı satırda yazar. | tests/test_checks.py::test_e01_t03_c3_one_line_for_every_sample | green |
| E01-C1 [epic] | Paket temiz bir ortama kurulunca Excel okuyan, toplayan ve e-posta taslağı yazan bir görev baştan sona doğru sonuç verir. |  | empty |
| E01-C2 [epic] | `.devflow/config.yml` içindeki her kontrolün ya çalışan bir komutu ya da neden geçerli olmadığının yazılı gerekçesi vardır. |  | empty |

## Checks

| Check | Result |
|---|---|
| setup | passed |
| format | passed |
| lint | passed |
| unused_imports | passed |
| compile | passed |
| build | passed |
| tests | passed |
| architecture | passed |
| functional | passed |
| screen | not applicable: a command-line tool has no screens |
| end_to_end | passed |
| coverage | passed |
| dependency_scan | passed |

## Result

not verified: E01-C1 [epic] is empty, E01-C2 [epic] is empty

## Demo

How to start it, on a clean copy of the epic:

1. `git switch epic/E01-skeleton`; the code has the fingerprint 8762f17166e84d5e9315f7d33af015d6d293b26d.
2. Set it up: `sh checks/setup.sh`
3. Build it: `.venv/bin/python -m build`
4. Run the whole suite: `.venv/bin/python checks/run_tests.py tests/installed_package.py`

What was tried, for each criterion that shows the epic as a whole:

- E01-T03-C2 [epic]: Paket temiz ortama kurulur; Excel'den okuyup müşteri başına toplayan ve taslak e-posta yazan görev beklenen `giden.csv` dosyasını üretir.: green
  - `tests/installed_package.py::test_e01_t03_c2_from_excel_to_the_draft_of_an_email`
- E01-C1 [epic]: Paket temiz bir ortama kurulunca Excel okuyan, toplayan ve e-posta taslağı yazan bir görev baştan sona doğru sonuç verir.: empty
- E01-C2 [epic]: `.devflow/config.yml` içindeki her kontrolün ya çalışan bir komutu ya da neden geçerli olmadığının yazılı gerekçesi vardır.: empty

What came out:

- setup: passed
- format: passed
- lint: passed
- unused_imports: passed
- compile: passed
- build: passed
- tests: passed
- architecture: passed
- functional: passed
- screen: not applicable: a command-line tool has no screens
- end_to_end: passed
- coverage: passed
- dependency_scan: passed
- coverage of the changed code: the command passed with a threshold of 80% and 25 changed files

The review of the epic is not complete: the review has open findings: No test carries the ID of the epic criteria E01-C1 and E01-C2, so epic verify finds no proof for them; docs/coding-standards.md says that no test leaves the machine, but tests/installed_package.py downloads openpyxl. Say of each whether it is fixed or a debt, with `devflow epic review finding fixed <what>` or `... finding debt <what>`.
