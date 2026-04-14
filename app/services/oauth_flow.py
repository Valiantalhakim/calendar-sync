import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qsl, urlparse


def open_authorization_url(auth_url: str) -> None:
    print("Buka URL berikut untuk login:")
    print(auth_url)
    try:
        webbrowser.open(auth_url)
    except Exception:
        pass


def wait_for_callback_response(
    redirect_uri: str,
    auth_url: str,
    timeout_seconds: int = 300,
) -> dict:
    parsed_redirect_uri = urlparse(redirect_uri)
    callback_path = parsed_redirect_uri.path or "/"
    callback_state: dict[str, str] = {}

    if (
        parsed_redirect_uri.hostname not in {"localhost", "127.0.0.1"}
        or not parsed_redirect_uri.port
    ):
        return prompt_for_callback_url()

    class OAuthCallbackHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            parsed_request = urlparse(self.path)
            if parsed_request.path != callback_path:
                self.send_response(404)
                self.end_headers()
                return

            callback_state["params"] = dict(
                parse_qsl(parsed_request.query, keep_blank_values=True)
            )
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(
                b"<html><body><h1>Login berhasil.</h1>"
                b"<p>Anda bisa kembali ke terminal.</p></body></html>"
            )

        def log_message(self, _format, *args) -> None:
            return

    server = HTTPServer(
        (parsed_redirect_uri.hostname, parsed_redirect_uri.port),
        OAuthCallbackHandler,
    )
    server.timeout = 0.5

    try:
        deadline = time.time() + timeout_seconds
        while time.time() < deadline:
            server.handle_request()
            if callback_state.get("params"):
                return callback_state["params"]
    finally:
        server.server_close()

    print("Redirect callback tidak diterima otomatis.")
    print("Setelah login, tempel URL callback lengkap yang muncul di browser.")
    print(f"Authorization URL: {auth_url}")
    return prompt_for_callback_url()


def prompt_for_callback_url() -> dict:
    callback_url = input("Paste callback URL di sini: ").strip()
    if not callback_url:
        raise RuntimeError("Callback URL tidak boleh kosong.")

    parsed_url = urlparse(callback_url)
    return dict(parse_qsl(parsed_url.query, keep_blank_values=True))
