"""Unified core switching/layout against real static routes; no inference required."""
import sys, tempfile, threading
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.server import Application, JarvisServer
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as folder:
    app = Application(folder)
    app.store.update_settings({'voice_enabled': False, 'ai_provider': 'llamacpp'})
    app.llamacpp.endpoint_transport = lambda *a, **k: {'status': 'ok'}
    server = JarvisServer(('127.0.0.1', 0), app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
            page = browser.new_page(viewport={'width': 1440, 'height': 1100})
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.route('https://**/*', lambda r: r.abort())
            page.goto('http://localhost:' + str(server.server_port))
            page.wait_for_function('()=>!!window.JarvisDual&&!!window.JarvisAssistantCore')
            page.locator('#dual-mode-open').click()
            assert page.locator('dialog[open]').count() == 0
            page.evaluate("JarvisDual.details('dual')")
            page.locator('#dual-core[data-mode=dual]').wait_for()
            assert page.locator('#dual-assistants canvas:visible').count() == 1
            for mode in ['jarvis', 'qwen', 'dual', 'jarvis', 'dual']:
                page.locator('[data-dual-mode=' + mode + ']').click()
                page.locator('#dual-core[data-mode=' + mode + '][data-transitioning=true]').wait_for()
                page.locator('#assistant-core-main[data-mode=' + mode + ']').wait_for(state='attached')
                page.locator('#dual-core[data-transitioning=false]').wait_for()
                assert page.locator('#dual-input').is_visible()
                if mode != 'dual':
                    page.screenshot(path=str(root / ('artifacts/jarvis-unified-' + mode + '.png')))
            page.emulate_media(reduced_motion='reduce')
            page.locator('[data-dual-mode=qwen]').click()
            page.locator('#dual-core[data-mode=qwen][data-transitioning=false]').wait_for()
            page.evaluate('JarvisBridge.refreshStatus()')
            page.wait_for_timeout(800)
            assert page.locator('#dual-core').get_attribute('data-mode')=='qwen'
            page.set_viewport_size({'width': 390, 'height': 844})
            page.locator('[data-dual-mode=dual]').click()
            assert page.locator('#dual-assistants').evaluate('e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth;}')
            assert page.locator('#dual-assistants').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
            page.locator('#dual-input').fill('Meine nächste Aufgabe')
            assert page.locator('#dual-submit').is_enabled()
            page.locator('#dual-close').click()
            page.set_viewport_size({'width': 1440, 'height': 1100})
            page.evaluate('JarvisFocus.open({fullscreen:false})')
            page.locator('#focus-mode[data-mode=dual]').wait_for()
            page.locator('#focus-core[data-mode=dual]').wait_for()
            assert not errors, errors
            browser.close()
        print('PASS: one core, all three layouts, bidirectional transitions, reduced motion and narrow layout. No model or Mac audio test.')
    finally:
        server.shutdown()
        server.server_close()
        thread.join(2)
        app.desktop.stop()
        app.office.stop()
        app.workshop.stop()
        app.studio_bridge.stop()
