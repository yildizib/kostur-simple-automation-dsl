"""`smtp` driver: really sends (spec 18.7)."""
import os
import re
import smtplib
import ssl
import subprocess
import sys
import tomllib
from email.headerregistry import Address
from email.message import EmailMessage
from email.utils import localtime, make_msgid, parseaddr

from kostur.drivers import Driver, DriverFault

from ..email import driver as outbox

SETTINGS = "eposta.toml"
PASSWORD = "KOSTUR_SMTP_SIFRE"
PORTS = {"starttls": 587, "ssl": 465}
TIMEOUT = 30
_TYPES = {"sunucu": str, "port": int, "guvenlik": str, "kullanici": str, "gonderen": str}
_ADDRESS = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*")


def _fault(message):
    return DriverFault("K503", message)


# Settings

def read_settings(folder):
    if not folder.exists(SETTINGS):
        raise _fault(f"ayar dosyası yok. Görev klasöründe {SETTINGS} oluşturun; sunucu ve gonderen yazılmalı")
    try:
        found = tomllib.loads(folder.read_bytes(SETTINGS).decode("utf-8-sig"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise _fault(f"{SETTINGS} okunamıyor: {error}") from None
    if {"sifre", "şifre", "password"} & set(found):
        raise _fault(f"şifre {SETTINGS} dosyasına yazılmaz; o satırı silin ve şifreyi Anahtar Zinciri'ne ekleyin")
    for name, value in found.items():
        if name not in _TYPES:
            raise _fault(f"{SETTINGS} içinde bilinmeyen alan: {name}. Alanlar: {', '.join(_TYPES)}")
        if type(value) is not _TYPES[name] or value == "":
            raise _fault(f"{SETTINGS} içinde {name} {'tam sayı' if _TYPES[name] is int else 'tırnak içinde metin'} olmalı")
    for name in ("sunucu", "gonderen"):
        if name not in found:
            raise _fault(f"{SETTINGS} içinde {name} yok")
    security = found.setdefault("guvenlik", "starttls")
    if security not in PORTS:
        raise _fault(f"{SETTINGS} içinde guvenlik starttls ya da ssl olmalı")
    if not 0 < found.setdefault("port", PORTS[security]) < 65536:
        raise _fault(f"{SETTINGS} içinde port geçersiz: {found['port']}")
    if not re.fullmatch(r"[A-Za-z0-9.-]+", found["sunucu"]):
        raise _fault(f"{SETTINGS} içinde sunucu geçersiz: {found['sunucu']}")
    if not _ADDRESS.fullmatch(parseaddr(found["gonderen"])[1]):
        raise _fault(f"{SETTINGS} içinde gonderen geçerli bir adres değil: {found['gonderen']}")
    return found


def _keychain(server, user):
    """The password from the macOS Keychain, or None. macOS may ask the user for access."""
    if sys.platform != "darwin":
        return None
    try:
        done = subprocess.run(["/usr/bin/security", "find-generic-password", "-s", f"kostur-{server}", "-a", user, "-w"],
                              capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout.rstrip("\n") if done.returncode == 0 else None


def find_password(server, user):
    password = os.environ.get(PASSWORD) or _keychain(server, user)
    if not password:
        how = (f"Eklemek için: security add-generic-password -s kostur-{server} -a {user} -w" if sys.platform == "darwin"
               else f"{PASSWORD} ortam değişkenine yazın")
        raise _fault(f"{user} için şifre bulunamadı. {how}")
    return password


# Sending

class Session:
    """Connects at the first message and keeps the connection for the rest."""

    def __init__(self, settings, password):
        self.settings, self._password, self._server = settings, password, None
        name, self.address = parseaddr(settings["gonderen"])
        self.sender = Address(name, addr_spec=self.address)
        self.note = f"gerçek gönderim, {settings['sunucu']} üzerinden, gönderen {self.address}"

    def _connect(self):
        host, port, context = self.settings["sunucu"], self.settings["port"], ssl.create_default_context()
        options = {"timeout": TIMEOUT, "local_hostname": "[127.0.0.1]"}  # does not reveal the computer's name
        if self.settings["guvenlik"] == "ssl":
            server = smtplib.SMTP_SSL(host, port, context=context, **options)
        else:
            server = smtplib.SMTP(host, port, **options)
        try:
            if self.settings["guvenlik"] == "starttls":
                server.starttls(context=context)
            if self._password is not None:
                server.login(self.settings["kullanici"], self._password)
        except BaseException:
            server.close()
            raise
        return server

    def server(self):
        if self._server is None:
            host = self.settings["sunucu"]
            try:
                self._server = self._connect()
            except smtplib.SMTPAuthenticationError:
                raise _fault(f"{host} kullanıcı adını ya da şifreyi kabul etmedi") from None
            except smtplib.SMTPNotSupportedError:
                raise _fault(f"{host} istenen güvenli bağlantıyı ya da oturum açmayı desteklemiyor") from None
            except ssl.SSLError as error:
                raise _fault(f"{host} ile güvenli bağlantı kurulamadı: {error.reason or error}") from None
            except (OSError, smtplib.SMTPException) as error:
                raise _fault(f"{host}:{self.settings['port']} sunucusuna bağlanılamadı: {error}") from None
        return self._server

    def close(self):
        if self._server is not None:
            try:
                self._server.quit()
            except (OSError, smtplib.SMTPException):
                self._server.close()
            self._server = None


def prepare(context):
    settings = read_settings(context.folder)
    user = settings.get("kullanici")
    return Session(settings, find_password(settings["sunucu"], user) if user else None)


def build(fields, session):
    message = EmailMessage()
    message["From"] = session.sender
    message["To"] = fields["to"]
    message["Subject"] = fields["subject"]
    message["Date"] = localtime()
    message["Message-ID"] = make_msgid(domain=session.address.split("@")[1])
    message.set_content(fields["body"])
    return message


def validate(fields):
    problem = outbox.validate(fields)
    if problem is None and not _ADDRESS.fullmatch(fields["to"]):
        return f"geçersiz adres: {fields['to']!r}"
    return problem


def send(fields, context):
    session, to = context.session, fields["to"]
    message = build(fields, session)
    server = session.server()
    try:
        server.send_message(message, from_addr=session.address, to_addrs=[to])
    except smtplib.SMTPRecipientsRefused as error:
        code, text = error.recipients[to]
        raise DriverFault("B04", f"sunucu {to} adresini kabul etmedi: {code} {text.decode('utf-8', 'replace')}") from None
    except smtplib.SMTPResponseException as error:
        text = error.smtp_error.decode("utf-8", "replace") if isinstance(error.smtp_error, bytes) else error.smtp_error
        raise _fault(f"sunucu {to} iletisini reddetti: {error.smtp_code} {text}") from None
    except (OSError, smtplib.SMTPException) as error:
        raise _fault(f"{to} iletisi gönderilirken bağlantı koptu, ulaşıp ulaşmadığı bilinmiyor: {error}") from None


DRIVER = Driver("smtp", params=outbox.DRIVER.params, validate=validate, prepare=prepare, send=send)
