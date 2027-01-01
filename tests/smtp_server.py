"""A tiny SMTP server with real TLS on this machine, for one test at a time."""
import base64
import socket
import ssl
import threading


class SmtpServer:
    def __init__(self, cert, key, implicit=False, password="gizli", refuse=(), drop_at=None, answer="250 ok"):
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.context.load_cert_chain(cert, key)
        self.implicit, self.password, self.refuse, self.drop_at = implicit, password, refuse, drop_at
        self.answer = answer  # to the text of a message
        self.messages, self.connections, self.plain_logins = [], 0, 0
        self.socket = socket.create_server(("127.0.0.1", 0))
        self.port = self.socket.getsockname()[1]
        threading.Thread(target=self._serve, daemon=True).start()

    def close(self):
        try:
            self.socket.shutdown(socket.SHUT_RDWR)  # on Linux close() alone keeps listening while accept() waits
        except OSError:
            pass
        self.socket.close()

    def _serve(self):
        while True:
            try:
                client, _ = self.socket.accept()
            except OSError:
                return
            self.connections += 1
            try:
                self._talk(client)
            except OSError:
                pass
            finally:
                client.close()

    def _talk(self, client):
        secure = self.implicit
        if secure:
            client = self.context.wrap_socket(client, server_side=True)
        lines = client.makefile("rb")

        def say(text):
            client.sendall(text.encode() + b"\r\n")
        say("220 test")
        to = None
        while line := lines.readline():
            command = line.decode().strip()
            verb = command.upper()
            if verb.startswith("EHLO"):
                say("250-test\r\n250 AUTH PLAIN" if secure else "250-test\r\n250 STARTTLS")
            elif verb == "STARTTLS":
                say("220 go")
                client, secure = self.context.wrap_socket(client, server_side=True), True
                lines = client.makefile("rb")
            elif verb.startswith("AUTH PLAIN"):
                self.plain_logins += not secure
                good = base64.b64decode(command.split()[2]).decode().split("\0")[2] == self.password
                say("235 ok" if good else "535 no")
            elif verb.startswith("RCPT"):
                to = command[command.index("<") + 1:command.index(">")]
                say("550 no such user" if to in self.refuse else "250 ok")
            elif verb == "DATA":
                say("354 go")
                body = b""
                while (part := lines.readline()) != b".\r\n":
                    body += part
                if self.drop_at is not None and len(self.messages) == self.drop_at:
                    client.close()
                    return
                self.messages.append((to, body))
                say(self.answer)
            elif verb == "QUIT":
                say("221 bye")
                return
            else:
                say("250 ok")
