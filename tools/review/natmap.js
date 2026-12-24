const {chromium}=require('playwright');const [L,W]=[process.argv[2],+process.argv[3]];
(async()=>{const b=await chromium.launch(),c=await b.newContext({viewport:{width:W,height:900},locale:L=='he'?'he-IL':'en-US'}),p=await c.newPage();p.setDefaultTimeout(9000);p.on('pageerror',e=>console.log('ERR',e.message));
await p.route('**/index.html',async r=>{const x=await r.fetch();r.fulfill({response:x,body:(await x.text()).replace('const PLACES=[','window.__e=x=>eval(x);const PLACES=[')})});const E=f=>p.evaluate(x=>window.__e(x),'('+f.toString()+')()');
await p.route(u=>!/^(http:\/\/127|data:|blob:)/.test(u.href),r=>r.abort());const sh=async n=>{await p.waitForTimeout(500);await p.screenshot({path:`N-${L}${W}-${n}.png`})},of=async n=>{const o=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth);if(o>0)console.log('OVERFLOW',n,o)};
await p.goto('http://127.0.0.1:8774/index.html');await p.evaluate(l=>{localStorage.clear();localStorage.setItem('lang',l)},L);await p.goto('http://127.0.0.1:8774/index.html#map');await p.reload();await p.waitForSelector('.ntP');await sh(1);await of(1);
console.log('labels',await p.evaluate(()=>[...document.querySelectorAll('.ntP text:not(.pr)')].map(x=>x.textContent).join('|')));
await p.locator('.ntP[data-nc="5000"]').first().click();await sh(2);await of(2);console.log((await p.innerText('#ntI')).replace(/\n/g,' '),'zoomed',await p.evaluate(()=>[...document.querySelectorAll('.ntP rect')].length));
await E(()=>{natFocus('5000',PLACES.find(c=>c.id=='5000').hoods.find(h=>/Afeka/.test(h.en)).id);natDraw();natInfo()});await sh(3);await of(3);
await p.click('[data-ntb=prices]');await p.waitForTimeout(1500);await sh(4);await of(4);console.log(await E(()=>[curScreen,$('plName').textContent,$('ltK').textContent,document.querySelectorAll('#ltL li').length].join(' ~ ')));await E(()=>lately&&$('lately').scrollIntoView());await sh(5);
await p.click('#sWh');await p.waitForTimeout(500);await sh(6);console.log('where',await E(()=>[curScreen,natOn,ntSel.h.en].join(' ')));
await p.click('[data-ntb=map]');await p.waitForTimeout(1200);await sh(7);await of(7);
await E(()=>{const s=Object.values(B).sort((a,b)=>b.rows.length-a.rows.length)[0];choose({k:'b',b:s})});await sh(8);console.log('bld',await E(()=>[curScreen,mvb.w|0,$('mapInfo').hidden,document.getElementById('mapInfo').innerText.replace(/\n/g,' ').slice(0,90)].join(' ')));
await E(()=>{const s=Object.values(B).sort((a,b)=>b.rows.length-a.rows.length)[0];choose({k:'s',s:s.st})});console.log('street',await E(()=>[curScreen,mvb.w|0,$('q').value].join(' ')));
await E(()=>{mvb={...mHome};for(let i=0;i<5;i++)mapZoom(1.35)});await p.waitForTimeout(500);console.log('out->country',await E(()=>natOn));
await E(()=>{for(let i=0;i<12;i++)natZoom(1/1.6)});await p.waitForTimeout(1500);console.log('in->buildings',await E(()=>[natOn,$('plName').textContent].join(' ')));
await b.close()})().catch(e=>{console.log('FAIL',e.message);process.exit(1)})
