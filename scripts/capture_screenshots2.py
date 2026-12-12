import json, time, base64, subprocess, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'evidence'
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
PORT = 9225
BASE = 'http://127.0.0.1:5000'

def http_json(url):
    with urllib.request.urlopen(url, timeout=5) as r:
        return json.loads(r.read())
class CDP:
    def __init__(self, ws_url):
        import websocket
        self.ws = websocket.create_connection(ws_url, timeout=30)
        self.id = 0
    def call(self, method, params=None, sessionId=None):
        self.id += 1
        msg = {'id': self.id, 'method': method}
        if params is not None: msg['params'] = params
        if sessionId is not None: msg['sessionId'] = sessionId
        self.ws.send(json.dumps(msg))
        while True:
            data = json.loads(self.ws.recv())
            if data.get('id') == self.id:
                if 'error' in data: raise RuntimeError(data['error'])
                return data.get('result')
    def close(self):
        try: self.ws.close()
        except Exception: pass

def main():
    user_data = ROOT / '.tmp-edge-capture2'
    user_data.mkdir(exist_ok=True)
    proc = subprocess.Popen([EDGE, f'--remote-debugging-port={PORT}','--headless=new','--disable-gpu','--window-size=1400,960',f'--user-data-dir={user_data}','--no-first-run','--no-default-browser-check','about:blank'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for _ in range(50):
            try:
                version = http_json(f'http://127.0.0.1:{PORT}/json/version'); break
            except Exception: time.sleep(0.2)
        else: raise RuntimeError('no cdp')
        cdp = CDP(version['webSocketDebuggerUrl'])
        targets = http_json(f'http://127.0.0.1:{PORT}/json')
        page = next((t for t in targets if t.get('type')=='page'), None)
        if not page:
            cdp.call('Target.createTarget', {'url':'about:blank'})
            targets = http_json(f'http://127.0.0.1:{PORT}/json')
            page = next(t for t in targets if t.get('type')=='page')
        sid = cdp.call('Target.attachToTarget', {'targetId': page['id'], 'flatten': True})['sessionId']
        cdp.call('Runtime.enable', sessionId=sid)
        cdp.call('Page.enable', sessionId=sid)

        def nav(url, ms=1200):
            cdp.call('Page.navigate', {'url':url}, sessionId=sid); time.sleep(ms/1000)
        def js(expr):
            r = cdp.call('Runtime.evaluate', {'expression':expr,'returnByValue':True,'awaitPromise':True}, sessionId=sid)
            if 'exceptionDetails' in r: return None
            return r.get('result',{}).get('value')
        def shot(name, full=False):
            time.sleep(0.6)
            if full:
                m = cdp.call('Page.getLayoutMetrics', sessionId=sid)
                h = min(int(m['contentSize']['height']), 2600)
                cdp.call('Emulation.setDeviceMetricsOverride', {'mobile':False,'width':1400,'height':max(960,h),'deviceScaleFactor':1,'screenWidth':1400,'screenHeight':max(960,h)}, sessionId=sid)
                time.sleep(0.2)
            r = cdp.call('Page.captureScreenshot', {'format':'png','captureBeyondViewport':full}, sessionId=sid)
            (EVIDENCE/name).write_bytes(base64.b64decode(r['data']))
            if full: cdp.call('Emulation.clearDeviceMetricsOverride', sessionId=sid)
            print('saved', name)
        def click_text(text):
            js("""(() => { const b=[...document.querySelectorAll('button,a,[role=tab]')].find(x=>x.textContent.trim().includes(%s)); if(b){b.click(); return 'ok'} return 'no'; })()""" % json.dumps(text))
        def wait_text(t, timeout=8):
            for _ in range(timeout*5):
                if js(f"document.body.innerText.includes({json.dumps(t)})"): return True
                time.sleep(0.2)
            return False

        nav(BASE+'/login')
        js("""(async()=>{ 
          const email=document.querySelector('input[name=email]'); const pass=document.querySelector('input[name=password]');
          email.value='admin@ds2.demo'; email.dispatchEvent(new Event('input',{bubbles:true}));
          pass.value='Demo1234!'; pass.dispatchEvent(new Event('input',{bubbles:true}));
          document.querySelector('button[type=submit]').click();
        })()""")
        time.sleep(1.5)
        wait_text('Vue')

        # project A costs
        nav(BASE+'/project?id=ae02f759-5c80-4034-910c-3abff070ebc9')
        wait_text('Portail'); time.sleep(1)
        click_text('Coûts et qualité'); time.sleep(1)
        shot('12-projet-couts-qualite.png')
        click_text('Ajouter une dépense'); time.sleep(0.8)
        shot('13-cout-modal.png')
        js("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}))"); time.sleep(0.4)

        click_text('Risques et décisions'); time.sleep(1)
        shot('14-projet-risques-decisions.png')
        click_text('Équipe'); time.sleep(1)
        shot('15-projet-equipe.png')
        click_text('Journal'); time.sleep(1)
        shot('16-projet-journal.png')

        nav(BASE+'/admin'); wait_text('Utilisateurs'); time.sleep(1)
        shot('17-admin-utilisateurs.png')
        click_text('Nouvel utilisateur'); time.sleep(0.8)
        shot('18-admin-nouvel-utilisateur.png')

        cdp.call('Emulation.setDeviceMetricsOverride', {'mobile':True,'width':390,'height':844,'deviceScaleFactor':2,'screenWidth':390,'screenHeight':844}, sessionId=sid)
        nav(BASE+'/dashboard'); wait_text('Vue'); time.sleep(1)
        shot('19-mobile-dashboard.png')
        nav(BASE+'/project?id=ae02f759-5c80-4034-910c-3abff070ebc9'); wait_text('Portail'); time.sleep(1)
        shot('20-mobile-projet.png')
        cdp.call('Emulation.clearDeviceMetricsOverride', sessionId=sid)

        # logout screenshot
        nav(BASE+'/dashboard'); wait_text('Vue'); time.sleep(1)
        # do logout via API in browser
        js("""(async()=>{ const r=await fetch('/api/v1/auth/csrf'); const d=await r.json(); await fetch('/api/v1/auth/logout',{method:'POST',credentials:'same-origin',headers:{'X-CSRF-Token':d.csrf_token}}); location.href='/login'; })()""")
        time.sleep(1.5)
        wait_text('Connexion')
        shot('21-apres-deconnexion.png')

        cdp.close(); print('done')
    finally:
        proc.terminate()
        try: proc.wait(timeout=3)
        except Exception: proc.kill()
if __name__=='__main__': main()
