const {chromium}=require('playwright');const pl=require('../../site/places.json').cities;
(async()=>{const b=await chromium.launch(),c=await b.newContext({viewport:{width:360,height:800}}),p=await c.newPage();let cur='';p.on('pageerror',e=>console.log('ERR',cur,e.message));
await p.route(u=>!u.href.startsWith('http://127')&&!u.href.startsWith('data:'),r=>r.abort());
const s=pl.filter(x=>x[3]<=3).slice(0,3).concat(pl.filter(x=>x[3]>20&&x[3]<60).slice(0,2),pl.filter(x=>x[1]=='Khawaled'),pl.filter(x=>x[1]=='Klahim'||x[1]=='Sansana'));
await p.goto('http://127.0.0.1:8774/index.html');
for(const x of s){cur=x[1];await p.evaluate(v=>localStorage.setItem('place',v),x[0]+'/'+x[4][0][0]);const o=[];for(const h of ['prices','map','street','rent','home']){await p.goto('http://127.0.0.1:8774/index.html?'+Math.random()+'#'+h);await p.waitForTimeout(700);o.push(h+':'+await p.evaluate(()=>(document.documentElement.scrollWidth>innerWidth?'OVERFLOW ':'')+(/undefined|NaN|Infinity/.exec(document.body.innerText)||'ok')));
if(h=='prices'){console.log(cur,x[3],await p.evaluate(()=>document.getElementById('headline').textContent+' | '+document.getElementById('ltK').textContent));await p.screenshot({path:'tiny-'+cur+'.png',fullPage:false});if(await p.locator('#sWh').isVisible()){await p.click('#sWh');await p.waitForTimeout(500);await p.screenshot({path:'tinym-'+cur+'.png'})}else console.log('no where button')}}console.log('  ',o.join(' '))}
await b.close()})().catch(e=>{console.log('FAIL',e.message)})
