# Error guide

Both people and AI read the error message. That is why every message line names the problem and, where possible, the fix:

```
Satır 9: 'Müsteri' sütunu yok. 'Müşteri' mi demek istediniz? Olanlar: Müşteri, Tutar, E-posta
```

The program's messages are still Turkish; E08 makes them English. The tables below quote them as they are printed today.
Every message ends with a code (`[K301]`). All codes: [spec.md](spec.md), section 15.
The most common ones follow.

## Found before the work starts (`kontrol`)

| Message | Cause | Fix |
|---|---|---|
| `'Delete' diye bir adım yok.` | a word that is neither in the core nor in an imported library | pick a verb from the list |
| `'Email' tanınmıyor. Import email ekleyin.` | the library is not imported | add it to the `Import` line |
| `'.xlsx' tanınmıyor. Import excel ekleyin.` | no library for the file type | add it to the `Import` line |
| `When satırı anlaşılmadı: ...` | the time does not fit one of the four patterns | write one of the patterns in the message, for example `every Monday at 09:00` |
| `Email için 'subject' eksik.` | a field is not written | add the missing field below the step |
| `Total şöyle yazılır: Total <column> by <column>` | a line that does not fit the pattern | use the pattern shown |
| `'X' sütunu yok.` | the name is wrong, or the column was dropped after `Total` | get the name with `kostur sutunlar`; add it to the `by` list |
| `'X' sütununda tarih var, ama sayı ile karşılaştırılıyor.` | wrong operator or value | `before`/`after` for dates, `over`/`under` for numbers |
| `'X' sütununda karışık tipler var.` | a number and a text together in Excel | fix the named line in Excel |
| `'1.250,50' görevde böyle yazılmaz. 1250.50 yazın.` | Turkish number format | a point for the decimal |
| `'X' için izin yok. Use satırına ekleyin.` | the file or `Email` is not permitted | add it to `Use` if the person approves |
| `Email için onay satırı gerekli.` | `Ask me` is missing | `Ask me before Email` |
| `'X' görevin okuduğu dosya, üzerine yazılamaz.` | `Save` writes to the source | give another file name |
| `'X' sütunu zaten var.` | `Add` or `Choose` uses an existing name | give a new name |
| `Choose son satırı otherwise olmalı.` | there is no default value | add `"..." otherwise` |
| `'Step' yalnızca .lib dosyasında kullanılır.` | a library word in a task | move the definition to a `.lib` file |
| `Satır 12 (tahsilat.lib, satır 8): ...` | the error is inside the library | look at the fields in the call first, then at the `.lib` file |

## Found while computing

These depend on the data. The task stops before any file is written or any e-mail is prepared.

| Message | Fix |
|---|---|
| `musteriler.xlsx içinde 'M2' iki kez geçiyor.` | fix the duplicate record in Excel |
| `'Müşteri' için 'Demir Ltd' iki satırda var.` (`once per`) | first combine with `Total ... by Müşteri, E-posta` |
| `Bazı satırlarda 'E-posta' boş.` | `Problem E-posta is empty: skip and tell me` |
| `Excel'de 17. satırda #N/A var.` | fix the cell in Excel |
| `17. satırda sıfıra bölünüyor.` | first `Remove <column> is 0` |
| `'Kalem' sütunu, 3. satır: metin 40000 karakter; bir Excel hücresine en çok 32767 karakter sığar.` (K503) | shorten the text, or limit the rows that are joined with `Keep`; the file was not written |

## Real sending (`smtp`)

| Message | What happened? | Fix |
|---|---|---|
| `Email gönderilemez: ayar dosyası yok. ...` | nothing was done | put `eposta.toml` in the task folder: [kutuphaneler.md](kutuphaneler.md) |
| `Email gönderilemez: ... için şifre bulunamadı. ...` | nothing was done | add the password to the Keychain with the command in the message |
| `Email durdu: ... bağlantı koptu, ulaşıp ulaşmadığı bilinmiyor ...` | the earlier records were sent | before running again, check whether the last person was reached |

## Later approval and scheduling

With none of these errors is the content that waits for approval applied.

| Code | What happened? | Fix |
|---|---|---|
| K510 | the task or a library it uses changed after the preparation | prepare again with `kostur hazirla` |
| K511 | the file that stores what is waiting cannot be read | prepare again with `kostur hazirla` |
| K512 | another `kostur` is running in the same folder | wait for it to finish; an approval question may have been left open |
| K503 (`zamanla`) | the system did not accept the schedule | remove the cause named in the message and try again |

## Notices

They do not stop the task; they are listed at the end with `!`:

- `musteriler.xlsx içinde bulunamadı: M5`
- `'E-posta' boş, atlandı: <kayıt>`
- `sunucu <adres> adresini kabul etmedi: ...` (`smtp`; tried again at the next run)
- `2 kayda daha önce gönderilmiş, tekrar gönderilmedi`
