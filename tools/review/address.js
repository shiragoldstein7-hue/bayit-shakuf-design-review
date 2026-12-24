// the search for any address: what it lists, and where it takes you
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch(),W=+process.argv[3]||390,L=process.argv[2]||'en';
const Q=(process.argv[4]||'').split('|');await Promise.all(Q.map(async(q,i)=>{const p=await (await b.newContext({viewport:{width:W,height:W<500?844:900}})).newPage();p.setDefaultTimeout(9000);p.on('pageerror',e=>console.log('ERR',q,e.message));
await p.route(u=>u.href.endsWith('index.html'),async r=>{const x=await r.fetch();r.fulfill({response:x,body:(await x.text()).replace('const PLACES=[','window.__e=x=>eval(x);const PLACES=[')})});
await p.route(u=>!/^(http:\/\/127|data:)/.test(u.href),r=>r.abort());await p.addInitScript(l=>localStorage.setItem('lang',l),L);await p.goto('http://127.0.0.1:8774/index.html#map');await p.waitForTimeout(900);
try{await p.fill('#aq',q);await p.waitForSelector('#aqR li[data-i],#aqR .none:not(:has-text("Loading"))');await p.waitForTimeout(900);const li=(await p.locator('#aqR li').allInnerTexts()).slice(0,4).map(x=>x.replace(/\n/g,' '));
if(!i)await p.screenshot({path:`AD-${L}${W}-list.png`});await p.press('#aq','Enter');await p.waitForTimeout(2600);
console.log('['+q+']',li.join(' ; '),'=>',await p.evaluate(()=>__e("(natOn?'COUNTRY '+$('ntI').innerText:plC+'/'+plH+' '+($('mapInfo').hidden?'no card':$('mapInfo').innerText)).replace(/\\n+/g,' ').slice(0,170)+' | pin '+document.querySelectorAll('.adP').length+' ovf '+(document.documentElement.scrollWidth-innerWidth)")));
await p.screenshot({path:`AD-${L}${W}-${i}.png`})}catch(e){console.log('FAIL',q,e.message.slice(0,120))}}));await b.close()})()
