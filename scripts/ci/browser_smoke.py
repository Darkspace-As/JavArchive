"""Real browser smoke, only on a disposable loopback Compose catalog."""
import os
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

class LoopbackRelay(BaseHTTPRequestHandler):
    """Disconnect at the server boundary, including requests from service workers.

    Browser route interception does not reliably see service-worker traffic.
    Forward only to the disposable local Web instance. Never log request paths.
    """
    def log_message(self, *args):
        pass

    def forward(self):
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            self.send_error(400)
            return
        if self.server.offline or (self.server.lose_logout and self.path == "/api/v1/auth/logout"):
            self.close_connection = True
            return
        conn = HTTPConnection("127.0.0.1", 8080, timeout=25)
        hop = {"connection", "transfer-encoding", "keep-alive", "proxy-connection"}
        try:
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            conn.request(self.command, self.path, body or None, {
                k: v for k, v in self.headers.items() if k.lower() not in hop})
            response = conn.getresponse()
            self.send_response_only(response.status)
            for key, value in response.getheaders():
                if key.lower() not in hop:
                    self.send_header(key, value)
            self.end_headers()
            self.wfile.write(response.read())
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass
        finally:
            conn.close()

    do_GET = do_POST = do_PUT = do_DELETE = forward


TITLE = "Synthetic browser fixture"
NOTE = "Synthetic private note"


