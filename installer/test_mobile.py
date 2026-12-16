"""Exercise the actual local server and mobile UI using Edge; no browser dependency ships."""
import sys
import os
import tempfile
import threading
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
AUTH_TMP=tempfile.TemporaryDirectory()
os.environ["MOSSH_AUTH_DB"]=str(Path(AUTH_TMP.name)/"accounts.sqlite3")
import mossh_local as studio
import mossh_accounts as accounts
from playwright.sync_api import sync_playwright, expect

server=ThreadingHTTPServer(("127.0.0.1",0),studio.Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://localhost:{server.server_port}"
studio.URL=f"{base}/remote#key={studio.PAIR_TOKEN}"
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="msedge",headless=True,args=["--disable-background-timer-throttling","--disable-renderer-backgrounding","--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader","--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
        pc=browser.new_page(viewport={"width":1280,"height":900})
        errors=[]
        pc.on("pageerror",lambda e: errors.append(str(e)))
        pc.context.grant_permissions(["microphone"],origin=base)
        pc.goto(f"{base}/#key={studio.TOKEN}",wait_until="load")
        pc.wait_for_function("typeof lanReady !== 'undefined' && lanReady",timeout=25000)
        mobile=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
        mobile.on("pageerror",lambda e: errors.append(str(e)))
        invite=accounts.store().invite()
        mobile.goto(f"{base}/remote#invite={invite}",wait_until="load")
        mobile.locator("#user").fill("dj-test")
        mobile.locator("#password").fill("mossh-test-password")
        mobile.locator("#submit").click()
        mobile.wait_for_url(f"{base}/remote",timeout=15000)
        expect(mobile.locator("#status")).to_have_text("PC conectado",timeout=20000)
        for tab in ["library","shows","brand","settings","live"]:
            mobile.locator(f".nav [data-go={tab}]").click()
            expect(mobile.locator(f"#page-{tab}")).to_be_visible()
        mobile.locator("#black").click()
        pc.wait_for_function("black === true",timeout=15000)
        expect(mobile.locator("#black")).to_have_text("Restaurar salida",timeout=15000)
        mobile.locator("#black").click()
        pc.wait_for_function("black === false",timeout=15000)
        mobile.locator(".nav [data-go=brand]").click()
        mobile.locator("#brandText").fill("KINGTDEV QA")
        mobile.locator("#textSend").click()
        pc.wait_for_function("s.text === 'KINGTDEV QA' && s.brandMode === 'text'",timeout=15000)
        mobile.locator("#brandLogo").click()
        pc.wait_for_function("s.brandMode === 'logo'",timeout=15000)
        mobile.locator(".nav [data-go=live]").click()
        mobile.locator("#rotationToggle").click()
        pc.wait_for_function("rotationPaused === true",timeout=15000)
        expect(mobile.locator("#rotationToggle")).to_have_text("Reanudar rotación",timeout=15000)
        mobile.locator("#rotationToggle").click()
        pc.wait_for_function("rotationPaused === false",timeout=15000)
        pc.locator("#connect").click()
        pc.wait_for_function("!!stream && ac.state === 'running'",timeout=15000)
        mobile.locator(".nav [data-go=settings]").click()
        mobile.wait_for_function("document.querySelector('#audioInput').options.length > 1",timeout=15000)
        mobile.locator("#audioInput").select_option(index=1)
        mobile.locator("#audioStop").click()
        pc.wait_for_function("stream === null",timeout=15000)
        mobile.locator("#audioConnect").click()
        pc.wait_for_function("!!stream",timeout=15000)
        static=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(studio.ROOT)))
        threading.Thread(target=static.serve_forever,daemon=True).start()
        try:
            pwa=browser.new_page(viewport={"width":390,"height":844},has_touch=True)
            pwa.on("pageerror",lambda e: errors.append(str(e)))
            pwa.goto(f"http://localhost:{static.server_port}/mobile/")
            private_url="http://192.168.1.5:8080/remote#key=abcdefghijklmnopqrstuvwxyz"
            pwa.locator("#link").fill("https://example.com/remote#key=abcdefghijklmnopqrstuvwxyz")
            pwa.locator("#connect").click()
            expect(pwa.locator("#saved")).to_be_hidden()
            pwa.locator("#remember").check()
            pwa.locator("#link").fill(private_url)
            pwa.locator("#connect").click()
            expect(pwa.locator("#open")).to_have_attribute("href",private_url)
            pwa.reload()
            expect(pwa.locator("#open")).to_have_attribute("href",private_url)
            pwa.locator("#forget").click()
            expect(pwa.locator("#saved")).to_be_hidden()
            pwa.wait_for_function("!!navigator.serviceWorker.controller",timeout=15000)
        finally:
            static.shutdown()
            static.server_close()
        assert not errors, errors
        browser.close()
        print("Actual Edge PC/mobile smoke passed: navigation, blackout, brand, pause, no uncaught JS errors.")
finally:
    server.shutdown()
    server.server_close()
