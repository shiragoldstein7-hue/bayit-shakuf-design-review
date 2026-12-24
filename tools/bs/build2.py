import json,os,csv,collections,re,math,statistics as st,datetime as dt
D='../../site/';f=lambda x:float(x or 0);KX=111320*math.cos(math.radians(31.73))
P={}
for fn in sorted(os.listdir('cells')):
    for x in json.load(open('cells/'+fn)).get('data',[]):
        i=x['identity'];P[f"{i['gush']}/{i['helka']}"]=(i,(x.get('stat_area')or{}).get('code'))
def ring(x):
    g=x['geometry'];return g['coordinates'][0] if g['type']=='Polygon' else max((a[0] for a in g['coordinates']),key=len)
O={}
for fn in sorted(os.listdir('own')):
    for x in json.load(open('own/'+fn))['features']: O[x['id']]=ring(x)
def poly(r):
    a=cx=cy=0;x0,y0=r[0][:2]
    for p,q in zip(r,r[1:]+r[:1]):
        X1,Y1,X2,Y2=(p[0]-x0)*KX,(p[1]-y0)*111320,(q[0]-x0)*KX,(q[1]-y0)*111320;c=X1*Y2-X2*Y1;a+=c;cx+=(X1+X2)*c;cy+=(Y1+Y2)*c
    per=sum(math.hypot((p[0]-q[0])*KX,(p[1]-q[1])*111320) for p,q in zip(r,r[1:]+r[:1]))
    if abs(a)<2: return 0,per,(x0,y0)
    return abs(a/2),per,(x0+cx/(3*a)/KX,y0+cy/(3*a)/111320)
CEN={k:poly(r) for k,r in O.items()}
known=[(i['point']['lon'],i['point']['lat'],a) for i,a in P.values() if a and i.get('point')]
def area(k):
    if k in P and P[k][1]: return P[k][1]
    if k not in O: return None
    x,y=CEN[k][2];b=min(known,key=lambda q:((q[0]-x)*KX)**2+((q[1]-y)*111320)**2);return b[2] if math.hypot((b[0]-x)*KX,(b[1]-y)*111320)<250 else None
AR={k:area(k) for k in set(P)|set(O)}
G={'alef':(411,412,413,414,415,416,417,421,431,435),'gimel':(422,423,424,432,433),'dalet':(425,426,427,428),'hey':(434,),'beis':(311,312,313,314,315,321,322,323,324),'sheinfeld':(211,212,213,214,215,216),'nachala':(221,222,223,224),'kneh':(111,112,113),'center':(121,122,123,124,125)}
HO={a:h for h,l in G.items() for a in l}
AREA={416:'shazar',431:'mem3',421:'maar',417:'ramat_avraham',435:'mishkafayim'}
TY={'דירה בבית קומות':'Apartment','ד. מגורים':'Residential (unspecified)','מגורים':'Residential (unspecified)','דירת גן':'Garden apartment',"קוטג' דו משפחתי":'Cottage (semi-detached)',"קוטג' חד משפחתי":'Cottage (single-family)',"קוטג' טורי":'Cottage (terraced)','דירת גג':'Penthouse','בית בודד':'Detached house'}
T2={'מחסנים':'Storage','חנות':'Shop','משרד':'Office','ללא תיכנון':'No zoning','תעשיה':'Industrial','תעשייה':'Industrial','קרקע':'Land','בניין':'Whole building','חניה':'Parking','מסחרי + משרדים':'Shops and offices','בניני ציבור':'Public building','מלאכה':'Workshop','מסחרי + מגורים':'Shops and homes','קומבינציה':'Land swap with builder','דיור מוגן':'Assisted living','אופציה':'Option'}
ALI=json.load(open('alias.json'))
def canon(s,h=None):
    s=re.sub(r'\s+',' ',s.replace('״','"').replace('׳',"'")).strip()
    if h=='alef' and s=='הדולב': return 'נחל דולב'
    return ALI.get(s,s)
KEEP={'נהר הירדן','נהר הירקון','נחל הקישון','נחל צאלים','האמוראים','יחזקאל הנביא','אחיה השילוני'}
SH=collections.defaultdict(collections.Counter)
for k,(i,a) in P.items():
    for q in i['addresses']:
        if q.get('street'):h=HO.get(AR[k]);SH[canon(q['street'],h)][h]+=1
