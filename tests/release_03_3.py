import pathlib, functools, threading, subprocess, json, re
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path.cwd(); OUT=ROOT/'qa-output'; OUT.mkdir(exist_ok=True)
BASE='6b0f2df28960fd181be0881af9ea47da7f098c86'
checks=[]
def check(label, ok):
    checks.append({'check':label,'pass':bool(ok)})
def old(p): return subprocess.check_output(['git','show',BASE+':'+p])
def hero(s): return s[s.index('<section class="hero'):s.index('<section class="section',s.index('<section class="hero'))]
for path in ['site/index.html','site/tr/index.html']:
    text=(ROOT/path).read_text()
    check(path+' protected hero byte-for-byte',hero(text)==hero(old(path).decode()))
    check(path+' no private origin',not re.search(r'beykonak|kumluca',text,re.I))
    check(path+' exact eight mailto links',text.count('href="mailto:info@bekaly.org')==8)
for p in ['site/assets/bridge-light.webp','site/assets/site.css','site/assets/site.js','site/assets/01_BEKALY_Wordmark_Slogan_Color_V0.2.svg','site/assets/02_BEKALY_Wordmark_Color_V0.2.svg','site/assets/03_BEKALY_Symbol_A_Color_V0.2.svg','.github/workflows/deploy-pages.yml']:
    check(p+' unchanged',(ROOT/p).read_bytes()==old(p))
check('review robots', 'Disallow: /' in (ROOT/'site/robots.txt').read_text())
check('review X-Robots-Tag','X-Robots-Tag: noindex, nofollow' in (ROOT/'site/_headers').read_text())
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT/'site')))
threading.Thread(target=server.serve_forever,daemon=True).start()
base='http://127.0.0.1:'+str(server.server_port)
with sync_playwright() as pw:
    for engine in ['chromium','firefox','webkit']:
        browser=getattr(pw,engine).launch()
        for lang,path in [('EN','/'),('TR','/tr/')]:
            for width in [1440,390,320]:
                prefix=f'{engine} {lang} {width} '
                page=browser.new_page(viewport={'width':width,'height':900 if width==1440 else 844},reduced_motion='reduce')
                errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                page.goto(base+path,wait_until='networkidle')
                check(prefix+'preview noindex',page.locator('meta[name=robots]').get_attribute('content')=='noindex,nofollow')
                check(prefix+'no overflow',page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))
                check(prefix+'three channel cards',page.locator('.r33-channel').count()==3)
                check(prefix+'two email requests, no direct unverified links',page.locator('.r33-channel[href^="mailto:info@bekaly.org?subject="]').count()==2 and page.locator('a[href*="wa.me"],a[href*="calendar.app.google"]').count()==0)
                check(prefix+'founder LinkedIn',page.locator('a[href="https://www.linkedin.com/in/musaengin"][rel~="noopener"]').count()==2)
                check(prefix+'no contact forms',page.locator('form').count()==0)
                first=page.locator('.r33-channel').first
                first.focus()
                check(prefix+'keyboard focus visible',first.evaluate("el=>document.activeElement===el&&getComputedStyle(el).outlineStyle!=='none'"))
                check(prefix+'contact minimum target height',page.locator('.r33-channel').evaluate_all('els=>els.every(e=>e.getBoundingClientRect().height>=44)'))
                summary=page.locator('#privacy summary')
                summary.focus();page.keyboard.press('Enter')
                check(prefix+'privacy keyboard opens',page.locator('#privacy').get_attribute('open') is not None)
                page.keyboard.press('Enter')
                check(prefix+'privacy keyboard closes',page.locator('#privacy').get_attribute('open') is None)
                mapview=page.locator('#market-map').get_attribute('viewBox')
                for b in page.locator('.map-select').all():
                    city=b.get_attribute('data-city')
                    b.focus();page.keyboard.press('Enter')
                    check(prefix+'map '+city,b.get_attribute('aria-pressed')=='true' and page.locator('#market-map').get_attribute('viewBox')!=mapview)
                page.locator('#map-reset').focus();page.keyboard.press('Enter')
                check(prefix+'map reset keyboard',page.locator('#market-map').get_attribute('viewBox')==mapview)
                check(prefix+'map target sizes',page.locator('.map-select').evaluate_all('els=>els.every(e=>e.getBoundingClientRect().height>=44)'))
                page.goto(base+path+'#contact',wait_until='networkidle')
                page.locator('#language').click()
                check(prefix+'language contact anchor',page.url==base+('/tr/' if lang=='EN' else '/')+'#contact')
                page.go_back(wait_until='networkidle')
                check(prefix+'history',page.url==base+path+'#contact')
                check(prefix+'no JS errors',not errors)
                if engine=='chromium':
                    page.locator('#contact').scroll_into_view_if_needed()
                    page.screenshot(path=str(OUT/f'03.3_{lang}_{width}_contact.png'))
                    page.screenshot(path=str(OUT/f'03.3_{lang}_{width}_full.png'),full_page=True)
                page.close()
        browser.close()
server.shutdown()
(OUT/'release-03.3-checks.json').write_text(json.dumps(checks,indent=2,ensure_ascii=False))
passed=sum(c['pass'] for c in checks)
print(f'RELEASE 03.3: {passed}/{len(checks)} checks passed')
for c in checks:
    if not c['pass']: print(json.dumps(c,ensure_ascii=False))
assert passed==len(checks)
