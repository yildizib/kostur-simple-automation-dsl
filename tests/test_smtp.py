"""The `smtp` library (spec 18.3). Nothing here leaves this machine."""
import json
import shutil
import ssl
import subprocess
from email import message_from_bytes, policy

import pytest

from kostur import approval
from kostur.compiler import Host, compile_task, compute_task
from kostur.env import MemoryEnvironment
from kostur.errors import Fault
from kostur.runner import EffectRunner
from kostur_libs import LIBRARIES
from kostur_libs.smtp import driver as smtp
from tests.memory import task
from tests.test_std import DRIVERS

STEPS = 'Open a.csv\nSend email once per ad\n  to adres\n  subject "Hatırlatma: {ad}"\n  body "Sayın {ad},\\nİyi günler."'
PEOPLE = "ad;adres\nIşık;isik@x.com\nCan;can@x.com\n"
HISTORY = ".kostur/sent.json"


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


def settings(port=587, security="starttls", more='user = "report@x.com"'):
    return f'server = "localhost"\nport = {port}\nsecurity = "{security}"\n{more}\nsender = "Accounting Dept. <report@x.com>"\n'


def folder(text=None, people=PEOPLE):
    files = {"a.csv": people.encode()}
    if text is not None:
        files["email.toml"] = text.encode()
    return MemoryEnvironment(files, answers=["y"] * 9)


def run(env, library="", steps=STEPS, use="a.csv, Send email"):
    word = use.rpartition(", ")[2]
    where = Host(env, DRIVERS, LIBRARIES)
    compiled = compile_task(task(steps, library, use, f"Ask me before {word}" if word.startswith("Send ") else "").encode(), where)
    assert compiled.ok, compiled.report.errors
    ctx = compute_task(compiled, where)
    runner = EffectRunner(compiled.program, ctx, env)
    good = runner.apply(ctx.effects)
    return good, [str(d) for d in compiled.report.sorted()], runner.done


@pytest.mark.parametrize("security", ["starttls", "ssl"])
def test_messages_arrive(server, security):
    there = server(implicit=security == "ssl")
    env = folder(settings(there.port, security))
    assert run(env) == (True, [], ["Send email: 2 records sent"])
    assert there.connections == 1 and there.plain_logins == 0
    assert "real sending, through localhost, sender report@x.com" in env.asked[0]
    to, raw = there.messages[0]
    message = message_from_bytes(raw, policy=policy.default)
    assert (to, message["To"], message["Subject"]) == ("isik@x.com", "isik@x.com", "Hatırlatma: Işık")
    assert "report@x.com" in message["From"]
    assert message.get_content().replace("\r\n", "\n").strip() == "Sayın Işık,\nİyi günler."
    assert run(env)[1][0].endswith("[B05]") and len(there.messages) == 2


def test_wrong_password(server):
    env = folder(settings(server(password="başka").port))
    good, found, done = run(env)
    assert not good and "did not accept the user name or the password" in found[0] and not done and "gizli" not in found[0]


def test_untrusted_certificate_gets_no_password(server):
    there = server(trusted=False)
    good, found, _ = run(folder(settings(there.port)))
    assert not good and "no secure connection" in found[0] and not there.messages


def test_refused_recipient_is_skipped_and_not_remembered(server):
    there = server(refuse=("isik@x.com",))
    env = folder(settings(there.port))
    good, found, done = run(env)
    assert good and "[B04]" in found[0] and "a.csv row 2" in found[0] and done == ["Send email: 1 records sent"]
    assert [list(step["keys"]) for step in json.loads(env.files[HISTORY])["steps"]] == [["can"]]


def test_dropped_connection_names_the_recipient(server):
    env = folder(settings(server(drop_at=1).port))
    good, found, done = run(env)
    assert not good and "can@x.com" in found[0] and "not known whether it arrived" in found[0] and done == ["Send email: 1 records sent"]
    assert [list(step["keys"]) for step in json.loads(env.files[HISTORY])["steps"]] == [["işik"]]


def unclear(env):
    return [list(step["unclear"]) for step in json.loads(env.files[HISTORY])["steps"]]


