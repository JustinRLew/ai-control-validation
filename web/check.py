"""Smoke test the built site and extraction across real browser APIs."""
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright, expect

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory="_site"))
Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}/"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROME"))
    page = browser.new_page(viewport={"width": 1366, "height": 935})
    page.set_default_timeout(6000)
    errors, requests = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: requests.append(r.url))
    page.on("console", lambda msg: print(msg.text[:250]) if msg.type == "error" else None)
    page.goto(base)
    expect(page.locator(".row")).to_have_count(5)
    print(page.locator("body").inner_text()[:320], errors)
    page.screenshot(path="desktop.png", full_page=True)
    assert "IAM-42" in page.locator("#matches").inner_text()
    page.locator("summary").click()
    assert "2026-03-22" in page.locator("pre").all_inner_texts()[-1]
    page.select_option("#filter", "Missing")
    assert page.locator(".row").count() == 1
    assert "A104" in page.locator("#detail").inner_text()
    pdf = browser.new_page()
    pdf.set_content("<p>A104 department transfer recorded by the finance team.</p>")
    file = {"name":"transfer.pdf", "mimeType":"application/pdf", "buffer":pdf.pdf()}
    page.set_input_files("#upload", file)
    expect(page.locator("#notice")).to_contain_text("added")
    print(page.inner_text("#notice"),errors)
    assert "transfer.pdf" in page.inner_text("#matches")
    page.set_input_files("#upload", {"name":"more.txt", "mimeType":"text/plain",
        "buffer": b"A1040 other account data"})
    expect(page.locator("#count")).to_contain_text("5 passages")
    assert "other account" not in page.inner_text("#matches")
    page.fill("#query", "department")
    page.click("#search button")
    assert "transfer.pdf" in page.inner_text("#matches")
    with page.expect_download() as event:
        page.click("#export")
    case = json.loads(event.value.path().read_bytes())
    assert any("transfer.pdf" in src for src in case["note_sources"])
    with page.expect_download() as history:
        page.click("#decide")
        page.fill("#reviewer", "R22")
        page.fill("#why", "Check the transfer <script>bad()</script>")
        page.click("#decision button:last-child")
        page.click("#history button")
    assert json.loads(history.value.path().read_bytes())["decisions"][0]["reviewer"] == "R22"
    assert "Check the transfer" in page.inner_text("#history")
    assert not page.locator("#history script").count()
    page.set_viewport_size({"width":375,"height":812})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert all(u.startswith(base) or u.startswith("blob:") for u in requests), requests
    assert not errors, errors
    browser.close()
server.shutdown()
print("Dashboard checks passed")
