const {chromium}=require('playwright'),fs=require('fs');
(async()=>{const b=await chromium.launch();await Promise.all([[390,844],[1280,900]].map(async([w,h])=>{const p=await (await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:w<500?2:1})).newPage();
await p.route(u=>u.href.endsWith('index.html'),async r=>{const x=await r.fetch();r.fulfill({response:x,body:(await x.text()).replace('const PLACES=[','window.__e=x=>eval(x);const PLACES=[')})});
await p.route(u=>!u.href.startsWith('http://127'),r=>r.abort());p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('http://127.0.0.1:8774/index.html#map');await p.waitForTimeout(1500);
await p.evaluate(()=>{__e('natGo()')});await p.waitForTimeout(900);
for(const s of [100,40,14,5]){await p.evaluate(s=>{__e(`nv={x:nX(35.21),y:nY(31.77),s:${s}};natDraw()`)},s);await p.waitForTimeout(300);await (await p.$('#nat .mapbox')).screenshot({path:`Z-${w}-${s}.png`})}
await p.evaluate(()=>__e(`natInto('3000','7')`));await p.waitForTimeout(2500);await (await p.$('#map .mapbox')).screenshot({path:`Z-${w}-n0.png`});
for(let i=1;i<5;i++){await p.click('#map .mapctl [data-tz=mapIn]');await p.waitForTimeout(350);if(i%2==0)await (await p.$('#map .mapbox')).screenshot({path:`Z-${w}-n${i}.png`})}
}));await b.close()})()
