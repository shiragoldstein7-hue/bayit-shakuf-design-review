const {chromium}=require('playwright'),fs=require('fs');const F=process.env.FONT_DIR+'/@fontsource-variable/';
const css=[['Frank Ruhl Libre','frank-ruhl-libre'],['Assistant','assistant'],['Heebo','heebo'],['Noto Serif Hebrew','noto-serif-hebrew'],['Noto Sans Hebrew','noto-sans-hebrew']].flatMap(([n,f])=>[['hebrew','U+0590-05FF,U+20AA,U+200C-2010,U+25CC,U+FB1D-FB4F'],['latin','U+0000-00FF,U+2000-206F,U+2212']].map(([q,u])=>`@font-face{font-family:"${n}";font-weight:300 900;unicode-range:${u};src:url(data:font/woff2;base64,${fs.readFileSync(F+f+'/files/'+f+'-'+q+'-wght-normal.woff2').toString('base64')})}`)).join('');
const store={},log=[];
// same rules as the real declaration: level 0 view,1 interact,3 admin
const allow=(p,uid,lv,w)=>{const [c,id]=p.split('/');if(c=='rents')return lv>=3||(id&&id==uid&&(!w||lv>=1));if(c=='rentreview'||c=='reports'||c=='addresses')return lv>=3;if(c=='rentstats')return w?lv>=3:true;return w?lv>=1:true};
(async()=>{const b=await chromium.launch(),pages=[];
const open=async(uid,lv,o={})=>{const c=await b.newContext({viewport:{width:o.w||390,height:844}}),p=await c.newPage();p.setDefaultTimeout(5000);p.on('pageerror',e=>console.log('ERR',uid,e.message));
 await p.route(u=>!u.href.startsWith('http://127'),r=>r.request().url().includes('googleapis')?r.fulfill({contentType:'text/css',body:css}):r.abort());
 await p.exposeFunction('_get',x=>{if(!allow(x,uid,lv))return 'DENY';if(x.split('/').length%2)return Object.entries(store).filter(([k])=>k.startsWith(x+'/')).map(([k,v])=>[k.split('/')[1],v]);return store[x]??null});
 await p.exposeFunction('_set',async(x,d)=>{if(!allow(x,uid,lv,1)){log.push('DENIED '+uid+' '+x);return 'DENY'}store[x]=d;for(const q of pages)q.evaluate(()=>window._tick&&_tick()).catch(()=>{});return 1});
 await p.addInitScript(([uid,lv,he])=>{if(he)localStorage.setItem('lang','he');const L=[];window._tick=()=>L.forEach(f=>f());const S=(d,id)=>({id,exists:d!=null,data:()=>d,metadata:{fromCache:false}});
  const sub=(path,f,e)=>{const run=async()=>{const r=await _get(path);if(r=='DENY')return e&&e();f(Array.isArray(r)?{docs:r.map(([i,d])=>S(d,i)),metadata:{fromCache:false}}:S(r))};L.push(run);run()};
  const col=c=>({orderBy(){return this},limit(){return this},onSnapshot(f,e){_get(c).then(()=>sub(c,f,e))}});
  window.claude={use:async n=>n=='user'?(uid?{id:async()=>uid,can:async()=>lv>=1,canEdit:async()=>lv>=3}:null):lv<0?null:{collection:col,doc:q=>({get:async()=>{const r=await _get(q);if(r=='DENY')throw 0;return S(r)},set:async d=>{if(await _set(q,d)=='DENY')throw 0},onSnapshot:(f,e)=>sub(q,f,e)})}}},[uid,lv,o.he]);
 pages.push(p);await p.goto('http://127.0.0.1:8774/index.html');await p.evaluate(v=>localStorage.setItem('place',v),o.pl||'3000/1');await p.goto('http://127.0.0.1:8774/index.html#rent');await p.reload();await p.waitForTimeout(2200);return p};
// rents shared outside Beit Shemesh, the message under the official averages, and comparing two cities
const send=async(p,rent)=>{await p.click('[data-askr]:visible');await p.selectOption('#rRooms','4');await p.fill('#rRent',String(rent));await p.fill('#rSince','2025-06');await p.click('#reportForm .primary');await p.waitForTimeout(200)};
const [a,c,d,ow,pub]=await Promise.all([open('uA',1),open('uB',1,{he:1,w:340}),open('uC',1),open('uO',3,{w:1280}),open('uV',0)]);
console.log('ask button contrib/public',await a.locator('#ilRents [data-askr]').isVisible(),await pub.locator('#ilRents [data-askr]').isVisible(),'|',await pub.innerText('#ilRents .noAdd'));
await a.locator('#ilRents').screenshot({path:'R-ask.png'});await c.locator('#ilRents').screenshot({path:'R-ask-he.png'});
await send(a,7000);await a.locator('#rentAdd').screenshot({path:'R-rev.png'});await a.click('#rvSend');await send(c,7400);await c.click('#rvSend');await send(d,7200);await d.click('#rvSend');await d.waitForTimeout(400);
console.log('stored',JSON.stringify(store['rents/uA']));console.log('owner',await ow.innerText('#admBox h3'),'|',(await ow.locator('#admBox .one-rep').first().innerText()).replace(/\n/g,' ').slice(0,120));
for(let i=0;i<3;i++){await ow.locator('[data-adm="1"]').first().click();await ow.waitForTimeout(400);console.log('after',i+1,JSON.stringify(store['rentstats/now'].ci),'BS n',store['rentstats/now'].n)}
await pub.waitForTimeout(300);console.log('public',(await pub.innerText('#ilRents')).replace(/\n+/g,' / ').slice(0,420));
const run=async(p,o)=>{await p.selectOption('#rcRooms',o.r||'4');await p.fill('#rcRent',String(o.v||8500));await p.fill('#rcCity',o.c||'');await p.waitForTimeout(150);if(o.h)await p.fill('#rcHood',o.h);await p.fill('#rcCity2',o.d||'');await p.click('#rcForm .primary');await p.waitForTimeout(250);return (await p.innerText('#rcOut')).replace(/\n+/g,' / ')};
console.log('1',await run(pub,{c:'Jerusalem',h:"Pisgat Ze'ev",d:'Haifa'}));await pub.locator('#rentCheck').screenshot({path:'R-cmp.png'});
console.log('2',await run(c,{c:'ירושלים',h:'גילה',d:'תל אביב'}));await c.locator('#rentCheck').screenshot({path:'R-cmp-he.png'});
console.log('3',await run(d,{c:'Beit Shemesh',d:'Modiin'}));console.log('4',await run(d,{d:'Safed'}));console.log('5',await run(d,{c:'Haifa',h:'zzz',d:'qqzz'}));console.log('6',await run(d,{c:'Beit Shemesh',d:'Haifa',r:'2'}));
await run(a,{c:'Haifa',d:'Eilat'});await a.click('#rcAdd');await a.waitForTimeout(1200);console.log('add moves to',await a.innerText('#sArN3'),await a.inputValue('#rRent'));
const bs=await open('uD',1,{pl:'beit-shemesh/alef'});console.log('bs ask',await bs.locator('#askB [data-askr]').isVisible(),await bs.innerText('#rStL'));await bs.click('#reportForm .primary');console.log(await bs.innerText('#formMsg'));
for(const p of pages)console.log('ovf',await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth));console.log('denied',log.length);await b.close()})()
