import json, pathlib, functools, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path.cwd(); OUT=ROOT/'qa-output'; OUT.mkdir(exist_ok=True)
headers={}
for line in (ROOT/'site/_headers').read_text().splitlines():
    if line.startswith('  ') and ':' in line:
        k,v=line.strip().split(':',1);headers[k]=v.strip()
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
    def end_headers(self):
        for k,v in headers.items():self.send_header(k,v)
        super().end_headers()
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT/'site')))
threading.Thread(target=server.serve_forever,daemon=True).start()
base='http://127.0.0.1:'+str(server.server_port)
checks=[]; reports=[]
def check(name,ok,detail=None):
    checks.append(dict(check=name,pass_=bool(ok),detail=detail))
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    for lang,path in [('EN','/'),('TR','/tr/')]:
        for width in [1440,390]:
            prefix=f'{lang} {width} '
            page=browser.new_page(viewport={'width':width,'height':900 if width==1440 else 844})
            page.add_init_script(path=str(ROOT/'node_modules/axe-core/axe.min.js'))
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            response=page.goto(base+path,wait_until='networkidle')
            page.evaluate('async()=>{await document.fonts.ready}')
            check(prefix+'security headers all served',all(response.headers.get(k.lower())==v for k,v in headers.items()))
            check(prefix+'CSP self-only script', "script-src 'self'" in response.headers.get('content-security-policy',''))
            check(prefix+'canonical',page.locator('link[rel=canonical]').get_attribute('href')=='https://www.bekaly.org'+path)
            check(prefix+'hreflang en/tr/x-default',set(page.locator('link[hreflang]').evaluate_all('a=>a.map(x=>x.hreflang)'))=={'en','tr','x-default'})
            check(prefix+'title/description/OG',bool(page.title() and page.locator('meta[name=description]').get_attribute('content') and page.locator('meta[property="og:title"]').get_attribute('content')))
            page.keyboard.press('Tab')
            check(prefix+'keyboard skip link first',page.evaluate("document.activeElement.matches('a.skip')"))
            page.keyboard.press('Enter')
            check(prefix+'skip target',page.evaluate("location.hash==='#main'"))
            page.locator('#motion').click()
            check(prefix+'pause',page.locator('#motion').get_attribute('aria-pressed')=='true' and page.locator('body').evaluate("e=>e.classList.contains('motion-paused')"))
            page.locator('#motion').click()
            check(prefix+'resume',page.locator('#motion').get_attribute('aria-pressed')=='false')
            page.emulate_media(reduced_motion='reduce')
            check(prefix+'reduced motion',page.evaluate("getComputedStyle(document.querySelector('.opening-art')).animationName==='none'&&getComputedStyle(document.documentElement).scrollBehavior==='auto'"))
            page.locator('img[loading=lazy]').evaluate_all("imgs=>imgs.forEach(i=>i.loading='eager')")
            import time
            for attempt in range(100):
                if page.evaluate("() => Array.from(document.images).every(i=>i.complete)"):
                    break
                time.sleep(0.1)
            else:
                raise AssertionError("Images did not complete loading")
            check(prefix+"all media images decoded",page.locator(".bkl-context-photo img").evaluate_all("imgs=>imgs.length===6&&imgs.every(i=>i.complete&&i.naturalWidth>0)"))
            metrics=page.evaluate("""()=>({domContentLoaded:Math.round(performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd),load:Math.round(performance.getEntriesByType('navigation')[0].loadEventEnd),transferBytes:performance.getEntriesByType('resource').reduce((s,r)=>s+r.transferSize,0),resourceCount:performance.getEntriesByType('resource').length,externalResources:performance.getEntriesByType('resource').filter(r=>!r.name.startsWith(location.origin+'/')).map(r=>r.name)})""")
            check(prefix+'all resources local',not metrics['externalResources'])
            check(prefix+'local transfer budget 1.5 MB',metrics['transferBytes']<=1500000,metrics['transferBytes'])
            for state in ['default','details-open']:
                if state=='details-open':page.locator('details').evaluate_all("ds=>ds.forEach(d=>d.open=true)")
                a=page.evaluate("""async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})""")
                reports.append(dict(lang=lang,width=width,state=state,metrics=metrics,violations=a['violations'],incomplete=a['incomplete']))
                check(prefix+state+' axe WCAG A/AA',not a['violations'],[dict(id=v['id'],nodes=[n['target'] for n in v['nodes']]) for v in a['violations']])
            check(prefix+'JS errors',not errors,errors);page.close()
    browser.close()
server.shutdown()
(OUT/'quality-checks.json').write_text(json.dumps(checks,indent=2,ensure_ascii=False))
(OUT/'axe-performance.json').write_text(json.dumps(reports,indent=2,ensure_ascii=False))
passed=sum(x['pass_'] for x in checks)
print(f'{passed}/{len(checks)} supplemental checks passed')
for c in checks:
    if not c['pass_']: print(json.dumps(c,ensure_ascii=False))
assert passed==len(checks)