def ok(s,h): return s in KEEP or SH[s][h]>=.4*sum(SH[s].values())
def address(k,h):
    if k not in P: return None
    A=[(canon(a['street'],h),int(a['house']),a) for a in P[k][0]['addresses'] if a.get('house') and a.get('street') and ok(canon(a['street'],h),h)]
    if not A: return None
    c=collections.Counter(s for s,_,_ in A);s=max(c,key=lambda q:(c[q],q));n=sorted({h2 for t,h2,_ in A if t==s})
    return s,(str(n[0]) if len(n)==1 else '/'.join(map(str,n)) if len(n)<=3 else f'{n[0]}-{n[-1]}')
gm=collections.defaultdict(collections.Counter)
for k,a in AR.items():
    if HO.get(a): gm[k.split('/')[0]][HO[a]]+=1
def bygush(g):
    c=gm.get(g)
    if not c: return None
    h,n=c.most_common(1)[0];return h if n>=.85*sum(c.values()) and sum(c.values())>=8 else None
U=collections.defaultdict(list);raw=collections.Counter()
exec(open('link.py').read())
T=list(csv.DictReader(open('../nat/bs.csv',encoding='utf-8-sig')))
for r in T:
    r['k']=r['gush']+'/'+r['chelka'];r['sub']=r['sub_chelka'].lstrip('0');r['d']=r['deal_date'][6:]+'-'+r['deal_date'][3:5]+'-'+r['deal_date'][:2]
EX=extras(T)
for r in T: link(r)
YB=collections.defaultdict(collections.Counter)
for r in T:
    if f(r['year_built'])>1900: YB[r['k']][int(f(r['year_built']))]+=1
for r in EX:
    if YB[r['k']]: r['year_built']=YB[r['k']].most_common(1)[0][0]
for n,r in enumerate(T+EX):
    k=r['k'];h=HO.get(AR.get(k)) if k in AR else r.get('ghood') or bygush(k.split('/')[0]);r['lot']=k in AR;h=h or 'other';raw[h]+=1
    if r['ad'] and not r['lot'] and h!='other': r['ad']=(spell(r['ad'][0],h),r['ad'][1])
    U[(h,k,r['sub']) if r['sub'] else (h,k,'',n)].append(r)
# nearest street for sales with a place on the map but no address
APT=collections.defaultdict(list);cell=lambda x,y:(int(x*500),int(y*500))
for k,(i,_) in P.items():
    h=HO.get(AR.get(k))
    for q in i['addresses']:
        if q.get('street') and q.get('lat') and h: APT[cell(q['lon'],q['lat'])].append((q['lon'],q['lat'],spell(q['street'],h)))
for r in GM:
    if r['ad'] and r['hood']: APT[cell(r['x'],r['y'])].append((r['x'],r['y'],r['ad'][0]))
_nr={}
def near(x,y):
    q=(round(x,5),round(y,5))
    if q not in _nr:
        a,b=cell(x,y);v=[(math.hypot((p[0]-x)*KX,(p[1]-y)*111320),p[2]) for i in range(a-1,a+2) for j in range(b-1,b+2) for p in APT.get((i,j),[])];m=min(v,default=(999,''));_nr[q]=m[1] if m[0]<=130 else ''
    return _nr[q]
