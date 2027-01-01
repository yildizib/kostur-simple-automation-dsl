"""`smtp` driver: really sends (spec 18.3)."""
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

from kostur.drivers import Driver, DriverFault, Unclear

SETTINGS = "email.toml"
PASSWORD = "KOSTUR_SMTP_PASSWORD"
PORTS = {"starttls": 587, "ssl": 465}
TIMEOUT = 30
_TYPES = {"server": str, "port": int, "security": str, "user": str, "sender": str}
_ADDRESS = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*")


def _fault(message):
    return DriverFault("K503", message)


# Settings

def read_settings(folder):
    if not folder.exists(SETTINGS):
        raise _fault(f"settings file is missing. Create {SETTINGS} in the task folder; it must name the server and the sender")
    try:
        found = tomllib.loads(folder.read_bytes(SETTINGS).decode("utf-8-sig"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise _fault(f"{SETTINGS} cannot be read: {error}") from None
    if {"password", "sifre", "şifre"} & set(found):
        raise _fault(f"the password is never written in {SETTINGS}; delete that line and add the password to the Keychain")
    for name, value in found.items():
        if name not in _TYPES:
            raise _fault(f"{SETTINGS} has an unknown setting: {name}. Settings: {', '.join(_TYPES)}")
        if type(value) is not _TYPES[name] or value == "":
            raise _fault(f"in {SETTINGS} {name} must be {'a whole number' if _TYPES[name] is int else 'text in quotes'}")
    for name in ("server", "sender"):
        if name not in found:
            raise _fault(f"{SETTINGS} has no {name}")
    security = found.setdefault("security", "starttls")
    if security not in PORTS:
        raise _fault(f"in {SETTINGS} security must be starttls or ssl")
    if not 0 < found.setdefault("port", PORTS[security]) < 65536:
        raise _fault(f"in {SETTINGS} port is not valid: {found['port']}")
    if not re.fullmatch(r"[A-Za-z0-9.-]+", found["server"]):
        raise _fault(f"in {SETTINGS} server is not valid: {found['server']}")
    if not _ADDRESS.fullmatch(parseaddr(found["sender"])[1]):
        raise _fault(f"in {SETTINGS} sender is not a valid address: {found['sender']}")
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
        how = (f"To add it: security add-generic-password -s kostur-{server} -a {user} -w" if sys.platform == "darwin"
               else f"set the environment variable {PASSWORD}")
        raise _fault(f"no password found for {user}. {how}")
    return password


# Sending

class Session:
    """Connects at the first message and keeps the connection for the rest."""

    def __init__(self, settings, password):
        self.settings, self._password, self._server = settings, password, None
        name, self.address = parseaddr(settings["sender"])
        self.sender = Address(name, addr_spec=self.address)
        self.note = f"real sending, through {settings['server']}, sender {self.address}"

    def _connect(self):
        host, port, context = self.settings["server"], self.settings["port"], ssl.create_default_context()
        options = {"timeout": TIMEOUT, "local_hostname": "[127.0.0.1]"}  # does not reveal the computer's name
        if self.settings["security"] == "ssl":
            server = smtplib.SMTP_SSL(host, port, context=context, **options)
        else:
            server = smtplib.SMTP(host, port, **options)
        try:
            if self.settings["security"] == "starttls":
                server.starttls(context=context)
            if self._password is not None:
                server.login(self.settings["user"], self._password)
        except BaseException:
            server.close()
            raise
        return server

    def server(self):
        if self._server is None:
            host = self.settings["server"]
            try:
                self._server = self._connect()
            except smtplib.SMTPAuthenticationError:
                raise _fault(f"{host} did not accept the user name or the password") from None
            except smtplib.SMTPNotSupportedError:
                raise _fault(f"{host} does not support the secure connection or the login that was asked for") from None
            except ssl.SSLError as error:
                raise _fault(f"no secure connection to {host}: {error.reason or error}") from None
            except (OSError, smtplib.SMTPException) as error:
                raise _fault(f"cannot connect to the server {host}:{self.settings['port']}: {error}") from None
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
    user = settings.get("user")
    return Session(settings, find_password(settings["server"], user) if user else None)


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
    if not _ADDRESS.fullmatch(fields["to"]):
        return f"not a valid address: {fields['to']!r}"
    if len(fields["subject"].splitlines()) > 1:
        return "the subject must be one line"
    return None


def send(fields, context):
    session, to = context.session, fields["to"]
    message = build(fields, session)
    server = session.server()
    try:
        server.send_message(message, from_addr=session.address, to_addrs=[to])
    except smtplib.SMTPRecipientsRefused as error:
        code, text = error.recipients[to]
        raise DriverFault("B04", f"the server did not accept the address {to}: {code} {text.decode('utf-8', 'replace')}") from None
    except smtplib.SMTPResponseException as error:
        text = error.smtp_error.decode("utf-8", "replace") if isinstance(error.smtp_error, bytes) else error.smtp_error
        if error.smtp_code < 400:  # not a refusal, so the message may have been taken
            raise Unclear("K503", f"the answer of the server for {to} is not understood; it is not known whether it arrived: "
                                  f"{error.smtp_code} {text}") from None
        raise _fault(f"the server refused the message to {to}: {error.smtp_code} {text}") from None
    except (OSError, smtplib.SMTPException) as error:
        raise Unclear("K503", f"the connection dropped while sending to {to}; it is not known whether it arrived: {error}") from None


DRIVER = Driver("smtp", params={"to": "text", "subject": "text", "body": "text"}, validate=validate, prepare=prepare, send=send)
