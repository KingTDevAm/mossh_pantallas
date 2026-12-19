"""Local Chromium integration; no GitHub, cloud services or physical LED needed."""
import os, sys, threading
from pathlib import Path
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import mossh_local as studio

server=ThreadingHTTPServer(("127.0.0.1",0),studio.Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://localhost:{server.server_port}"
studio.URL=f"{base}/remote#key={studio.TOKEN}"
try:
    with sync_playwright() as pw:
        paths=[str(Path(__file__).resolve().parent/'fixtures'/(name+'.webm')) for name in ['red','green']]
        browser=pw.chromium.launch(**({'executable_path':os.environ['CHROMIUM']} if os.environ.get('CHROMIUM') else {'channel':'msedge'} if sys.platform=='win32' else {'executable_path':'/usr/bin/chromium'}),headless=True,args=['--no-sandbox','--disable-background-timer-throttling','--disable-renderer-backgrounding','--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        pc=browser.new_page(viewport={'width':1280,'height':950})
        errors=[]
        pc.on('pageerror',lambda e:errors.append(str(e)))
        pc.goto(f'{base}/#key={studio.TOKEN}',wait_until='load')
        pc.wait_for_function('lanReady && !!mediaDB',timeout=30000)
        pc.locator('#mediaFiles').set_input_files(paths)
        pc.wait_for_function('mediaItems.length===2 && !mediaBusy',timeout=30000)
        pc.evaluate('s.brightness=1; apply()')
        ids=pc.evaluate('mediaItems.map(x=>x.id)')
        panel=pc.locator('#mappingPanel')
        def field(root,k): return root.locator(f'[data-map="{k}"]')
        field(panel,'file').select_option(ids[0])
        panel.locator('[data-map-preset=top]').click()
        field(panel,'apply').click()
        pc.wait_for_function('!!mapLayers[0] && !mapLayers[0].node.paused')
        field(panel,'slot').select_option('1')
        field(panel,'file').select_option(ids[1])
        panel.locator('[data-map-preset=bottom]').click()
        field(panel,'apply').click()
        pc.wait_for_function('mapLayers.every(x=>x && !x.node.paused)')
        # Both decoded video colors appear in their own half of the raster.
        def pixels(expr='stage'):
            return pc.evaluate(f"""()=>{{const cv={expr}.querySelector('.map-output'),c=cv.getContext('2d');
            return [.25,.75].map(y=>Array.from(c.getImageData(cv.width/2,cv.height*y,1,1).data));}}""")
        pc.wait_for_timeout(300)
        top,bottom=pixels()
        assert top[0]>180 and top[1]<70,(top,bottom)
        assert bottom[1]>180 and bottom[0]<70,(top,bottom)
        # Move one layer without restarting the other decoder.
        pc.evaluate('window.qaNode=mapLayers[0].node;window.qaNode2=mapLayers[1].node')
        mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        mobile.on('pageerror',lambda e:errors.append(str(e)))
        mobile.goto(studio.URL)
        expect(mobile.locator('#status')).to_have_text('PC conectado',timeout=20000)
        mp=mobile.locator('#mappingPanel')
        field(mp,'slot').select_option('0')
        field(mp,'file').select_option(ids[0])
        field(mp,'w').fill('40');field(mp,'w').press('Tab')
        field(mp,'h').fill('35');field(mp,'h').press('Tab')
        field(mp,'x').fill('30');field(mp,'x').press('Tab')
        field(mp,'y').fill('10');field(mp,'y').press('Tab')
        field(mp,'apply').click()
        pc.wait_for_function('mapLayers[0].config.x===30 && mapLayers[0].config.y===10',timeout=25000)
        assert pc.evaluate('qaNode===mapLayers[0].node && qaNode2===mapLayers[1].node')
        # Output popup receives same independent compositor.
        with pc.expect_popup() as event: pc.locator('#project').click()
        output=event.value
        pc.wait_for_function("outputStage && outputStage.querySelector('.map-output').width>100")
        assert output.locator('.map-output').is_visible()
        pc.locator('#black').click()
        expect(output.locator('.map-output')).to_be_hidden()
        pc.locator('#black').click()
        expect(output.locator('.map-output')).to_be_visible()
        output.close()
        pc.wait_for_function('!outputStage')
        # Full screen config, layer removal and failure do not disturb the other layer.
        pc.evaluate("mapCommand({op:'apply',slot:0,config:{...mapLayers[0].config,x:0,y:0,w:100,h:100}})")
        assert pc.evaluate('mapLayers[0].config.w===100 && mapLayers[1].node===qaNode2')
        assert pc.evaluate("mapCommand({op:'apply',slot:0,config:{id:'unknown'}}).then(()=>false,()=>mapLayers[0].node===qaNode)")
        pc.evaluate("mapCommand({op:'remove',slot:1})")
        assert pc.evaluate('!!mapLayers[0] && !mapLayers[1]')
        pc.evaluate("mapCommand({op:'exit',slot:0})")
        assert pc.evaluate('!mapLayers.some(Boolean) && stage.querySelector(".map-output").hidden')
        pc.reload()
        pc.wait_for_function('mediaItems.length===2 && lanReady')
        assert pc.evaluate('mapSaved[0].w===100 && !mapLayers.some(Boolean)')
        assert not errors,errors
        browser.close()
        print('PASS: two decoded videos, pixel colors, mobile free placement, decoder continuity, LED popup, blackout, full canvas, safe failure, removal, persistence.')
finally:
    server.shutdown();server.server_close()
