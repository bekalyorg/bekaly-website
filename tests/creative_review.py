import json, os, pathlib, subprocess, threading, functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path.cwd()
OUT=ROOT/'qa-output'
OUT.mkdir(exist_ok=True)
BASE='35e4d32d6c083ec17f3bae2466accedc617c377a'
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
            for width in [1440,768,390,320]:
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
                    check(prefix+'six integrated sections',page.locator('main>section').count()==6)
                    check(prefix+'single H1',page.locator('h1').count()==1)
                    check(prefix+'V3 supplier journey order',page.locator('main>section').evaluate_all('nodes=>nodes.map(n=>n.id).join(",")')=='home,focus,partnerships,expertise,about,contact')
                    check(prefix+'V3 supplier first CTA',page.locator('[data-content="hero.cta"]').get_attribute('href')=='#suppliers')
                    if width in [1440,390]:
                        check(prefix+'V3 primary action in initial viewport',page.locator('[data-content="hero.cta"]').evaluate('(e)=>{const r=e.getBoundingClientRect();return r.top>=0 && r.bottom<=innerHeight}'))
                    check(prefix+'V3 four evidence pillars',page.locator('.v3-dna-points article').count()==4)
                    check(prefix+'V3 representative visual disclosure',page.locator('.v3-media-note').is_visible())
                    check(prefix+'controls named group',page.locator('.controls[role=group][aria-label]').count()==1)
                    check(prefix+'unverified grape photo not requested',page.evaluate("!performance.getEntriesByType('resource').some(r=>r.name.endsWith('/table-grapes.webp'))"))
                    check(prefix+'six expertise',page.locator('.expert').count()==6)
                    check(prefix+'six project stages',page.locator('.step').count()==6)
                    check(prefix+'no horizontal overflow',page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))
                    after=values(page)
                    # Intentional founder-approved content revision (MOS-C027-C034); preserve protected factual items and verify new narrative contract.
                    previous=dict(before); current=dict(after)
                    check(prefix+'protected founder and brand content',all(previous.get(k)==current.get(k) and k in current for k in ['founder.name','founder.role','founder.bio','about.name.full']))
                    check(prefix+'private origin excluded',not any(k in current for k in ['about.name.geo','about.name.story']))
                    check(prefix+'focus chapter contract',all(page.locator('#'+x).count()==1 for x in ['market-focus','crop-focus','product-focus']))
                    check(prefix+'four solution functions',page.locator('.r3-functions article').count()==4)
                    check(prefix+'three product layers',page.locator('.r3-product .r3-layer').count()==3)
                    check(prefix+'four value perspectives',page.locator('.r3-perspectives article').count()==4)
                    check(prefix+'three organisation profiles',page.locator('.org-grid article').count()==3)
                    check(prefix+'three role contacts',page.locator('.r3-contact-roles a[href^="mailto:info@bekaly.org?subject="]').count()==3)
                    check(prefix+'actual geography present',page.locator('#market-map .r3-land').count()>20 and page.locator('#market-map .r3-turkiye').count()==1)
                    bridge_before=page.locator('#bridge-left').inner_text()
                    page.locator('#bridge-next').click()
                    check(prefix+'bridge changes',page.locator('#bridge-left').inner_text()!=bridge_before)
                    original_view=page.locator('#market-map').get_attribute('viewBox')
                    page.locator('.map-select[data-city="izmir"]').click()
                    check(prefix+'map zoom',page.locator('#market-map').get_attribute('viewBox')!=original_view and page.locator('.map-select[data-city="izmir"]').get_attribute('aria-pressed')=='true')
                    page.locator('#map-reset').click()
                    check(prefix+'map resets',page.locator('#market-map').get_attribute('viewBox')==original_view)
                    check(prefix+'shared technology families',page.locator('.bkl-tech-families span').count()==7 and page.locator('.tech-choice').count()==0)
                    check(prefix+'integrated plant concept',page.locator('.bkl-plant-core svg[role=img]').count()==1)
                    check(prefix+'focus provinces',page.locator('.bkl-focus-province').count()==7)
                    for city,label in [('manisa','Manisa'),('denizli','Denizli'),('kinik','Kınık'),('demre','Demre'),('kumluca','Kumluca'),('aksu','Aksu'),('serik','Serik'),('antalya','Antalya')]:
                        page.locator('.map-select[data-city="'+city+'"]').click()
                        check(prefix+'focus map '+city,page.locator('.map-select[data-city="'+city+'"]').get_attribute('aria-pressed')=='true' and page.locator('#map-status').inner_text().split(' — ')[0]==label)
                    page.locator('#map-reset').click()
                    check(prefix+'six images contextual',page.locator('.bkl-context-photo img').count()==6 and page.locator('.bkl-media-card').count()==0)
                    check(prefix+'partner propositions',all(page.locator('#'+x+' .partner-copy h3').is_visible() for x in ['suppliers','sales-partners','growers']))
                    check(prefix+'stakeholder ecosystem',page.locator('.r3-ecosystem svg[role=img]').count()==1)
                    check(prefix+'organisation equal top border',page.locator('.org-grid article').evaluate_all('nodes=>new Set(nodes.map(n=>getComputedStyle(n).borderTopColor)).size===1'))
                    page.evaluate('window.scrollTo(0,0)')
                    page.locator('img[loading=lazy]').evaluate_all("imgs=>imgs.forEach(i=>i.loading='eager')")
                    page.wait_for_function("Array.from(document.images).every(i=>i.complete)")
                    check(prefix+'all images load',page.locator('img').evaluate_all("(imgs)=>imgs.every(i=>i.complete&&i.naturalWidth>0)"))
                    check(prefix+'production indexing',page.locator('meta[name=robots]').get_attribute('content')=='index,follow')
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
