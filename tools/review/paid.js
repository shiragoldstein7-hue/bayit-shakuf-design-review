// sharing what you paid: buyers send, the owner checks, a price shows from 3 people, and the public never reads a report
const {chromium}=require('playwright'),fs=require('fs');const F=process.env.FONT_DIR+'/@fontsource-variable/';
const css=[['Frank Ruhl Libre','frank-ruhl-libre'],['Assistant','assistant'],['Heebo','heebo'],['Noto Serif Hebrew','noto-serif-hebrew'],['Noto Sans Hebrew','noto-sans-hebrew']].flatMap(([n,f])=>[['hebrew','U+0590-05FF,U+20AA,U+200C-2010,U+25CC,U+FB1D-FB4F'],['latin','U+0000-00FF,U+2000-206F,U+2212']].map(([q,u])=>`@font-face{font-family:"${n}";font-weight:300 900;unicode-range:${u};src:url(data:font/woff2;base64,${fs.readFileSync(F+f+'/files/'+f+'-'+q+'-wght-normal.woff2').toString('base64')})}`)).join('');
const store={},log=[];
// same rules as the real declaration: level 0 view,1 interact,3 admin
const allow=(p,uid,lv,w)=>{const [c,id]=p.split('/');if(c=='rents'||c=='paid')return lv>=3||(id&&id==uid&&(!w||lv>=1));if(c=='rentreview'||c=='paidreview'||c=='reports'||c=='addresses')return lv>=3;if(c=='rentstats'||c=='paidstats')return w?lv>=3:true;return w?lv>=1:true};
(async()=>{const b=await chromium.launch(),pages=[];
const open=async(uid,lv,o={})=>{const c=await b.newContext({viewport:{width:o.w||390,height:844}}),p=await c.newPage();p.setDefaultTimeout(5000);p.on('pageerror',e=>console.log('ERR',uid,e.message));
 await p.route(u=>!u.href.startsWith('http://127'),r=>r.request().url().includes('googleapis')?r.fulfill({contentType:'text/css',body:css}):r.abort());
 await p.exposeFunction('_get',x=>{if(!allow(x,uid,lv))return 'DENY';if(x.split('/').length%2)return Object.entries(store).filter(([k])=>k.startsWith(x+'/')).map(([k,v])=>[k.split('/')[1],v]);return store[x]??null});
 await p.exposeFunction('_set',async(x,d)=>{if(!allow(x,uid,lv,1)){log.push('DENIED '+uid+' '+x);return 'DENY'}store[x]=d;for(const q of pages)q.evaluate(()=>window._tick&&_tick()).catch(()=>{});return 1});
 await p.addInitScript(([uid,lv,he])=>{if(he)localStorage.setItem('lang','he');const L=[];window._tick=()=>L.forEach(f=>f());const S=(d,id)=>({id,exists:d!=null,data:()=>d,metadata:{fromCache:false}});
  const sub=(path,f,e)=>{const run=async()=>{const r=await _get(path);if(r=='DENY')return e&&e();f(Array.isArray(r)?{docs:r.map(([i,d])=>S(d,i)),metadata:{fromCache:false}}:S(r))};L.push(run);run()};
  const col=c=>({orderBy(){return this},limit(){return this},onSnapshot(f,e){_get(c).then(()=>sub(c,f,e))}});
  window.claude={use:async n=>n=='user'?(uid?{id:async()=>uid,can:async()=>lv>=1,canEdit:async()=>lv>=3}:null):lv<0?null:{collection:col,doc:q=>({get:async()=>{const r=await _get(q);if(r=='DENY')throw 0;return S(r)},set:async d=>{if(await _set(q,d)=='DENY')throw 0},onSnapshot:(f,e)=>sub(q,f,e)})}}},[uid,lv,o.he]);
 pages.push(p);await p.goto('http://127.0.0.1:8774/index.html#paid');await p.waitForTimeout(1000);return p};

const ok=(n,v,x='')=>console.log(v?'ok  ':'FAIL',n,x);
const send=async(p,town,price,o={})=>{await p.fill('#pdPl','');await p.type('#pdPl',town);await p.waitForSelector('#pdPlR li[role=option]');await p.click('#pdPlR li[role=option]');await p.check('#pdW input[value='+(o.w||'o')+']');await p.selectOption('#pdR',o.r||'5');await p.fill('#pdPr',price);await p.fill('#pdM',o.m||'2025-06');if(o.s)await p.fill('#pdS',o.s);await p.click('#pdForm .primary');await p.waitForTimeout(200);if(o.shot)await p.screenshot({path:o.shot+'.png',fullPage:true});await p.click('#pdGo');await p.waitForTimeout(400)};
const [a,c,d,ow,pub]=await Promise.all([open('uA',1),open('uB',1,{w:1280}),open('uC',1,{he:1}),open('uO',3),open('uV',0)]);
ok('public sees no form',!await pub.isVisible('#pdForm')&&await pub.isVisible('#s-paid .soon'));await pub.screenshot({path:'P-pub.png',fullPage:true});
await a.screenshot({path:'P-form.png',fullPage:true});await d.screenshot({path:'P-form-he.png',fullPage:true});
for(const [f,want] of [[async()=>{},/town/],[async()=>{await a.type('#pdPl','neriya');await a.waitForSelector('#pdPlR li[role=option]');await a.keyboard.press('ArrowDown');await a.keyboard.press('Enter')},/bought from/],[()=>a.check('#pdW input[value=o]'),/rooms/],[()=>a.selectOption('#pdR','5'),/price/],[()=>a.fill('#pdPr','1.85'),/price/],[()=>a.fill('#pdPr','₪1,850,000'),/month/],[()=>a.fill('#pdM','2031-01'),/future/]]){await f();await a.click('#pdForm .primary');const m=await a.innerText('#pdErr');ok('asks: '+want,want.test(m),m)}
ok('town chosen by keyboard',await a.inputValue('#pdPl')=='Neria');await a.reload();await a.waitForTimeout(1000);
await send(a,'Neria','2,000,000',{shot:'P-review',s:'130'});ok('sent',/Thank you/.test(await a.innerText('#pdMsg')),await a.innerText('#pdMine'));
await send(c,'neriya','2110000');await send(d,'נריה','2,300,000',{shot:'P-review-he'});
await ow.waitForTimeout(300);ok('owner has 3 to check',/\(3\)/.test(await ow.innerText('#pdAdm h3')));await ow.screenshot({path:'P-owner.png',fullPage:true});
ok('nothing public before checking',!store['paidstats/now']?.g?.length);
for(let i=0;i<3;i++){await ow.click('[data-pda="1"]');await ow.waitForTimeout(400);ok('counted '+(i+1),(store['paidstats/now']?.g?.length||0)==(i==2?1:0))}
console.log(JSON.stringify(store['paidstats/now']));await pub.waitForTimeout(300);ok('public sees the group price',/Neria/.test(await pub.innerText('#pdAll'))&&/2\.1M/.test(await pub.innerText('#pdAll')),await pub.innerText('#pdAll'));
ok('public cannot read reports',await pub.evaluate(async()=>{const d=await claude.use('db');let n=0;for(const x of['paid/uA','paidreview/uA'])try{await d.doc(x).get()}catch(e){n++}return n==2}));
ok('buyer cannot read or write another one',await a.evaluate(async()=>{const d=await claude.use('db');let n=0;try{await d.doc('paid/uB').get()}catch(e){n++}try{await d.doc('paid/uB').set({items:{}})}catch(e){n++}try{await d.doc('paidstats/now').set({g:[]})}catch(e){n++}return n==3}));
// one person sending three times is still one person
await send(a,'Talmon','1900000');await send(a,'Talmon','1950000');await send(a,'Talmon','1990000');for(let i=0;i<3;i++){await ow.click('[data-pda="1"]');await ow.waitForTimeout(400)}ok('one person three times shows nothing',store['paidstats/now'].g.length==1);
const g=await ow.evaluate(()=>{const L=(n,h,r)=>Array.from({length:n},(_,i)=>({u:h+r+i,r:{c:'5000',h,w:'o',rooms:r,price:3e6+i*1e5,when:'2025-01'}}));return [pdCalc([...L(3,'1','4'),...L(1,'1','3')]).map(x=>[x.h,x.k,x.n].join()),pdCalc([...L(3,'1','4'),...L(2,'2','4')]).map(x=>[x.h,x.k,x.n].join()),pdCalc([...L(2,'1','4'),...L(1,'2','4')]).map(x=>[x.h,x.k,x.n].join()),pdCalc(L(2,'1','4')).length]});ok('groups',JSON.stringify(g)==JSON.stringify([['1,3.5-4,3'],['1,3.5-4,3'],[',3.5-4,3'],0]),JSON.stringify(g));
const n0=Object.keys(store['paid/uA'].items).length;await a.locator('[data-pdx]').last().click();await a.waitForTimeout(100);ok('asks before deleting',Object.keys(store['paid/uA'].items).length==n0);await a.evaluate(()=>{const k=Object.entries(pdMy).find(([,r])=>r.price==2000000)[0];pdDel=k;pdDraw();document.querySelector(`[data-pdx="${k}"]`).click()});await a.waitForTimeout(600);ok('deleted',Object.keys(store['paid/uA'].items).length==n0-1);ok('group price goes when only 2 are left',store['paidstats/now'].g.length==0);
// from the map card of a town with no sales, and from the Prices page
await a.evaluate(()=>go('map'));await a.waitForTimeout(800);await a.fill('#aq','neriya');await a.waitForSelector('#aqR li[role=option]');await a.click('#aqR li[role=option]');await a.waitForSelector('[data-pd]');await a.locator('[data-pd]:visible').first().screenshot({path:'P-pin.png'});await a.locator('[data-pd]:visible').first().click();await a.waitForTimeout(400);ok('map card opens the form for Neria',await a.inputValue('#pdPl')=='Neria');
await a.evaluate(()=>go('prices'));await a.waitForTimeout(500);await a.locator('#pdHere [data-pd]').click();await a.waitForTimeout(300);ok('prices page opens the form',/Beit Shemesh/.test(await a.inputValue('#pdPl'))&&await a.inputValue('#pdH')=='alef');
await a.click('[data-lang=he]');await a.waitForTimeout(300);ok('Hebrew keeps the place',await a.inputValue('#pdPl')=='בית שמש'&&await a.inputValue('#pdH')=='alef');
await pub.evaluate(()=>go('prices'));await pub.waitForTimeout(400);ok('public has no dead button',!await pub.locator('[data-pd]:visible').count());
for(const [p,n] of [[a,'phone'],[c,'wide'],[d,'he']])ok('no sideways scroll '+n,await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
console.log('refused writes:',log.join(', '));await b.close()})()