@pytest.mark.parametrize("options", [{"drop_at": 0}, {"answer": "299 what"}, {"answer": "no"}])
def test_e11_t04_c3_after_an_unclear_answer_the_message_is_asked_about(server, options):
    env = folder(settings(server(**options).port))
    good, [found], _ = run(env)
    assert not good and "not known whether it arrived" in found and "isik@x.com" in found and unclear(env) == [["işik"]]
    env.files["email.toml"] = settings(server().port).encode()
    assert run(env)[0] and "Sending to isik@x.com was interrupted" in env.asked[-1]


@pytest.mark.parametrize("answer", ["554 spam", "452 full", "421 busy"])
def test_e11_t04_c4_a_message_the_server_refuses_after_the_text_goes_out_later(server, answer):
    env = folder(settings(server(answer=answer).port))
    good, [found], _ = run(env)
    assert not good and "the server refused the message to isik@x.com" in found and unclear(env) == []
    there = server()
    env.files["email.toml"] = settings(there.port).encode()
    env.asked.clear()
    assert run(env)[0] and len(env.asked) == 1 and len(there.messages) == 2


def test_e11_t04_c4_a_server_that_cannot_be_reached_leaves_no_note(server):
    there = server()
    there.close()
    env = folder(settings(there.port))
    assert not run(env)[0] and unclear(env) == []


def test_unreachable_server(server):
    there = server()
    there.close()
    good, found, _ = run(folder(settings(there.port)))
    assert not good and "cannot connect" in found[0]


def test_drafts_do_not_count_as_sent(server):
    env = folder(settings(server().port))
    draft = STEPS.replace("Send email once per ad", "Draft email as d.csv")
    assert run(env, "", draft, "a.csv, d.csv")[2] == ["d.csv written (2 drafts)"] and HISTORY not in env.files
    assert run(env)[2] == ["Send email: 2 records sent"]


def test_missing_settings_stop_every_effect():
    env = folder()
    good, found, done = run(env, steps="Open a.csv\nSave as b.csv\n" + STEPS, use="a.csv, b.csv, Send email")
    assert not good and "email.toml" in found[0] and "[K503]" in found[0]
    assert not done and not env.asked and "b.csv" not in env.files


def test_nothing_to_send_needs_no_settings():
    assert run(folder(people="ad;adres\nAli;ali@x.com\n"), steps=STEPS.replace("\nSend", "\nRemove ad is Ali\nSend")) == (True, [], [])


@pytest.mark.parametrize("text, part", [
    (settings() + 'password = "x"', "the password is never written in email.toml"), (settings() + "x = 1", "unknown setting: x"),
    (settings(security="none"), "starttls or ssl"), (settings(port=0), "port is not valid"), (settings(port='"587"'), "a whole number"),
    ('sender = "a@b"', "has no server"), ('server = "x"', "has no sender"), ('server = "x"\nsender = "ab"', "not a valid address"),
    ("server = x", "cannot be read"), ('server = "-s x"\nsender = "a@b"', "server is not valid"),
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


def everything_written(env):
    return b"\n".join(env.files.values()).decode("utf-8", "replace") + "\n".join(env.shown + env.asked)


@pytest.mark.parametrize("refuse", [(), ("can@x.com",)])
def test_e11_t01_c4_the_password_is_in_no_message_and_no_file(server, refuse):
    there = server(refuse=refuse)
    env, text = folder(settings(there.port)), task(STEPS, "", "a.csv, Send email", "Ask me before Send email").encode()
    where = Host(env, DRIVERS, LIBRARIES)
    approval.prepare("t.task", text, where)
    assert env.files[".kostur/pending/t.task.json"] and "gizli" not in everything_written(env)
    runner, good = approval.approve("t.task", text, where)
    assert good and len(there.messages) == 2 - len(refuse) and there.plain_logins == 0
    assert HISTORY in env.files and "gizli" not in everything_written(env) + str(runner.ctx.report.found) + str(runner.done)


def test_e11_t01_c4_a_password_in_the_settings_stops_the_task(server):
    there = server()
    env = folder(settings(there.port, more='password = "gizli"'))
    good, found, done = run(env)
    assert not good and "the password is never written in email.toml" in found[0] and not done and not there.messages
    assert "gizli" not in found[0] and "gizli" not in "".join(env.shown + env.asked)
