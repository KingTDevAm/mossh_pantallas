"""Exercise the actual local server and mobile UI using Edge; no browser dependency ships."""
import sys
import threading
from pathlib import Path
from http.server import ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import mossh_local as studio
from playwright.sync_api import sync_playwright, expect

server=ThreadingHTTPServer(("127.0.0.1",0),studio.Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://localhost:{server.server_port}"
studio.URL=f"{base}/remote#key={studio.TOKEN}"
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="msedge",headless=True,args=["--disable-background-timer-throttling","--disable-renderer-backgrounding","--enable-webgl","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        pc=browser.new_page(viewport={"width":1280,"height":900})
        errors=[]
        pc.on("pageerror",lambda e: errors.append(str(e)))
        pc.goto(f"{base}/#key={studio.TOKEN}",wait_until="load")
        pc.wait_for_function("typeof lanReady !== 'undefined' && lanReady",timeout=25000)
        mobile=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
        mobile.on("pageerror",lambda e: errors.append(str(e)))
        mobile.goto(studio.URL,wait_until="load")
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
        assert not errors, errors
        browser.close()
        print("Actual Edge PC/mobile smoke passed: navigation, blackout, brand, pause, no uncaught JS errors.")
finally:
    server.shutdown()
    server.server_close()