POS=collections.defaultdict(lambda:collections.defaultdict(list))
ML=json.load(open('ml.json'));MLG={k.split('/')[0] for k in ML if HO.get(AR.get(k)) in('dalet','hey')}|{'34295'};MLP=st.median(v[0] for v in ML.values() if v[0])
first={}
for (h,k,*_),v in U.items(): first[k]=min(first.get(k,'9'),min(r['d'] for r in v))
out=collections.defaultdict(list);merged=0;ADR={}
for key,v in U.items():
    h,k,sub=key[:3];days=collections.defaultdict(list)
    for r in v: days[r['d']].append(r)
    prev=fd=None
    for d in sorted(days):
        xs=days[d];full=[x for x in xs if f(x['portion'])>=.97];S=[]
        if full:
            S=[(x,1,f(x['deal_amount'])) for x in {(x['deal_amount'],x['room_num'],x['asset_area'],x['deal_nature']):x for x in full}.values()]
        else:
            sh=sum(f(x['portion']) for x in xs);am=sum(f(x['deal_amount']) for x in xs)
            S=[(xs[0],1,am)] if .97<=sh<=1.03 else [(xs[0],sh,am)] if sh<.97 else [(x,f(x['portion']),f(x['deal_amount'])) for x in xs]
        merged+=len(xs)-len(S)
        for x,sh,price in S:
            home=x['deal_nature'] in TY;y=int(d[:4]);yb=int(f(x['year_built']));m=f(x['asset_area']);rm=f(x['room_num'])
            again=fd and (dt.date.fromisoformat(d)-dt.date.fromisoformat(fd)).days>=365
            new=home and not again and yb>1900 and y<=yb+1
            fl=''
            if sh<.97: fl='Partial-share sale'
            chg=yr=''
            if prev and sh==1:
                n=(dt.date.fromisoformat(d)-dt.date.fromisoformat(prev[0])).days
                if n<60 and prev[1]==price: merged+=1;continue
                if n>=180: chg='%.1f'%((price/prev[1]-1)*100);yr='%.1f'%(n/365.25)
            if k not in ADR:
                ADR[k]=address(k,h) if x['lot'] else None
                if ADR[k]: ADR[k]=(spell(ADR[k][0],h),ADR[k][1])
            a=AR.get(k);ad=ADR[k];g=x['ad']
            # the exact house beats the lot's range; a building-level guess never overrides the lot's own address
            if g and not(ad and x['adlot']) and h!='other': ad=g
            if g and ad==g and x['xy']: POS[h][g].append(x['xy'])
            xy=x['xy'] or (CEN[k][2] if k in O else (P[k][0]['point']['lon'],P[k][0]['point']['lat']) if k in P and P[k][0].get('point') else None)
            nr='' if ad or not xy else near(*xy)
            out[h].append([d,ad,(TY.get(x['deal_nature']) or T2.get(x['deal_nature'],'Other')),('%g'%rm if rm else ''),('%g'%m if m else ''),int(price),chg,yr,fl,(2 if new else 3 if not again and yb>=1998 and y<=yb+5 else 1) if home and not fl else 0,k.replace('/','-')+'-'+sub,AREA.get(a,'nachal') if h=='alef' and x['lot'] else 'registry_only' if h=='alef' else '',round(sh,3) if fl else 0,home and yb<1900 and y>=2015 and not x.get('gm'),x['fl'],nr])
            if home and not fl and yb<1900 and x.get('gm') and not again: out[h][-1][9]=3;out[h][-1][13]='u'
            e=out[h][-1]
            if e[9] in(2,3) and 40<=m<=150 and d>='2017-12' and not again:
                off=ML.get(k,[0])[0];q=price/m/(off or MLP)
                if .8<=q<=1.3 and (off or k in ML): e[9]=4
                elif .8<=q<=1.3 and k.split('/')[0] in MLG and h in('dalet','hey','other'): e[9]=5
            if e[13]=='u':
                if e[9]==3: e[9]=0;e[8]='Sale kind not known'
                e[13]=False
            if sh==1: prev=(d,price)
            fd=fd or d
for h,rows in out.items():
    g=collections.defaultdict(list)
    for r in rows:
        if r[9]in(1,3) and f(r[4])>=20 and not r[13]: g[r[0][:4]].append(r[5]/f(r[4]))
    med={y:st.median(v) for y,v in g.items() if len(v)>=5}
    for r in rows:
        m=med.get(r[0][:4]);q=r[5]/f(r[4]) if f(r[4])>=20 else None
        if r[9] and ((q and m and not m*(.2 if r[9]in(4,5) else .4)<=q<=m*2.5) or r[5]<100000 or r[13]): r[8]='Price per sqm looks off';r[9]=0
    rows.sort(key=lambda r:(r[0],r[5]),reverse=True)
