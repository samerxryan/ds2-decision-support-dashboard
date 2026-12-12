import json, os, subprocess, time, base64, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'evidence'
EVIDENCE.mkdir(exist_ok=True)
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
PORT = 9224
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
            raw = self.ws.recv()
            data = json.loads(raw)
            if data.get('id') == self.id:
                if 'error' in data:
                    raise RuntimeError(data['error'])
                return data.get('result')
    def close(self):
        try: self.ws.close()
        except Exception: pass


def wait_for_cdp():
    for _ in range(50):
        try:
            return http_json(f'http://127.0.0.1:{PORT}/json/version')
        except Exception:
            time.sleep(0.2)
    raise RuntimeError('CDP not ready')


def main():
    user_data = ROOT / '.tmp-edge-capture'
    user_data.mkdir(exist_ok=True)
    proc = subprocess.Popen([
        EDGE, f'--remote-debugging-port={PORT}', '--headless=new', '--disable-gpu',
        '--window-size=1400,960', f'--user-data-dir={user_data}',
        '--no-first-run', '--no-default-browser-check', 'about:blank'
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        version = wait_for_cdp()
        ws_url = version['webSocketDebuggerUrl']
        cdp = CDP(ws_url)
        # attach to a page target
        targets = http_json(f'http://127.0.0.1:{PORT}/json')
        page = next((t for t in targets if t.get('type') == 'page'), None)
        if not page:
            cdp.call('Target.createTarget', {'url': 'about:blank'})
            targets = http_json(f'http://127.0.0.1:{PORT}/json')
            page = next((t for t in targets if t.get('type') == 'page'), None)
        attach = cdp.call('Target.attachToTarget', {'targetId': page['id'], 'flatten': True})
        sid = attach['sessionId']
        cdp.call('Runtime.enable', sessionId=sid)
        cdp.call('Page.enable', sessionId=sid)
        cdp.call('Network.enable', sessionId=sid)

        def nav(url, wait_ms=1200):
            cdp.call('Page.navigate', {'url': url}, sessionId=sid)
            time.sleep(wait_ms/1000)

        def eval_js(expr, await_promise=False):
            r = cdp.call('Runtime.evaluate', {'expression': expr, 'returnByValue': True, 'awaitPromise': await_promise}, sessionId=sid)
            if 'exceptionDetails' in r:
                raise RuntimeError(r['exceptionDetails'])
            return r.get('result', {}).get('value')

        def shot(name, full_page=False):
            time.sleep(0.5)
            if full_page:
                # get content size
                metrics = cdp.call('Page.getLayoutMetrics', sessionId=sid)
                width = int(metrics['contentSize']['width'])
                height = min(int(metrics['contentSize']['height']), 3000)
                cdp.call('Emulation.setDeviceMetricsOverride', {'mobile':False,'width':1400,'height':max(960,height),'deviceScaleFactor':1,'screenWidth':1400,'screenHeight':max(960,height)}, sessionId=sid)
                time.sleep(0.2)
            r = cdp.call('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': full_page}, sessionId=sid)
            data = base64.b64decode(r['data'])
            path = EVIDENCE / name
            path.write_bytes(data)
            if full_page:
                cdp.call('Emulation.clearDeviceMetricsOverride', sessionId=sid)
            print('saved', name, len(data))
            return path

        def click(sel):
            return eval_js(f"(() => {{ const el = document.querySelector({json.dumps(sel)}); if(!el) return 'NO'; el.click(); return 'OK'; }})()")
        def type_sel(sel, value):
            return eval_js(f"(() => {{ const el = document.querySelector({json.dumps(sel)}); if(!el) return 'NO'; el.focus(); el.value=''; el.dispatchEvent(new Event('input',{{bubbles:true}})); el.value={json.dumps(value)}; el.dispatchEvent(new Event('input',{{bubbles:true}})); el.dispatchEvent(new Event('change',{{bubbles:true}})); return 'OK'; }})()")
        def wait_text(text, timeout=8):
            for _ in range(timeout*5):
                ok = eval_js(f"document.body.innerText.includes({json.dumps(text)})")
                if ok: return True
                time.sleep(0.2)
            return False

        # 01 login
        nav(BASE + '/login')
        shot('01-login-page.png')

        # login invalid
        type_sel('input[name="email"]', 'admin@ds2.demo')
        type_sel('input[name="password"]', 'mauvais')
        click('button[type="submit"]')
        time.sleep(1)
        shot('02-login-erreur.png')

        # login valid
        type_sel('input[name="email"]', 'admin@ds2.demo')
        type_sel('input[name="password"]', 'Demo1234!')
        click('button[type="submit"]')
        wait_text('Vue d')
        time.sleep(1)
        shot('03-dashboard-admin.png')

        # projects list
        nav(BASE + '/projects')
        wait_text('Projets')
        time.sleep(1)
        shot('04-projets-liste.png')

        # new project modal
        click('#new-project-button, a[href*="new=1"], [data-action="new-project"]')
        time.sleep(0.8)
        # try clicking the button by text
        eval_js("""(() => { const b=[...document.querySelectorAll('button,a')].find(x=>x.textContent.includes('Nouveau projet')); if(b) b.click(); })()""")
        time.sleep(0.8)
        shot('05-projet-creation-modal.png')

        # create a test project
        eval_js("""(() => {
          const set = (n,v)=>{ const el=document.querySelector(`[name="${n}"]`); if(!el) return; el.focus(); el.value=v; el.dispatchEvent(new Event('input',{bubbles:true})); el.dispatchEvent(new Event('change',{bubbles:true})); };
          set('name','Projet test capture');
          set('description','Projet créé lors de la campagne de tests fonctionnels.');
          set('objective','Vérifier la création de projet.');
          set('budget','5000');
          set('start_date','2026-12-01');
          set('end_date','2027-01-31');
        })()""")
        time.sleep(0.3)
        eval_js("""(() => { const b=[...document.querySelectorAll('button')].find(x=>x.textContent.includes('Créer le projet')||x.textContent.includes('Enregistrer')); if(b) b.click(); })()""")
        time.sleep(1.5)
        shot('06-projet-cree.png')

        # open project A
        nav(BASE + '/project?id=ae02f759-5c80-4034-910c-3abff070ebc9')
        wait_text('Portail')
        time.sleep(1.2)
        shot('07-projet-synthese.png', full_page=False)

        # tasks tab
        eval_js("""(() => { const b=[...document.querySelectorAll('[role=tab],button,a')].find(x=>x.textContent.trim().includes('Phases et tâches')||x.textContent.trim().includes('Tâches')); if(b) b.click(); })()""")
        time.sleep(1)
        shot('08-projet-taches.png')

        # task detail
        eval_js("""(() => { const b=document.querySelector('[data-action="detail"]'); if(b) b.click(); })()""")
        time.sleep(1)
        shot('09-tache-detail-modal.png')

        # close modal
        eval_js("""(() => { const b=document.querySelector('[data-close-modal], .modal-close, .btn-close'); if(b) b.click(); else document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'})); })()""")
        time.sleep(0.5)

        # gantt
        eval_js("""(() => { const b=[...document.querySelectorAll('[role=tab],button,a')].find(x=>x.textContent.trim()==='Gantt' || x.textContent.includes('Gantt')); if(b) b.click(); })()""")
        time.sleep(1)
        shot('10-projet-gantt.png')

        # pert
        eval_js("""(() => { const b=[...document.querySelectorAll('[role=tab],button,a')].find(x=>x.textContent.trim().includes('PERT')); if(b) b.click(); })()""")
        time.sleep(1)
        shot('11-projet-pert.png')

        # costs
        eval_js("""(() => { const b=[...document.querySelectorAll('[role=tab],button,a')].find(x=>x.textContent.trim().includes('Coûts')||x.textContent.trim().includes('Coûts et qualité')); if(b) b.click(); })()""")
        time.sleep(1)
        shot('12-projet-couts-qualite.png')

        # add cost modal
        eval_js("""(() => { const b=[...document.querySelectorAll('button')].find(x=>x.textContent.includes('Ajouter une dépense')||x.textContent.includes('dépense')); if(b) b.click(); })()""")
        time.sleep(0.8)
        shot('13-cout-modal.png')
        eval_js("""(() => { const b=document.querySelector('[data-close-modal], .modal-close'); if(b) b.click(); else document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'})); })()""")
        time.sleep(0.4)

        # risks
        eval_js("""(() => { const b=[...document.querySelectorAll('[role=tab],button,a')].find(x=>x.textContent.trim().includes('Risques')); if(b) b.click(); })()""")
        time.sleep(1)
        shot('14-projet-risques-decisions.png')

        # team
        eval_js("""(() => { const b=[...document.querySelectorAll('[role=tab],button,a')].find(x=>x.textContent.trim()==='Équipe'); if(b) b.click(); })()""")
        time.sleep(1)
        shot('15-projet-equipe.png')

        # journal
        eval_js("""(() => { const b=[...document.querySelectorAll('[role=tab],button,a')].find(x=>x.textContent.trim()==='Journal'); if(b) b.click(); })()""")
        time.sleep(1)
        shot('16-projet-journal.png')

        # admin
        nav(BASE + '/admin')
        wait_text('Utilisateurs')
        time.sleep(1)
        shot('17-admin-utilisateurs.png')

        # admin modal
        eval_js("""(() => { const b=[...document.querySelectorAll('button')].find(x=>x.textContent.includes('Nouvel utilisateur')||x.textContent.includes('Créer')); if(b) b.click(); })()""")
        time.sleep(0.8)
        shot('18-admin-nouvel-utilisateur.png')

        # mobile dashboard
        cdp.call('Emulation.setDeviceMetricsOverride', {'mobile':True,'width':390,'height':844,'deviceScaleFactor':3,'screenWidth':390,'screenHeight':844}, sessionId=sid)
        nav(BASE + '/dashboard')
        wait_text('Vue')
        time.sleep(1)
        shot('19-mobile-dashboard.png')
        cdp.call('Emulation.clearDeviceMetricsOverride', sessionId=sid)

        cdp.close()
        print('done')
    finally:
        proc.terminate()
        try: proc.wait(timeout=3)
        except Exception: proc.kill()

if __name__ == '__main__':
    main()
