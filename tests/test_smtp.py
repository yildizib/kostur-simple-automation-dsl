"""The `smtp` library (spec 18.7). Nothing here leaves this machine."""
import json
import shutil
import ssl
import subprocess
from email import message_from_bytes, policy

import pytest

from kostur.compiler import Host, compile_task, compute_task
from kostur.env import MemoryEnvironment
from kostur.errors import Fault
from kostur.runner import EffectRunner
from kostur_libs import LIBRARIES
from kostur_libs.smtp import driver as smtp
from tests.memory import task
from tests.test_std import DRIVERS

STEPS = 'Open a.csv\nEmail once per ad\n  to adres\n  subject "Hatırlatma: {ad}"\n  body "Sayın {ad},\\nİyi günler."'
PEOPLE = "ad;adres\nIşık;isik@x.com\nCan;can@x.com\n"
HISTORY = ".kostur/gonderilen.json"


@pytest.fixture(autouse=True)
def no_real_secrets(monkeypatch):
    monkeypatch.delenv(smtp.PASSWORD, raising=False)
    monkeypatch.setattr(smtp, "_keychain", lambda server, user: None)


@pytest.fixture(scope="session")
def certificate(tmp_path_factory):
    if not shutil.which("openssl"):
        pytest.skip("openssl yok")
    folder = tmp_path_factory.mktemp("cert")
    (folder / "c.cnf").write_text("[req]\ndistinguished_name=d\nx509_extensions=e\nprompt=no\n[d]\nCN=localhost\n"
                                  "[e]\nsubjectAltName=DNS:localhost\nbasicConstraints=critical,CA:TRUE\n")
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-keyout", folder / "k.pem",
                    "-out", folder / "c.pem", "-config", folder / "c.cnf"], check=True, capture_output=True)
    return folder / "c.pem", folder / "k.pem"


@pytest.fixture
def server(certificate, monkeypatch):
    from tests.smtp_server import SmtpServer
    made, original = [], ssl.create_default_context

    def start(trusted=True, **options):
        made.append(SmtpServer(*certificate, **options))
        if trusted:
            monkeypatch.setattr(ssl, "create_default_context", lambda: original(cafile=certificate[0]))
        monkeypatch.setenv(smtp.PASSWORD, "gizli")
        return made[-1]
    yield start
    for one in made:
        one.close()


def settings(port=587, security="starttls", more='kullanici = "rapor@x.com"'):
    return f'sunucu = "localhost"\nport = {port}\nguvenlik = "{security}"\n{more}\ngonderen = "Muhasebe Şb. <rapor@x.com>"\n'


def folder(text=None, people=PEOPLE):
    files = {"a.csv": people.encode()}
    if text is not None:
        files["eposta.toml"] = text.encode()
    return MemoryEnvironment(files, answers=["e"] * 9)


def run(env, library="smtp", steps=STEPS, use="a.csv, Email"):
    where = Host(env, DRIVERS, LIBRARIES)
    compiled = compile_task(task(steps, f"csv, {library}", use, "Ask me before Email").encode(), where)
    assert compiled.ok, compiled.report.errors
    ctx = compute_task(compiled, where)
    runner = EffectRunner(compiled.program, ctx, env)
    good = runner.apply(ctx.effects)
    return good, [str(d) for d in compiled.report.sorted()], runner.done


@pytest.mark.parametrize("security", ["starttls", "ssl"])
def test_messages_arrive(server, security):
    there = server(implicit=security == "ssl")
    env = folder(settings(there.port, security))
    assert run(env) == (True, [], ["Email: 2 kayıt gönderildi"])
    assert there.connections == 1 and there.plain_logins == 0
    assert "gerçek gönderim, localhost üzerinden, gönderen rapor@x.com" in env.asked[0]
    to, raw = there.messages[0]
    message = message_from_bytes(raw, policy=policy.default)
    assert (to, message["To"], message["Subject"]) == ("isik@x.com", "isik@x.com", "Hatırlatma: Işık")
    assert message["From"] == '"Muhasebe Şb." <rapor@x.com>' or "rapor@x.com" in message["From"]
    assert message.get_content().replace("\r\n", "\n").strip() == "Sayın Işık,\nİyi günler."
    assert run(env)[1][0].endswith("[B05]") and len(there.messages) == 2


