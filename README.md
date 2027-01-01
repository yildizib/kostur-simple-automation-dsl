# Koştur

[![CI](https://github.com/yildizib/kostur-simple-automation-dsl/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/yildizib/kostur-simple-automation-dsl/actions/workflows/ci.yml)

**Türkçe** · [English](#english)

Koştur, tekrar eden ofis işleri için okunabilir bir otomasyon dilidir. **Görevi yapay zekâ yazar, programlama bilmeyen biri okuyup onaylar.**

Excel ve CSV dosyalarını süzer, birleştirir, toplar; rapor kaydeder, onayınızı alarak e-posta gönderir.

## Nasıl görünür?

```
Unpaid total by customer

Use      faturalar.xlsx, borclar.xlsx

Do
  Open   faturalar.xlsx
  Keep   Ödendi is no
  Total  Tutar by Müşteri Kodu as Tutar
  Sort   by Tutar, highest first
  Save   as borclar.xlsx
```

Faturaları açar, ödenmemişleri bırakır, müşteri başına toplar, büyükten küçüğe sıralar ve kaydeder.

## Neden güvenli?

- **Dokunabildiği her şey yazılıdır.** `Use` satırında olmayan dosyaya ya da e-postaya erişemez.
- **Önce denersiniz.** `try` sonucu gösterir, hiçbir şeyi değiştirmez.
- **E-posta sormadan gitmez**, görevin kendisi sınırıyla birlikte `Send without asking` demedikçe. Var olan bir dosyanın üzerine yazmadan önce de sorar.
- **Aynı kişiye iki kez yazmaz.** `once per` kullanan görevler kime gönderildiğini hatırlar.

## Kurulum

Python 3.11 ya da üstü gerekir. Tek satırla (macOS, Linux):

```
curl -fsSL https://raw.githubusercontent.com/yildizib/kostur-simple-automation-dsl/main/install.sh | sh
```

Örneklerle birlikte, kaynak koddan:

```
git clone https://github.com/yildizib/kostur-simple-automation-dsl.git
cd kostur-simple-automation-dsl
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/kostur try samples/en/basics/debt-report.task
```

## Komutlar

| Komut | Ne yapar? |
|---|---|
| `kostur check` | görevdeki hataları bulur |
| `kostur explain` | görevi İngilizce cümlelerle anlatır |
| `kostur try` | hiçbir şeyi değiştirmeden dener |
| `kostur run` | çalıştırır, gerektiğinde sorar |
| `kostur prepare`, `kostur approve` | şimdi hazırlar, onayı sonra alır |
| `kostur schedule` | hazırlığı `When` satırındaki saatte yaptırır |

## Durum

Sürüm 0.1, geliştirme sürüyor. macOS ve Linux'ta çalışır; Windows henüz desteklenmiyor. Zamanlama Linux'ta gerçek `systemd` ile denendi, macOS'ta
kendiliğinden başlama henüz doğrulanmadı. Gerçek bir posta sunucusuyla gönderim de henüz denenmedi.

Devamı: [belgeler](docs/README.md) · [dilin tanımı](docs/language/overview.md) · [örnekler](samples/README.md) · [AI için skill dosyası](docs/skills/writing-kostur-tasks/SKILL.md) · [0.1'den 0.2'ye geçiş: eski ve yeni adlar](docs/release-notes/0.2.0.md)

---

## English

Koştur (Turkish for "make it run") is a readable automation language for repetitive office work. **AI writes the task; someone who does not program reads
and approves it.**

It filters, joins and totals Excel and CSV files, saves reports, and sends e-mail once you approve. The keywords are English; column names and data can be in
any language. Command names and the messages of the program are in English; sample and library names follow in 0.2.0.

The example above opens the invoices, keeps the unpaid ones, totals them per customer, sorts them from highest to lowest and saves the result.

### Why it is safe

- **Everything it can touch is written down.** A file or e-mail that is not on the `Use` line is out of reach.
- **You try it first.** `try` shows the result and changes nothing.
- **No e-mail goes out without asking**, unless the task itself says `Send without asking`, with a limit. It also asks before it overwrites a file.
- **It does not write to the same person twice.** Tasks with `once per` remember who was sent to.

### Install

Requires Python 3.11 or later. In one line (macOS, Linux):

```
curl -fsSL https://raw.githubusercontent.com/yildizib/kostur-simple-automation-dsl/main/install.sh | sh
```

From source, with the samples:

```
git clone https://github.com/yildizib/kostur-simple-automation-dsl.git
cd kostur-simple-automation-dsl
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/kostur try samples/en/basics/debt-report.task
```

### Commands

| Command | What it does |
|---|---|
| `kostur check` | checks a task for errors |
| `kostur explain` | explains a task in English sentences |
| `kostur try` | dry run, changes nothing |
| `kostur run` | runs the task and asks where needed |
| `kostur prepare`, `kostur approve` | prepare now, approve later |
| `kostur schedule` | prepares the task at the time on its `When` line |

### Status

Version 0.1, in development. Works on macOS and Linux; Windows is not supported yet. Scheduling was tried with a real `systemd` on Linux; on macOS, starting
on schedule is not confirmed yet. Sending through a real mail server has not been tried yet either.

More: [language specification](docs/language/spec.md) (English) · [samples](samples/README.md) (Turkish) · [from 0.1 to 0.2: old and new names](docs/release-notes/0.2.0.md)

## Lisans / License

[Apache License 2.0](LICENSE) · Copyright 2026 ibrahim YILDIZ
