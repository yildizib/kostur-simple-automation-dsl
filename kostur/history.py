"""What was sent before (spec 13.3)."""
import json
from datetime import date

from .errors import Fault
from .evaluate import describe

PATH = ".kostur/gonderilen.json"


def identity_of(title, step):
    first = next(iter(step.values.values()), "")
    return " | ".join([title, step.word, describe(first), str(step.once_per or ""), "taslak" if step.driver.drafts else "gerçek"])


def sent_notice(keys):
    return f"Daha önce gönderildi, atlandı: {len(keys)} kayıt ({', '.join(keys[:5])})"


class History:
    """Read when first needed; a missing file is an empty history, a corrupt one is an error."""

    def __init__(self, folder):
        self.folder, self._sent = folder, None

    @property
    def sent(self):
        if self._sent is None:
            self._sent = self._read() if self.folder.exists(PATH) else {}
        return self._sent

    def _read(self):
        try:
            data = json.loads(self.folder.read_bytes(PATH).decode("utf-8"))
            return {identity: {key: date.fromisoformat(day) for key, day in keys.items()} for identity, keys in data.items()}
        except (OSError, ValueError, AttributeError, TypeError):
            raise Fault("K506", f"Gönderim geçmişi okunamıyor: {PATH}. "
                                "Herkese yeniden göndermemek için duruldu; dosyayı düzeltin.") from None

    def last(self, identity, key):
        return self.sent.get(identity, {}).get(key)

    def already_sent(self, identity, key, today, every_days):
        """The rule of 13.2 step 5."""
        last = self.last(identity, key)
        return bool(last) and (every_days is None or (today - last).days < every_days)

    def record(self, identity, key, day):
        self.sent.setdefault(identity, {})[key] = day
        data = {i: {k: d.isoformat() for k, d in keys.items()} for i, keys in self.sent.items()}
        self.folder.write_bytes(PATH, json.dumps(data, ensure_ascii=False, indent=1).encode("utf-8"))
