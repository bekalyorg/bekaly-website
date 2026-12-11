import subprocess, urllib.request, hashlib, json, pathlib
base='6b0f2df28960fd181be0881af9ea47da7f098c86'
root='https://www.bekaly.org'
paths={'/':'index.html','/tr/':'tr/index.html','/robots.txt':'robots.txt','/sitemap.xml':'sitemap.xml','/assets/creative.css':'assets/creative.css','/assets/site.js':'assets/site.js','/assets/site.css':'assets/site.css'}
results=[]
for url,p in paths.items():
    expected=subprocess.check_output(['git','show',base+':site/'+p])
    try:
        req=urllib.request.Request(root+url,headers={'User-Agent':'BEKALY read-only release audit','Cache-Control':'no-cache','Accept-Encoding':'identity'})
        with urllib.request.urlopen(req,timeout=15) as response:
            actual=response.read()
            norm=lambda b:b.replace(b'<!--email_off-->',b'').replace(b'<!--/email_off-->',b'')
            same=(norm(actual)==norm(expected)) if p.endswith('.html') else actual==expected
            results.append({'path':url,'status':response.status,'url':response.geturl(),'matches_03_2':same,'sha256':hashlib.sha256(actual).hexdigest(),'expected_sha256':hashlib.sha256(expected).hexdigest()})
    except Exception as e: results.append({'path':url,'error':str(e),'matches_03_2':False})
out=pathlib.Path('qa-output');out.mkdir(exist_ok=True)
(out/'live-audit-03.2.json').write_text(json.dumps(results,indent=2))
for r in results: print('LIVE AUDIT',json.dumps(r))
print(f"LIVE AUDIT MATCH: {sum(r['matches_03_2'] for r in results)}/{len(results)}")
assert all(r['matches_03_2'] and r.get('status')==200 for r in results)