def check_engine(engine, name):
    browser = engine.launch(headless=True)
    relay = ThreadingHTTPServer(("127.0.0.1", 0), LoopbackRelay)
    relay.offline = relay.lose_logout = False
    Thread(target=relay.serve_forever, daemon=True).start()
    BASE = f"http://127.0.0.1:{relay.server_port}"
    try:
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(BASE)
        page.locator(".login select").select_option("en")
        page.get_by_label("Password", exact=True).fill(os.environ["ADMIN_PASSWORD"])
        page.get_by_role("button", name="Sign in", exact=True).click()
        expect(page.get_by_role("button", name="Open library")).to_be_visible()
        assert page.request.get(BASE + "/api/v1/auth/me").ok
        created = page.request.post(BASE + "/api/v1/works", data={
            "namespace": "browser", "identifier": name, "title": TITLE + " " + name})
        assert created.status == 201, created.status
        work = created.json()
        page.get_by_role("button", name="Open library").click()
        page.get_by_label("Search works", exact=True).fill(name)
        page.get_by_role("button", name="Search", exact=True).click()
        card = page.locator(".workcard").filter(has_text=TITLE + " " + name)
        expect(card).to_have_count(1)
        card.click()
        page.get_by_label("Private notes", exact=True).fill(NOTE)
        page.get_by_role("button", name="Save personal record", exact=True).click()
        expect(page.get_by_text("Personal record saved", exact=True)).to_be_visible()
        assert page.request.get(BASE + "/api/v1/personal/works/" + work["id"]).json()["note"] == NOTE
        page.reload()
        # Reload retains only the top-level view, not private detail IDs.
        expect(page.get_by_label("Search works", exact=True)).to_be_visible()
        assert "work_id" not in str(page.evaluate("history.state"))
        page.locator(".desktop-sidebar").get_by_role("button", name="Settings", exact=True).click()
        page.get_by_label("Language", exact=True).select_option("ja")
        expect(page.locator("html")).to_have_attribute("lang", "ja")
        page.get_by_label("表示言語", exact=True).select_option("en")
        page.go_back()
        expect(page.get_by_label("Search works", exact=True)).to_be_visible()
        for width in (320, 390, 768, 1024, 1440):
            page.set_viewport_size({"width": width, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"), width
        # Explicit privacy lock revokes the session and hides authenticated content.
        page.locator(".desktop-sidebar").get_by_role("button", name="Settings", exact=True).click()
        expect(page.get_by_label("Lock workspace in background")).not_to_be_checked()
        page.get_by_role("button", name="Lock workspace", exact=True).click()
        expect(page.get_by_role("button", name="Sign in", exact=True)).to_be_visible()
        expect(page.locator(".shell")).to_have_count(0)
        assert page.request.get(BASE + "/api/v1/auth/me").status == 401
        page.reload()
        expect(page.get_by_role("button", name="Sign in", exact=True)).to_be_visible()
        page.get_by_label("Password", exact=True).fill(os.environ["ADMIN_PASSWORD"])
        page.get_by_role("button", name="Sign in", exact=True).click()
        expect(page.get_by_role("button", name="Open library")).to_be_visible()
        assert page.evaluate("sessionStorage.getItem('javarchive-reauth-required-v1')") is None
        # Simulate loss of the logout response: the current tab remains locked.
        page.locator(".desktop-sidebar").get_by_role("button", name="Settings", exact=True).click()
        relay.lose_logout = True
        page.get_by_role("button", name="Lock workspace", exact=True).click()
        expect(page.get_by_role("alert")).to_contain_text("server session revocation was not confirmed")
        expect(page.locator(".shell")).to_have_count(0)
        assert page.request.get(BASE + "/api/v1/auth/me").ok
        relay.lose_logout = False
        page.reload()
        expect(page.get_by_role("button", name="Sign in", exact=True)).to_be_visible()
        page.get_by_label("Password", exact=True).fill(os.environ["ADMIN_PASSWORD"])
        page.get_by_role("button", name="Sign in", exact=True).click()
        expect(page.get_by_role("button", name="Open library")).to_be_visible()
        page.set_viewport_size({"width": 390, "height": 844})
        page.locator(".mobile-header").get_by_role("button", name="More").click()
        expect(page.get_by_role("dialog")).to_be_visible()
        page.get_by_role("dialog").get_by_role("button", name="Sign out", exact=True).click()
        expect(page.get_by_role("button", name="Sign in", exact=True)).to_be_visible()
        assert page.request.get(BASE + "/api/v1/works").status == 401
        page.wait_for_function("navigator.serviceWorker.controller !== null", timeout=20000)
        cached = page.evaluate("""async () => {
          const paths = [];
          for (const name of await caches.keys()) {
            if (!name.startsWith('javarchive-offline-')) continue;
            const cache = await caches.open(name);
            for (const req of await cache.keys()) paths.push(new URL(req.url).pathname);
          }
          return paths;
        }""")
        assert cached == ["/offline.html"], cached
        # Check the browser transport independently, then disconnect the whole
        # origin. The relay also covers workers outside Playwright page routing.
        context.set_offline(True)
        assert page.evaluate("""async () => {
          try { await fetch('/api/v1/health', {cache:'no-store'}); return false }
          catch { return true }
        }""")
        relay.offline = True
        context.set_offline(False)
        page.reload(wait_until="domcontentloaded")
        assert page.evaluate("""async () => {
          try { await fetch('/api/v1/health', {cache:'no-store'}); return false }
          catch { return true }
        }""")
        expect(page.get_by_text("Offline. Reconnect to your server and reload.", exact=True)).to_be_visible()
        assert not errors, errors[:3]
        context.close()
        print(f"{name}: login, search, detail, private note, navigation, translation, 5 viewports, logout passed.")
    finally:
        relay.shutdown()
        relay.server_close()
        browser.close()


def main():
    if (os.getenv("JAVARCHIVE_CI_SMOKE") != "1" or
            not os.getenv("POSTGRES_DB", "").endswith("_ci_test") or
            not os.getenv("COMPOSE_PROJECT_NAME", "").startswith("javarchive-ci-")):
        raise SystemExit("Browser smoke requires disposable CI")
    with sync_playwright() as p:
        for engine, name in ((p.chromium, "chromium"), (p.firefox, "firefox"), (p.webkit, "webkit")):
            check_engine(engine, f'{name}-{uuid4().hex[:10]}')


if __name__ == "__main__":
    main()
