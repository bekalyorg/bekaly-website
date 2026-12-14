(()=>{
const $=s=>document.querySelector(s),imgs=[...document.querySelectorAll('#home figure img')],tabs=[...document.querySelectorAll('.lk-tabs button')];let tr=document.documentElement.lang==='tr',i=0,play=!matchMedia('(prefers-reduced-motion:reduce)').matches,timer,x;let t=(a,b)=>tr?b:a;
function scene(n,manual=false){i=(n+3)%3;if(manual)play=false;imgs.forEach((v,k)=>{v.classList.toggle('on',k===i);v.setAttribute('aria-hidden',k!==i);tabs[k].classList.toggle('on',k===i);tabs[k].setAttribute('aria-pressed',k===i)});clearTimeout(timer);$('#pause').textContent=play?'Ⅱ':'▶';$('#pause').ariaLabel=play?t('Pause','Duraklat'):t('Play','Oynat');if(play&&!document.hidden)timer=setTimeout(()=>scene(i+1),8000)}
let pos=0,running=!matchMedia('(prefers-reduced-motion:reduce)').matches,clock,shown=false;
const v=$('#vista');
function paint(){
let caption=t(['Aegean · Table grapes','Kumluca · Greenhouse vegetables','Central Anatolia · Wheat harvest','Eastern Black Sea · Tea gardens'],['Ege · Sofralık üzüm','Kumluca · Örtüaltı sebze','İç Anadolu · Buğday hasadı','Doğu Karadeniz · Çay bahçeleri'])[pos];
$('#pc').textContent='0'+(pos+1)+' / 04　'+caption;v.ariaLabel=caption;
$('#pd').textContent=t('Illustrative landscapes generated with AI.','Yapay zekâ ile oluşturulmuş temsili manzaralar.');
$('#back').ariaLabel=t('Previous','Önceki');$('#ahead').ariaLabel=t('Next','Sonraki');$('#hold').ariaLabel=running?t('Pause','Duraklat'):t('Play','Oynat');$('#hold').textContent=running?'Ⅱ':'▶';
[...v.children].forEach((d,j)=>d.classList.toggle('active',j===pos));
clearTimeout(clock);if(running&&shown&&!document.hidden)clock=setTimeout(()=>{pos=(pos+1)%4;paint()},8500)}
function change(k){running=false;pos=(pos+k+4)%4;paint()}
$('#back').onclick=()=>change(-1);$('#ahead').onclick=()=>change(1);$('#hold').onclick=()=>{running=!running;paint()};
let startX;v.ontouchstart=e=>startX=e.touches[0].clientX;v.ontouchend=e=>{let dx=startX-e.changedTouches[0].clientX;if(Math.abs(dx)>42)change(Math.sign(dx))};
new IntersectionObserver(([o])=>{shown=o.isIntersecting;paint()},{threshold:.25}).observe(v);document.addEventListener('visibilitychange',paint);
function copy(){

$('#ph').innerHTML=t('Strengthening the global competitiveness of <em>Turkish agriculture.</em>','Türkiye tarımının <em>küresel rekabet gücünü</em> artırmak.');
$('#pt').textContent=t('From Aegean table grape vineyards to the greenhouses of Kumluca, we look for technologies that help growers meet buyer expectations, manage costs and negotiate better terms.','Ege’nin sofralık üzüm bağlarında ve Kumluca’nın sebze seralarında üreticilerin kaliteyi korumasına ve maliyetlerini yönetmesine yardımcı olacak teknolojileri seçiyoruz. Amacımız, üreticilerin dünya pazarlarında pazarlık gücünü artırmak.');
paint();
tabs.forEach((b,k)=>{b.textContent=t(['Vineyard','Dealer','Discovery'],['Bağ','Bayi','Keşif'])[k];b.onclick=()=>scene(k,true);imgs[k].alt=t(['A walk through Aegean vines','Reviewing trial data at a dealership','Local pepper farmer showing a leaf to a researcher'],['Ege bağlarında görüşme','Bayide deneme sonuçlarının değerlendirilmesi','Biber yaprağını araştırmacıya gösteren yerel çiftçi'])[k]});scene(i)}
$('#pause').onclick=()=>{play=!play;scene(i)};function draft(){let date=$('#date').value,zone=Intl.DateTimeFormat().resolvedOptions().timeZone;let body=t('Hello BEKALY, I would like to arrange an online meeting.','Merhaba, çevrim içi bir görüşme planlamak istiyorum.')+(date?'\n'+t('Preferred time','Tercih ettiğim saat')+' — '+date.replace('T',' ')+' ('+zone+')':'')+'\n'+t('Company / topic','Şirket / konu')+' — ';$('#send').href='mailto:info@bekaly.org?subject='+encodeURIComponent(t('Meeting request','Görüşme talebi'))+'&body='+encodeURIComponent(body)}
$('#date').oninput=draft;$('#meet').onclick=e=>{e.preventDefault();scene(i,true);$('#title').textContent=t('Request a meeting','Görüşme talebi');$('#demo').textContent=t('Send the draft from your email app. We will confirm the time by email.','Taslağı e-posta uygulamanızdan gönderin. Görüşme saatini e-postayla teyit edeceğiz.');$('#when').textContent=t('Preferred local time (optional)','Yerel saat tercihiniz (isteğe bağlı)');$('#send').textContent=t('Open email draft ↗','E-posta taslağını aç ↗');draft();$('#lk-address').textContent='info@bekaly.org';$('#closebtn').textContent=t('Close','Kapat');$('#booking').showModal()};$('#home figure').ontouchstart=e=>x=e.touches[0].clientX;$('#home figure').ontouchend=e=>{let dx=x-e.changedTouches[0].clientX;if(Math.abs(dx)>45)scene(i+Math.sign(dx),true)};document.addEventListener('visibilitychange',()=>scene(i));
$('#motion').addEventListener('click',()=>{running=play=!document.body.classList.contains('motion-paused');scene(i);paint()});
copy()})();