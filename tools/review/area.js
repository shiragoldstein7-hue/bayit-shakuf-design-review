// typing an area's name must find it in every search box: the street box, the prices box, the area list and the map
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch(),SH=process.env.SHOTS||'';let bad=0;
const run=async(l,w,place,list)=>{const c=await b.newContext({viewport:{width:w,height:w<500?844:900}}),p=await c.newPage();p.setDefaultTimeout(12000);p.on('pageerror',e=>{bad++;console.log('ERR',e.message)});
await p.route(u=>!/^(http:\/\/127|data:)/.test(u.href),r=>r.abort());await p.addInitScript(([l,x])=>{try{localStorage.setItem('lang',l);localStorage.setItem('place',x)}catch(e){}},[l,place]);
for(const [q,want] of list){for(const [scr,box,ul] of [['street','#q','#sResults'],['prices','#q2','#sResults2'],['map','#aq','#aqR'],['list','#plQ','#plHoods']]){
await p.goto('about:blank');await p.goto('http://127.0.0.1:8774/index.html#'+(scr=='list'?'street':scr));await p.waitForFunction(()=>!document.body.classList.contains('nodata')).catch(()=>{});
if(scr=='list')await p.click('#sArea');await p.locator(box).evaluate(e=>{for(let d=e.closest('details');d;d=d.parentElement.closest('details'))d.open=true});await p.fill(box,q);await p.waitForTimeout(250);if(scr=='map')await p.waitForSelector('#aqR li[data-i]').catch(()=>{});
const r=await p.locator(`${ul} li, ${ul} button`).allInnerTexts(),at=r.findIndex(x=>x.includes(want));let got='';
if(at>=0){if(SH&&scr=='street'&&q==list[0][0])await p.screenshot({path:`${SH}/area-${l}${w}.png`});await p.locator(`${ul} li, ${ul} button`).nth(at).click();await p.waitForTimeout(900);got=(await p.locator('#plName').innerText().catch(()=>''))}
const ok=at>=0&&at<(scr=='street'||scr=='prices'?6:3)&&(scr=='map'||got.includes(want));if(!ok)bad++;console.log(ok?'ok  ':'FAIL',l,scr,'['+q+']','place',at+1,'of',r.length,'->',got.replace(/\n/g,' '),ok?'':r.slice(0,4).join(' | ').replace(/\n/g,' '))}}await c.close()};
await Promise.all([run('en',390,'beit-shemesh/alef',[['neve shamir','RBS Hey'],['Neveh Shamir','RBS Hey']]),run('en',1280,'3000/7',[['nave shamir','RBS Hey'],['rbs hey','RBS Hey'],['Ramat Beit Shemesh Alef','RBS Alef']]),run('he',390,'beit-shemesh/alef',[['נווה שמיר','נווה שמיר'],['נוה שמיר','נווה שמיר']]),run('en',390,'beit-shemesh/hey',[['old katamon','Old Katamon'],['shamir beit shemesh','RBS Hey']])]);
await b.close();console.log(bad?bad+' problems':'all good');process.exitCode=bad?1:0})()
