"""What a task does to the outside world; built by the engine, applied by runner.py (spec 12, 13)."""
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SaveEffect:
    file: str
    table: Any
    place: tuple  # (line, where)

    def title(self):
        return f"{self.file} dosyasına {len(self.table.rows)} satır yazılacak"


@dataclass(frozen=True)
class Message:
    fields: Any
    key: str | None
    origin: str


@dataclass(frozen=True)
class SendEffect:
    word: str
    driver: Any
    messages: tuple
    identity: str
    place: tuple

    def title(self):
        if self.driver.drafts:
            return f"{self.word}: {len(self.messages)} taslak yazılacak"
        return f"{self.word}: {len(self.messages)} kayıt gönderilecek"