def test_wrong_password(server):
    env = folder(settings(server(password="başka").port))
    good, found, done = run(env)
    assert not good and "şifreyi kabul etmedi" in found[0] and not done and "gizli" not in found[0]


def test_untrusted_certificate_gets_no_password(server):
    there = server(trusted=False)
    good, found, _ = run(folder(settings(there.port)))
    assert not good and "güvenli bağlantı kurulamadı" in found[0] and not there.messages


def test_refused_recipient_is_skipped_and_not_remembered(server):
    there = server(refuse=("isik@x.com",))
    env = folder(settings(there.port))
    good, found, done = run(env)
    assert good and "[B04]" in found[0] and "a.csv 2. satır" in found[0] and done == ["Email: 1 kayıt gönderildi"]
    assert [list(keys) for keys in json.loads(env.files[HISTORY]).values()] == [["Can"]]


def test_dropped_connection_names_the_recipient(server):
    env = folder(settings(server(drop_at=1).port))
    good, found, done = run(env)
    assert not good and "can@x.com" in found[0] and "bilinmiyor" in found[0] and done == ["Email: 1 kayıt gönderildi"]
    assert [list(keys) for keys in json.loads(env.files[HISTORY]).values()] == [["Işık"]]


def test_unreachable_server(server):
    there = server()
    there.close()
    good, found, _ = run(folder(settings(there.port)))
    assert not good and "bağlanılamadı" in found[0]


def test_drafts_do_not_count_as_sent(server):
    env = folder(settings(server().port))
    assert run(env, "email")[2] == ["Email: 2 taslak yazıldı"]
    assert run(env)[2] == ["Email: 2 kayıt gönderildi"]


def test_missing_settings_stop_every_effect():
    env = folder()
    good, found, done = run(env, steps="Open a.csv\nSave as b.csv\n" + STEPS, use="a.csv, b.csv, Email")
    assert not good and "eposta.toml" in found[0] and "[K503]" in found[0]
    assert not done and not env.asked and "b.csv" not in env.files


def test_nothing_to_send_needs_no_settings():
    assert run(folder(people="ad;adres\nAli;ali@x.com\n"), steps=STEPS.replace("\nEmail", "\nRemove ad is Ali\nEmail")) == (True, [], [])


@pytest.mark.parametrize("text, part", [
    (settings() + 'sifre = "x"', "şifre eposta.toml dosyasına yazılmaz"), (settings() + "x = 1", "bilinmeyen alan: x"),
    (settings(security="yok"), "starttls ya da ssl"), (settings(port=0), "port geçersiz"), (settings(port='"587"'), "tam sayı"),
    ('gonderen = "a@b"', "sunucu yok"), ('sunucu = "x"', "gonderen yok"), ('sunucu = "x"\ngonderen = "ab"', "geçerli bir adres değil"),
    ("sunucu = x", "okunamıyor"), ('sunucu = "-s x"\ngonderen = "a@b"', "sunucu geçersiz"),
])
def test_bad_settings(text, part):
    with pytest.raises(Fault) as fault:
        smtp.read_settings(folder(text))
    assert part in fault.value.message


def test_password_sources(monkeypatch):
    with pytest.raises(Fault):
        smtp.find_password("s", "u")
    monkeypatch.setattr(smtp, "_keychain", lambda server, user: f"{server}/{user}")
    assert smtp.find_password("s", "u") == "s/u"
    monkeypatch.setenv(smtp.PASSWORD, "p")
    assert smtp.find_password("s", "u") == "p"


@pytest.mark.parametrize("address, good", [
    ("a.b+c@x.com", True), ("ş@x.com", False), ("<a@x.com>", False), ('a"b@x.com', False), ("a@x..com", False),
])
def test_addresses(address, good):
    assert (smtp.validate({"to": address, "subject": "s", "body": ""}) is None) == good
