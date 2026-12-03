import json, os, pathlib, subprocess, threading, functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path.cwd()
OUT=ROOT/'qa-output'
OUT.mkdir(exist_ok=True)
BASE='e878a27a697a3606c0a167beed98c585a9bcd2ed'
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT/'site')))
threading.Thread(target=server.serve_forever,daemon=True).start()
base='http://127.0.0.1:'+str(server.server_port)
results=[]
def check(label,ok):
    results.append({'check':label,'pass':bool(ok)})
def values(page):
    return page.locator('[data-content]').evaluate_all("(nodes)=>nodes.map(n=>[n.dataset.content,n.textContent.trim()])")
# compare immutable files to the actual production parent
for p in ['site/assets/bridge-light.webp','site/assets/site.css','site/assets/01_BEKALY_Wordmark_Slogan_Color_V0.2.svg','site/assets/02_BEKALY_Wordmark_Color_V0.2.svg','site/assets/03_BEKALY_Symbol_A_Color_V0.2.svg']:
    check('unchanged '+p,(ROOT/p).read_bytes()==subprocess.check_output(['git','show',BASE+':'+p]))
with sync_playwright() as pw:
    for engine in ['chromium','firefox','webkit']:
        try: browser=getattr(pw,engine).launch(headless=True)
        except Exception as e:
            check(engine+' launch',False)
            results[-1]['error']=str(e)
            continue
        for lang,path in [('EN','/'),('TR','/tr/')]:
            original=subprocess.check_output(['git','show',BASE+(':site/index.html' if lang=='EN' else ':site/tr/index.html')]).decode()
            original_page=browser.new_page(java_script_enabled=False)
            original_page.set_content(original)
            before=values(original_page)
            original_page.close()
            for width in [1440,390,320]:
                prefix=f'{engine} {lang} {width} '
                page=browser.new_page(viewport={'width':width,'height':900 if width==1440 else 844},reduced_motion='reduce')
                errors=[]; failed=[]
                page.on('pageerror',lambda err:errors.append(str(err)))
                page.on('response',lambda r:failed.append(r.url) if r.status>=400 else None)
                try:
                    response=page.goto(base+path,wait_until='networkidle')
                    check(prefix+'HTTP',response.status==200)
                    page.evaluate('async()=>{await document.fonts.ready}')
                    check(prefix+'Inter fonts loaded',page.evaluate("Array.from(document.fonts).every(f=>f.status==='loaded')"))
                    check(prefix+'seven sections',page.locator('main>section').count()==7)
                    check(prefix+'single H1',page.locator('h1').count()==1)
                    check(prefix+'six expertise',page.locator('.expert').count()==6)
                    check(prefix+'five steps',page.locator('.step').count()==5)
                    check(prefix+'no horizontal overflow',page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))
                    after=values(page)
                    check(prefix+'content preserved',len(before)==len(after) and all(a[0]==b[0] and (a[1]==b[1] or a[0]=='contact.email') for a,b in zip(before,after)))
                    page.locator('img[loading=lazy]').evaluate_all("imgs=>imgs.forEach(i=>i.loading='eager')")
                    page.wait_for_function("Array.from(document.images).every(i=>i.complete)")
                    check(prefix+'all images load',page.locator('img').evaluate_all("(imgs)=>imgs.every(i=>i.complete&&i.naturalWidth>0)"))
                    check(prefix+'noindex',page.locator('meta[name=robots]').get_attribute('content')=='noindex,nofollow')
                    check(prefix+'all anchors resolve',page.locator('a[href^="#"]').evaluate_all("(links)=>links.every(a=>a.hash&&document.getElementById(decodeURIComponent(a.hash.slice(1))))"))
                    if width<1100:
                        page.locator('#menuToggle').click()
                        check(prefix+'menu opens',page.locator('#menuToggle').get_attribute('aria-expanded')=='true')
                        page.keyboard.press('Escape')
                        check(prefix+'menu closes',page.locator('#menuToggle').get_attribute('aria-expanded')=='false')
                    if engine=='chromium':
                        page.screenshot(path=str(OUT/f'{lang}_{width}_hero.png'))
                        page.screenshot(path=str(OUT/f'{lang}_{width}_full.png'),full_page=True)
                    for detail in page.locator('details').all():
                        detail.locator('summary').click()
                        check(prefix+'detail opens',detail.get_attribute('open') is not None)
                        detail.locator('summary').click()
                    page.goto(base+path+'#contact',wait_until='networkidle')
                    check(prefix+'email link',page.locator('a[href="mailto:info@bekaly.org"]').count()>=1)
                    page.locator('#language').click()
                    check(prefix+'actual language path/hash',page.url==base+('/tr/' if lang=='EN' else '/')+'#contact')
                    page.go_back(wait_until='networkidle')
                    check(prefix+'history',page.url==base+path+'#contact')
                    check(prefix+'no JS or HTTP errors',not errors and not failed)
                except Exception as e:
                    check(prefix+'exception',False);results[-1]['error']=str(e)
                finally:page.close()
            p=browser.new_page(viewport={'width':390,'height':844},java_script_enabled=False)
            p.goto(base+path,wait_until='networkidle')
            check(engine+' '+lang+' no JS content and menu',p.locator('h1').is_visible() and p.locator('#nav').is_visible())
            p.close()
        browser.close()
server.shutdown()
(OUT/'checks.json').write_text(json.dumps(results,indent=2,ensure_ascii=False))
passed=sum(x['pass'] for x in results)
print(f'{passed}/{len(results)} checks passed')
for row in results:
    if not row['pass']:print(json.dumps(row,ensure_ascii=False))
assert passed==len(results)
