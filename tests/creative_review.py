import json, pathlib, subprocess, threading, functools, re
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path.cwd(); OUT=ROOT/'qa-output'; OUT.mkdir(exist_ok=True)
BASE='197138de38285a562ad00d4b4b9f073210b69355'
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT/'site')))
threading.Thread(target=server.serve_forever,daemon=True).start()
base='http://127.0.0.1:'+str(server.server_port); results=[]; densities=[]
def check(label,ok,detail=None): results.append({'check':label,'pass':bool(ok),'detail':detail})
for p in ['site/assets/site.css','site/assets/01_BEKALY_Wordmark_Slogan_Color_V0.2.svg','site/assets/02_BEKALY_Wordmark_Color_V0.2.svg','site/assets/03_BEKALY_Symbol_A_Color_V0.2.svg','site/assets/bridge-light.webp']:
    check('protected asset '+p,(ROOT/p).read_bytes()==subprocess.check_output(['git','show',BASE+':'+p]))
with sync_playwright() as pw:
    for engine in ['chromium','firefox','webkit']:
        browser=getattr(pw,engine).launch(headless=True)
        for lang,path in [('EN','/'),('TR','/tr/')]:
            old=subprocess.check_output(['git','show',BASE+(':site/index.html' if lang=='EN' else ':site/tr/index.html')]).decode()
            prior=browser.new_page(java_script_enabled=False)
            prior.set_content(old)
            baseline=prior.locator('main').inner_text().split()
            protected=prior.locator('[data-content]').evaluate_all("(n)=>Object.fromEntries(n.map(x=>[x.dataset.content,x.textContent.trim()]))")
            prior.close()
            for width in [1440,768,390,320]:
                prefix=f'{engine} {lang} {width} '; page=browser.new_page(viewport={'width':width,'height':900 if width==1440 else 844},reduced_motion='reduce')
                errors=[]; failed=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('response',lambda r:failed.append(r.url) if r.status>=400 else None)
                try:
                    response=page.goto(base+path,wait_until='networkidle');check(prefix+'HTTP',response.status==200)
                    page.evaluate('async()=>{await document.fonts.ready}')
                    check(prefix+'Inter fonts loaded',page.evaluate("Array.from(document.fonts).filter(f=>f.status==='loaded').length>=2"))
                    check(prefix+'8 visual scenes',page.locator('main>section').evaluate_all('n=>n.map(x=>x.id).join(",")')=='home,about,focus,product-focus,outcomes,partnerships,expertise,contact')
                    check(prefix+'single H1',page.locator('h1').count()==1)
                    check(prefix+'distinct scene backgrounds',page.locator('main>section').evaluate_all('n=>new Set(n.map(x=>getComputedStyle(x).backgroundColor)).size>=7'))
                    visible=len(page.locator('main').inner_text().split()); reduction=1-visible/len(baseline);densities.append(dict(engine=engine,lang=lang,width=width,before=len(baseline),after=visible,reduction=reduction))
                    check(prefix+'visible words reduced >=60%',reduction>=.60,dict(before=len(baseline),after=visible,reduction=reduction))
                    check(prefix+'no horizontal overflow',page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))
                    check(prefix+'heritage picture and copy alignment',page.evaluate('''()=>{const a=document.querySelector('.v4-heritage-photo').getBoundingClientRect(),b=document.querySelector('.v4-heritage-copy').getBoundingClientRect();return innerWidth>700 ? a.right<=b.left+1&&Math.abs(a.top-b.top)<200&&a.height>=420 : a.bottom<=b.top+1}'''))
                    if width<=700:
                        check(prefix+'mobile role media and copy share a row',page.locator('.v4-role').evaluate_all('''ns=>ns.every(n=>{const a=n.querySelector('figure').getBoundingClientRect(),b=n.querySelector('.v4-role-copy').getBoundingClientRect();return Math.abs(a.top-b.top)<2&&a.right<=b.left+1})'''))
                    if width in [1440,390]:
                        check(prefix+'primary CTA initial viewport',page.locator('[data-content="hero.cta"]').evaluate('(e)=>{const r=e.getBoundingClientRect();return r.top>=0 && r.bottom<=innerHeight}'))
                    check(prefix+'supplier CTA',page.locator('[data-content="hero.cta"]').get_attribute('href')=='#suppliers')
                    check(prefix+'no expanded details on first load',page.locator('details[open]').count()==0)
                    check(prefix+'no duplicate IDs',page.locator('[id]').evaluate_all('n=>new Set(n.map(x=>x.id)).size===n.length'))
                    check(prefix+'all anchors resolve',page.locator('a[href^="#"]').evaluate_all('(n)=>n.every(x=>x.hash&&document.getElementById(decodeURIComponent(x.hash.slice(1))))'))
                    check(prefix+'six contextual images',page.locator('.bkl-context-photo img').count()==6)
                    check(prefix+'four functions',page.locator('.r3-functions article').count()==4)
                    check(prefix+'plant visual',page.locator('.bkl-plant-core svg[role=img]').count()==1)
                    check(prefix+'seven technology families',page.locator('.bkl-tech-families span').count()==7)
                    check(prefix+'six outcomes',page.locator('.r3-outcomes>div').count()==6)
                    check(prefix+'six project steps',page.locator('#process .step').count()==6)
                    check(prefix+'three role scenes',page.locator('.v4-role').count()==3)
                    check(prefix+'three role email links',page.locator('.r3-contact-roles a[href^="mailto:info@bekaly.org?subject="]').count()==3)
                    check(prefix+'actual geography',page.locator('#market-map .r3-land').count()>20 and page.locator('#market-map .r3-turkiye').count()==1)
                    check(prefix+'focus points',page.locator('.bkl-focus-province').count()==7)
                    check(prefix+'stakeholder ecosystem',page.locator('.r3-ecosystem svg[role=img]').count()==1)
                    check(prefix+'disclosure',page.locator('.v4-media-note').is_visible())
                    check(prefix+'protected founder facts',page.locator('[data-content]').evaluate_all("(n)=>Object.fromEntries(n.map(x=>[x.dataset.content,x.textContent.trim()]))").get('founder.bio')==protected.get('founder.bio'))
                    for k in ['founder.name','founder.role','about.name.full']:
                        check(prefix+'protected '+k,page.locator('[data-content="'+k+'"]').text_content().strip()==protected[k])
                    check(prefix+'indexing',page.locator('meta[name=robots]').get_attribute('content')=='index,follow')
                    page.locator('img[loading=lazy]').evaluate_all("imgs=>imgs.forEach(i=>i.loading='eager')")
                    page.wait_for_function("Array.from(document.images).every(i=>i.complete)")
                    check(prefix+'all images decoded',page.locator('img').evaluate_all('n=>n.every(i=>i.complete&&i.naturalWidth>0)'))
                    if engine=='chromium':
                        page.screenshot(path=str(OUT/f'{lang}_{width}_hero.png'))
                        page.screenshot(path=str(OUT/f'{lang}_{width}_full.png'),full_page=True)
                        if width in [1440,390]:
                            for id in ['about','focus','product-focus','outcomes','partnerships','expertise','contact']:
                                page.locator('#'+id).screenshot(path=str(OUT/f'{lang}_{width}_{id}.png'))
                    original_view=page.locator('#market-map').get_attribute('viewBox')
                    page.locator('.map-select[data-city="izmir"]').click()
                    check(prefix+'map zoom',page.locator('#market-map').get_attribute('viewBox')!=original_view and page.locator('.map-select[data-city="izmir"]').get_attribute('aria-pressed')=='true')
                    page.locator('#map-reset').click();check(prefix+'map reset',page.locator('#market-map').get_attribute('viewBox')==original_view)
                    page.locator('.v4-map > details > summary').click()
                    for city,label in [('manisa','Manisa'),('denizli','Denizli'),('kinik','Kınık'),('demre','Demre'),('kumluca','Kumluca'),('aksu','Aksu'),('serik','Serik'),('antalya','Antalya')]:
                        page.locator('.map-select[data-city="'+city+'"]').click();check(prefix+'map '+city,page.locator('.map-select[data-city="'+city+'"]').get_attribute('aria-pressed')=='true' and page.locator('#map-status').inner_text().split(' — ')[0]==label)
                    page.locator('#map-reset').click();page.locator('.v4-map > details > summary').click()
                    for d in page.locator('details.v4-detail').all():
                        d.locator(':scope > summary').click();check(prefix+'details opens',d.get_attribute('open') is not None);d.locator(':scope > summary').click()
                    page.locator('#approach > details > summary').click();before=page.locator('#bridge-left').inner_text();page.locator('#bridge-next').click();check(prefix+'bridge interaction',page.locator('#bridge-left').inner_text()!=before);page.locator('#approach > details > summary').click()
                    if width<1100:
                        page.locator('#menuToggle').click();check(prefix+'menu opens',page.locator('#menuToggle').get_attribute('aria-expanded')=='true');page.keyboard.press('Escape');check(prefix+'menu closes',page.locator('#menuToggle').get_attribute('aria-expanded')=='false')
                    page.goto(base+path+'#founder',wait_until='networkidle');check(prefix+'direct deep link expands detail',page.locator('#founder').is_visible())
                    page.goto(base+path+'#contact',wait_until='networkidle');check(prefix+'email link',page.locator('a[href="mailto:info@bekaly.org"]').count()>=1)
                    page.locator('#language').click();check(prefix+'language and hash',page.url==base+('/tr/' if lang=='EN' else '/')+'#contact')
                    page.go_back(wait_until='networkidle');check(prefix+'history',page.url==base+path+'#contact')
                    check(prefix+'no JS/HTTP errors',not errors and not failed,dict(js=errors,http=failed))
                except Exception as e:check(prefix+'exception',False,str(e))
                finally: page.close()
            p=browser.new_page(viewport={'width':390,'height':844},java_script_enabled=False);p.goto(base+path,wait_until='networkidle');check(engine+' '+lang+' no JS content/menu',p.locator('h1').is_visible() and p.locator('#nav').is_visible());p.close()
        browser.close()
server.shutdown();(OUT/'checks.json').write_text(json.dumps(results,indent=2,ensure_ascii=False));(OUT/'density.json').write_text(json.dumps(densities,indent=2))
passed=sum(x['pass'] for x in results);print(f'{passed}/{len(results)} checks passed')
print('DENSITY',json.dumps(densities,ensure_ascii=False))
for x in results:
    if not x['pass']: print(json.dumps(x,ensure_ascii=False))
assert passed==len(results)