if __name__=='__main__':
    EN=json.load(open('en.json'));alefst=set(re.findall(r'"([^"]*[א-ת](?:[^"\\]|\\.)*)":',re.search(r'const STREETS=\{.*?\};',open(D+'index.html').read()).group(0).replace('\\"','״')))
    alefst={s.replace('״','"') for s in alefst}
    print('raw',sum(raw.values()),'listed',sum(map(len,out.values())),'merged duplicates/shares',merged)
    miss=collections.Counter()
    old=json.load(open(D+'buildings.json')) if not os.path.exists('buildings_orig.json') else json.load(open('buildings_orig.json'))
    if not os.path.exists('buildings_orig.json'): json.dump(old,open('buildings_orig.json','w'),ensure_ascii=False)
    osm={b['a']:b for b in old['buildings']}
    for h,rows in out.items():
        ty=sorted({r[2] for r in rows});st_=sorted({r[1][0] for r in rows if r[1]});si={s:i for i,s in enumerate(st_)}
        for r in rows:
            if r[1] and r[1][0] not in EN and r[1][0] not in alefst: miss[r[1][0]]+=1
        flg=['','Partial-share sale','Price per sqm looks off','Sale kind not known'];fls=sorted({r[14] for r in rows}|{''});nrs=['']+sorted({r[15] for r in rows if r[15]});ni={s:i for i,s in enumerate(nrs)};ar=sorted({r[11] for r in rows})
        enc=[[int(r[0].replace('-','')),si[r[1][0]] if r[1] else -1,r[1][1] if r[1] else '',ty.index(r[2]),r[3] and float(r[3]) or 0,r[4] and float(r[4]) or 0,r[5],r[9],r[10],flg.index(r[8]),ar.index(r[11]),r[12],r[6] and float(r[6]) or 0,r[7] and float(r[7]) or 0,fls.index(r[14]),ni[r[15]]] for r in rows]
        for e in enc:
            for i in range(4,14):
                if isinstance(e[i],float) and e[i]==int(e[i]): e[i]=int(e[i])
            while e[-1]==0 and len(e)>9: e.pop()
        json.dump({'_about':'Israel Tax Authority sale records for Beit Shemesh, from the open archive over.org.il (dataset fd06f5ae-8a4f-4120-b275-8a514ad23499, copy of 19 Sep 2026). Rows: date, street no. in st, house number, type no. in ty, rooms, m2, price paid, kind (1 second-hand, 3 likely second-hand, 2 first sale from the builder, 4 first sale at the Mechir LaMishtaken price, 5 likely the same, 0 other), block-lot-unit, flag, area, share sold, % change and years since previous sale, floor no. in flo, nearest street no. in nr. Floors, exact house numbers and some sales come from the GovMap sales list (dataset 4174aac2-c8b2-443e-9425-3773ce47c8da, copy of 4 Dec 2026). Built by build2.py.','st':st_,'ty':ty,'fl':flg,'flo':fls,'nr':nrs,'ar':ar,'ml':{k.replace('/','-'):v for k,v in ML.items() if k.replace('/','-') in {'-'.join(r[10].split('-')[:2]) for r in rows}},'rows':enc},open(f'out/sales-{h}.json','w'),ensure_ascii=False,separators=(',',':'))
        k=collections.Counter(r[9] for r in rows);print(h,len(rows),'second-hand',k[1],'likely',k[3],'first',k[2],'ML',k[4],'likely ML',k[5],'other',k[0],'no address',sum(not r[1] for r in rows),'KB',os.path.getsize(f'out/sales-{h}.json')//1000,'| 4 rooms 2nd',[(y,len(v),round(st.median(v)/1e6,2)) for y in('2024','2025','2026') if (v:=[r[5] for r in rows if r[9]in(1,3) and r[3]=='4' and r[0][:4]==y])],'first',[(y,len(v),round(st.median(v)/1e6,2)) for y in('2021','2024','2025','2026') if (v:=[r[5] for r in rows if r[9]==2 and r[3]=='4' and r[0][:4]==y])])
    json.dump({k:list(v) for k,v in ADR.items() if v},open('adr.json','w'),ensure_ascii=False)
    json.dump({h:{s+' '+n:[st.median(p[0] for p in v),st.median(p[1] for p in v)] for (s,n),v in d.items()} for h,d in POS.items()},open('pos.json','w'),ensure_ascii=False)
    print(LK,'added from GovMap',len(EX));al=[r for v in out.values() for r in v];print('rows',len(al),'address',sum(bool(r[1]) for r in al),'near',sum(bool(r[15]) for r in al),'neither',sum(not r[1] and not r[15] for r in al),'floor',sum(bool(r[14]) for r in al),'latest',max(r[0] for r in al))
    print('english from GovMap',{s:GEN.get(s) for s in miss})
    print('names missing',len(miss),miss.most_common(90))
