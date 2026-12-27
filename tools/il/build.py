# Builds the nationwide files (everything outside Beit Shemesh) from the GovMap sales list and the Tax Authority city files.
import duckdb,csv,collections,json,re,os,math,sys,datetime as dt,statistics as st
from multiprocessing import Pool
from names import *
from runs import builder_runs
HERE=os.path.dirname(os.path.abspath(__file__));TAX=os.environ.get('TAX',HERE+'/../tax');GMF=os.environ.get('GM',HERE+'/../cmp/gm.parquet');OUT=os.environ.get('OUT',HERE+'/out')
FROM0='1998-01-01';FEW=400;FROM='2015-01-01';TO='2026-12-04'
TY={'דירה בבית קומות':'Apartment','דירה':'Apartment','ד. מגורים':'Residential (unspecified)','מגורים':'Residential (unspecified)','דירת גן':'Garden apartment',"קוטג' דו משפחתי":'Cottage (semi-detached)',"קוטג' חד משפחתי":'Cottage (single-family)',"קוטג' טורי":'Cottage (terraced)','דירת גג':'Penthouse','דירת גג (פנטהאוז)':'Penthouse','בית בודד':'Detached house'}
T2={'מחסנים':'Storage','חנות':'Shop','משרד':'Office','ללא תיכנון':'No zoning','תעשיה':'Industrial','תעשייה':'Industrial','קרקע':'Land','קרקע למגורים':'Land','בניין':'Whole building','חניה':'Parking','מסחרי + משרדים':'Shops and offices','בניני ציבור':'Public building','מלאכה':'Workshop','מסחרי + מגורים':'Shops and homes','קומבינציה':'Land swap with builder','דיור מוגן':'Assisted living','אופציה':'Option','במשק חקלאי-נחלה':'Moshav farm','במשק חקלאי-חוות':'Moshav farm','משק חקלאי':'Moshav farm','לא מעובדת':'Farmland','שלחין':'Farmland','פרדס':'Farmland','בעל + זכויות מים':'Farmland','דירת נופש':'Vacation apartment','מלונאות':'Hotel','מלונאות ונופש':'Hotel','משרדים + מגורים':'Shops and homes'}
f=lambda x:float(x or 0)
FL={'קרקע':0,'ראשונה':1,'ראשנה':1,'שניה':2,'שנייה':2,'שלישית':3,'רביעית':4,'חמישית':5,'שישית':6,'ששית':6,'שביעית':7,'שמינית':8,'תשיעית':9,'עשירית':10}
TEEN={'אחת':11,'אחד':11,'שתים':12,'שתיים':12,'שלוש':13,'ארבע':14,'חמש':15,'שש':16,'שבע':17,'שמונה':18,'תשע':19}
_f={}
def floor(t):
    if t in _f: return _f[t]
    r=_floor(t);_f[t]=r;return r
def _floor(t):
    if not t: return ''
    t=re.sub('[\u200e\u200f]','',t);n=re.findall(r'(?:קומה|מרתף)\s*(-?\d+)',t)
    if n: v=[int(x) for x in n]
    else:
        t=t.replace('עליית גג','').replace('קרקע עליונה','קרקע');m=re.fullmatch(r'\s*(\S+)[ -]עשרה\s*',t)
        if m and m[1] in TEEN: v=[TEEN[m[1]]]
        else:
            v=[]
            for w in re.split(r'[\s,+]+',t):
                if w=='מרתף': v.append(-1);continue
                w=w if w in FL else w[1:] if w[:1]=='ו' else w
                if w in FL: v.append(FL[w])
                elif w: return ''
    v=sorted(set(max(x,-1) for x in v));return '' if not v or v[-1]>90 else ','.join('Basement' if x<0 else 'Ground' if x==0 else str(x) for x in v)
hk=lambda s:re.sub(r'\s+',' ',s.replace("''",'"').replace('קרית','קריית').replace('נוה ','נווה ').replace('\\','')).strip()
sh=lambda d,n:(dt.date.fromisoformat(d)+dt.timedelta(n)).isoformat()
days=lambda a,b:(dt.date.fromisoformat(b)-dt.date.fromisoformat(a)).days
def day_off(R,C):
    """The GovMap list holds many sales twice: once on the right day and once a day early (checked against the tax file, which nearly always has
    only the later day). Drops the early copy, one for one. Keeps both when the tax file has both, or when nothing in the tax file settles it and the
    two differ in size, rooms or floor."""
    L=collections.defaultdict(list)
    for r in R: L[(r['k'],r['d'])].append(r)
    gone=set();used=set()
    ok=lambda a,b:all(not a[x] or not b[x] or abs(a[x]-b[x])<1 for x in('m','r')) and (a['fl']==b['fl'] or a['fl']=='' or b['fl']=='')
    for r in sorted(R,key=lambda r:r['d'],reverse=True):
        if r.get('tx'): continue
        c=[q for q in L.get((r['k'],sh(r['d'],1)),()) if id(q) not in used and id(q) not in gone and abs(q['p']-r['p'])<=1000 and (q.get('tx') or ok(q,r))]
        if not c: continue
        q=min(c,key=lambda q:(not ok(q,r),q['s']!=r['s'],q['ad']!=r['ad']));used.add(id(q));gone.add(id(r));C['day-early copies dropped']+=1
        for x in('ad','se','fl','m','r','h','n'):
            if not q[x] and r[x]: q[x]=r[x]
    return [r for r in R if id(r) not in gone]
# neighborhoods already on the site stay, also when a clean-up leaves one with fewer sales: links and the address search point to them
_pv=None
def on_site(sid):
    global _pv
    if _pv is None:
        try: _pv={c[0]:({h[2] for h in c[4] if len(h)<7},any(len(h)>6 and h[6]==1 for h in c[4])) for c in json.load(open(os.environ.get('SITE',HERE+'/../../site')+'/places.json'))['cities']}
        except OSError: _pv={}
    return _pv.get(str(sid))
def city(a):
    sid,G,taxrows=a;C=collections.Counter()
    # --- GovMap rows
    seen=set();R=[]
    for g,c,s,d,p,sn,se,hn,fl,m,rm,pt,dn,nb,x,y in G:
        k=(g,c,s or 0,d,p)
        if k in seen or not g: continue
        seen.add(k);R.append({'k':(g,c),'s':s or 0,'d':d,'p':p,'ad':(re.sub(r'\s+',' ',sn).strip(),str(hn)) if sn and hn else None,'se':se,'fl':floor(fl),'m':m or 0,'r':rm or 0,'n':dn or pt or '','h':hk(nb) if nb and nb.strip() else None,'x':x,'y':y,'sh':1,'yb':0})
    C['govmap']=len(R)
    U=collections.defaultdict(list);LOT=collections.defaultdict(list);DAY=collections.defaultdict(list)
    for r in R: U[(r['k'],r['s'])].append(r);LOT[r['k']].append(r);DAY[r['d']].append(r)
    # --- tax rows: join shares sold on the same day
    TG=collections.defaultdict(list);YB=collections.defaultdict(collections.Counter);YU={}
    for g,c,s,d,am,n,po,yb,m,rm in taxrows:
        TG[(g,c,s,d)].append((am,n,po or 1,yb,m,rm))
        if 1850<yb<2031: YB[(g,c)][yb]+=1;YU[(g,c,s)]=yb
    YL={k:v.most_common(1)[0][0] for k,v in YB.items()}
    add=[]
    for (g,c,s,d),v in TG.items():
        full=[x for x in v if x[2]>=.97]
        if full: S=list({(x[0],x[4],x[5],x[1]):(x,1,x[0]) for x in full}.values())
        else:
            q=sum(x[2] for x in v);am=sum(x[0] for x in v);S=[(v[0],1,am)] if .97<=q<=1.03 else [(v[0],q,am)] if q<.97 else [(x,x[2],x[0]) for x in v]
        for x,q,am in S:
            fp=x[0]/x[2];cand=[r for r in U.get(((g,c),s),()) if r['d']==d] if s else []
            b=min(cand,key=lambda r:abs(r['p']-fp),default=None)
            if not b:
                z=[r for n in(0,-1,1) for r in DAY.get(sh(d,n),()) if (abs(r['p']-fp)<max(3,fp*.002) or abs(r['p']-am)<3) and (not x[4] or not r['m'] or abs(r['m']-x[4])<=1.5)]
                z=[r for r in z if r['k']==(g,c)] or z;z=[r for r in z if not r.get('tx')] or z;b=z[0] if z else None
            if b:
                C['matched']+=1;b['yb']=b['yb'] or x[3];b['tx']=1
                if x[1] in TY and TY.get(b['n'],'') in('','Apartment','Residential (unspecified)'): b['n']=x[1]
                if q<.97: b['sh']=q;b['p']=int(am)
            else:
                if any(r['k'][0]==g and x[4]>30 and abs(r['m']-x[4])<=1 and r['r']==x[5] for r in DAY.get(d,())): C['conflicting price, skipped']+=1;continue
                add.append({'k':(g,c),'s':s,'d':d,'p':int(am),'ad':None,'se':None,'fl':'','m':x[4],'r':x[5],'n':x[1],'h':None,'x':None,'y':None,'sh':q,'yb':x[3],'tx':2})
    C['tax only']=len(add)
    R=day_off(R,C);U=collections.defaultdict(list);LOT=collections.defaultdict(list)
    for r in R: U[(r['k'],r['s'])].append(r);LOT[r['k']].append(r)
    # --- place: neighborhood and address
    HL={k:collections.Counter(r['h'] for r in v if r['h']) for k,v in LOT.items()};HG=collections.defaultdict(collections.Counter)
    for k,v in HL.items(): HG[k[0]]+=v
    AL={k:{r['ad'] for r in v if r['ad']} for k,v in LOT.items()};XY={k:(v[0]['x'],v[0]['y']) for k,v in LOT.items()}
    for r in add:
        u=U.get((r['k'],r['s']),()) if r['s'] else ()
        for q in u:
            if q['ad'] and not r['ad']: r['ad']=q['ad']
            if q['fl'] and not r['fl']: r['fl']=q['fl']
        if r['k'] in XY: r['x'],r['y']=XY[r['k']]
    A=R+add
    KX=111320*math.cos(math.radians(next((r['y'] for r in R if r['y']),32)));cell=lambda x,y:(int(x*500),int(y*500));AP=collections.defaultdict(set)
    for r in R:
        if r['ad']: AP[cell(r['x'],r['y'])].add((round(r['x'],5),round(r['y'],5),r['ad'][0]))
    _n={}
    def near(x,y):
        q=(round(x,5),round(y,5))
        if q not in _n:
            a,b=cell(x,y);v=min(((math.hypot((p[0]-x)*KX,(p[1]-y)*111320),p[2]) for i in range(a-1,a+2) for j in range(b-1,b+2) for p in AP.get((i,j),())),default=(999,''));_n[q]=v[1] if v[0]<=130 else ''
        return _n[q]
    HP=collections.defaultdict(set);_h={}
    for r in R:
        if r['h']: HP[cell(r['x'],r['y'])].add((round(r['x'],4),round(r['y'],4),r['h']))
    for r in A:
        if not r['h']:
            c=HL.get(r['k'])
            if c: r['h']=c.most_common(1)[0][0]
            else:
                c=HG.get(r['k'][0])
                if c:
                    h,n=c.most_common(1)[0]
                    if n>=.85*sum(c.values()) and n>=8: r['h']=h
            if not r['h'] and r['x']:
                q=(round(r['x'],4),round(r['y'],4))
                if q not in _h:
                    i,j=cell(*q);v=min(((math.hypot((p[0]-q[0])*KX,(p[1]-q[1])*111320),p[2]) for a in range(i-1,i+2) for b in range(j-1,j+2) for p in HP.get((a,b),())),default=(999,None));_h[q]=v[1] if v[0]<=120 else None
                r['h']=_h[q]
        if not r['ad'] and len(AL.get(r['k'],()))==1: r['ad']=next(iter(AL[r['k']]))
        r['nr']=near(r['x'],r['y']) if not r['ad'] and r['x'] else '';r['yb']=r['yb'] or YU.get((*r['k'],r['s'])) or YL.get(r['k'],0)
    # --- each unit's history
    H=collections.defaultdict(list)
    for i,r in enumerate(A): H[(r['k'],r['s']) if r['s'] else (r['k'],0,i)].append(r)
    out=[];LT=collections.defaultdict(list);o=lambda d:dt.date.fromisoformat(d).toordinal()
    for v in H.values():
        v.sort(key=lambda r:r['d']);prev=fd=None
        for r in v:
            d=r['d'];home=r['n'] in TY or r['n']=='' and r['r']>0 and 25<=r['m']<=400;y=int(d[:4]);yb=r['yb'];r['ty']=TY.get(r['n']) or T2.get(r['n']) or ('Apartment' if home else 'Other')
            r['fg']='Partial-share sale' if r['sh']<.97 else '';r['chg']=r['yr']=0
            if prev and r['sh']>=.97:
                n=days(prev[0],d)
                if n<60 and prev[1]==r['p']: C['repeat reports merged']+=1;continue
                if n>=180: r['chg']=round((r['p']/prev[1]-1)*100,1) if prev[1] else 0;r['yr']=round(n/365.25,1)
            again=fd and days(fd,d)>=365;kd=0
            if home and not r['fg']:
                if again: kd=1
                elif yb>1850: kd=2 if y<=yb+1 else 3 if yb>=1998 and y<=yb+5 else 1
                else: r['fg']='Sale kind not known'
            r['kd']=kd;r['ag']=again
            LT[r['k']].append(r)
            if r['sh']>=.97: prev=(d,r['p'])
            fd=fd or d
            if FROM0<=d<=TO and r['p']>0: out.append(r)
    # --- the builder often sells for years after the listed year of building: those are new homes too
    for v in LT.values():
        e=builder_runs([(o(r['d']),(r['s'] or id(r),r['m']),r['kd']==2) for r in v if r['kd']])
        for r in v if e else ():
            if r['kd'] in(1,3) and not r['ag'] and any(a<=o(r["d"])<=b for a,b in e) and int(r['d'][:4])<=r['yb']+8: C['new, by the builder\'s run']+=1;r['kd']=2
    # a town with few sales goes back to 1998, the others to 2015
    late=[r for r in out if r['d']>=FROM]
    if len(late)<FEW: C['from 1998']=1
    else: out=late
    # --- prices far from the city's usual level for that year are shown but not counted
    g=collections.defaultdict(list);gh=collections.defaultdict(list)
    for r in out:
        if r['kd'] in(1,3) and r['m']>=20: g[r['d'][:4]].append(r['p']/r['m']);gh[(r['h'],r['d'][:4])].append(r['p']/r['m'])
    med={y:st.median(v) for y,v in g.items() if len(v)>=5};mh={y:st.median(v) for y,v in gh.items() if len(v)>=15}
    for r in out:
        if not r['kd']: continue
        m=mh.get((r['h'],r['d'][:4])) or med.get(r['d'][:4]);q=r['p']/r['m'] if r['m']>=20 else None
        if q and m and not m*(.35 if r['kd']==2 else .4)<=q<=m*2.5 or r['p']<100000: r['fg']='Price per sqm looks off';r['kd']=0
    n=collections.Counter(r['h'] for r in out);keep={h for h,c in n.items() if h and c>=30};single=len(keep)<2 and n[None]<.5*len(out) or not keep
    pv=on_site(sid)
    if pv: keep={h for h in n if h and h.split(' - תכנון בעתיד')[0] in pv[0]};single=pv[1]
    hs=collections.defaultdict(list)
    for r in out: hs['*' if single else r['h'] if r['h'] in keep else '-'].append(r)
    C['listed']=len(out);C['address']=sum(bool(r['ad']) for r in out);C['near']=sum(bool(r['nr']) for r in out);C['unplaced']=len(hs.get('-',()));C['kind unknown']=sum(r['fg']=='Sale kind not known' for r in out);C['counted 2nd']=sum(r['kd'] in(1,3) for r in out);C['new']=sum(r['kd']==2 for r in out)
    SE={}
    for r in R:
        if r['ad'] and r['se'] and r['ad'][0] not in SE: SE[r['ad'][0]]=fix(r['se']).replace("Yits'hak",'Yitzhak').replace("Ha'A",'HaA').replace("Ha'E",'HaE').replace("Ha'O",'HaO')
    res=[]
    for h,rows in hs.items():
        rows.sort(key=lambda r:(r['d'],r['p']),reverse=True);pos=collections.defaultdict(list)
        for r in rows:
            if r['ad'] and r['x']: pos[r['ad']].append((r['x'],r['y']))
        # a few points sit far from their neighborhood: leave those out of the map
        P={a:(st.median(p[0] for p in v),st.median(p[1] for p in v)) for a,v in pos.items()}
        if P and h not in('*','-'):
            cx=st.median(p[0] for p in P.values());cy=st.median(p[1] for p in P.values());D={a:math.hypot((p[0]-cx)*KX,(p[1]-cy)*111320) for a,p in P.items()};lim=max(400,sorted(D.values())[int(len(D)*.9)]*1.8);P={a:p for a,p in P.items() if D[a]<=lim}
        v4=[r['p'] for r in rows if r['kd'] in(1,3) and r['r']==4 and r['d']>='2025-01-01']
        res.append({'h':h,'n':len(rows),'m4':int(st.median(v4)) if len(v4)>=8 else 0,'n4':len(v4),'pts':[[a[0],a[1],round(p[1],5),round(p[0],5)] for a,p in P.items()],
          'rows':[(int(r['d'].replace('-','')),r['ad'],r['ty'],r['r'],r['m'],r['p'],r['kd'],f"{r['k'][0]}-{r['k'][1]}-{r['s'] or ''}",r['fg'],round(r['sh'],3) if r['fg'][:3]=='Par' else 0,r['chg'],r['yr'],r['fl'],r['nr'],r.get('tx',0)) for r in rows]})
    return sid,dict(C),SE,res
def num(x): return int(x) if x==int(x) else x
def pack(items):
    """one file for several neighborhoods, so that a phone loads one part of a city at a time"""
    R=[r for i in items for r in i['rows']];S=sorted({r[1][0] for r in R if r[1]}|{r[13] for r in R if r[13]}|{p[0] for i in items for p in i['pts']});si={s:i for i,s in enumerate(S)};se={}
    for i in items: se.update({k:v for k,v in i['SE'].items() if k in si})
    ty=sorted({r[2] for r in R});fg=['','Partial-share sale','Price per sqm looks off','Sale kind not known'];fl=['']+sorted({r[12] for r in R if r[12]});fi={x:i for i,x in enumerate(fl)}
    o={'st':S,'en':[se.get(s) or en(s).replace(' quarter','') for s in S],'ty':ty,'fl':fg,'ar':[''],'flo':fl,'h':{}}
    for i in items:
        q=[]
        for r in i['rows']:
            e=[r[0],si[r[1][0]] if r[1] else -1,r[1][1] if r[1] else '',ty.index(r[2]),num(r[3]),num(r[4]),r[5],r[6],r[7],fg.index(r[8]),0,r[9],num(r[10]),num(r[11]),fi[r[12]],si[r[13]]+1 if r[13] else 0]
            while e[-1]==0 and len(e)>9: e.pop()
            q.append(e)
        o['h'][i['key']]={'rows':q,'pts':[[si[p[0]],p[1],p[2],p[3]] for p in i['pts']]}
    return o
# --- which town a sale is in
# gush.pkl: the official list of land blocks (Survey of Israel, data.gov.il "sub_gush_all"), made by blocks.py. mid.json: town centers. loc.json: towns.
AUX=os.environ.get('AUX',HERE+'/aux');_aux=None
def aux():
    global _aux
    if _aux is None:
        import pickle
        g=lambda x,*k:next(str(x[i]).strip() for i in k if i in x)
        L={int(g(x,'סמל_ישוב')):g(x,'שם_ישוב') for x in json.load(open(AUX+'/loc.json'))['result']['records']}
        M={int(x['סמל ישוב']):(float(x['אורדינטה מזרחית']),float(x['אורדינטה צפונית'])) for x in json.load(open(AUX+'/mid.json'))['result']['records'] if x['אורדינטה מזרחית'][:1].isdigit()}
        _aux=(L,M,pickle.load(open(AUX+'/gush.pkl','rb')))
    return _aux
def near_town(t,blk,km=5):
    M=aux()[1]
    return t in M and any(math.hypot(b[0]-M[t][0],b[1]-M[t][1])<km*1000+b[2]/2 for b in blk)
WHY=collections.Counter()
def place(g,c,code,bg,pc):
    """town of a sale: by its parcel, then by its block when nearly all of the block is one town, then by the town the tax file names, then by the official block list"""
    L,M,B=aux();code=code if code in L else 0
    def w(k,t): WHY[k]+=1;return t
    q=pc.get((g,c))
    if q:
        t,n=q.most_common(1)[0]
        if n>=.9*sum(q.values()): return w('parcel',t)
    b=bg.get(g);n=sum(b.values()) if b else 0
    if b and b.most_common(1)[0][1]>=.9*n and n>=5: return w('block',b.most_common(1)[0][0])
    blk=B.get(g,());cad={x[3] for x in blk if x[3] in L}
    if b and code in b: return w('named, seen in block',code)
    if code in cad: return w('named, same as official block',code)
    if code and near_town(code,blk): return w('named, block is near',code)
    if len(cad)==1 and near_town(next(iter(cad)),blk): return w('official block',next(iter(cad)))
    if b and b.most_common(1)[0][1]>=.9*n: return w('block, few sales',b.most_common(1)[0][0])
    if code and not blk: return w('named, block not on the official list',code)
    return w('not placed',None)
def load_gm():
    c=duckdb.connect();c.execute("SET threads=3;SET TimeZone='UTC'")
    q=c.execute(f"select settlementId,settlementNameHeb,settlementNameEng,gushNum,parcelNum,subParcelNum,strftime(dealDate,'%Y-%m-%d'),dealAmount,streetNameHeb,streetNameEng,houseNum,floorNo,assetArea,assetRoomNum,propertyTypeDescription,dealNatureDescription,neighborhood,hex(geometry::BLOB) from '{GMF}' where dealDate>='1998-01-01' and dealDate<='{TO}' and dealAmount>0")
    import struct
    G=collections.defaultdict(list);NM=collections.defaultdict(collections.Counter);EG={};none=[];pc=collections.defaultdict(collections.Counter);bg=collections.defaultdict(collections.Counter)
    while True:
        rows=q.fetchmany(100000)
        if not rows: break
        for r in rows:
            sid=r[0];x,y=struct.unpack_from('<dd',bytes.fromhex(r[17]),14);t=(r[3],r[4],r[5],r[6],r[7],r[8],r[9],r[10],r[11],r[12],r[13],r[14],r[15],r[16],x,y)
            if not sid: none.append(t);continue
            G[sid].append(t);NM[sid][r[1]]+=1;bg[r[3]][sid]+=1;pc[(r[3],r[4])][sid]+=1
            if r[2]: EG.setdefault((sid,r[1]),r[2])
    lost=0
    for t in none:
        k=place(t[0],t[1],0,bg,pc)
        if k: G[k].append(t)
        else: lost+=1
    return G,NM,EG,bg,lost,len(none),pc
def load_tax(code):
    p=f'{TAX}/{code}.csv';o=[]
    if not os.path.exists(p): return None
    for r in csv.DictReader(open(p,encoding='utf-8-sig')):
        d=r['deal_date'];a=f(r['deal_amount'])
        if a>0 and len(d)==10: o.append((int(r['settlement_code'] or 0),r['settlement'],(int(f(r['gush'])),int(f(r['chelka'])),int(f(r['sub_chelka'])),d[6:]+'-'+d[3:5]+'-'+d[:2],a,r['deal_nature'],f(r['portion']),int(f(r['year_built'])),f(r['asset_area']),f(r['room_num']))))
    return o
if __name__=='__main__':
    import pickle,time;t0=time.time();only=[int(x) for x in sys.argv[1:]]
    if os.path.exists(HERE+'/gm.pkl'): G,NM,EG,bg,lost,nn,pc=pickle.load(open(HERE+'/gm.pkl','rb'))
    else: G,NM,EG,bg,lost,nn,pc=load_gm();pickle.dump((dict(G),dict(NM),EG,dict(bg),lost,nn,dict(pc)),open(HERE+'/gm.pkl','wb'),-1)
    print(dict(WHY));WHY.clear();print('govmap loaded',round(time.time()-t0),'s; without a town',nn,'could not be placed',lost)
    byc=collections.defaultdict(list);tl=0
    if not only or os.path.exists(f'{TAX}/0.csv') and not only:
        for code,nm,t in load_tax(0) or ():
            k=place(t[0],t[1],code,bg,pc)
            if k: byc[k].append(t)
            else: tl+=1
        print(dict(WHY));L=aux()[0]
        for k in byc:
            if k not in NM: NM.setdefault(k,collections.Counter())[L.get(k,str(k)).replace(')','\0').replace('(',')').replace('\0','(') if L.get(k,'').find(')')<L.get(k,'').find('(') else L.get(k,str(k))]+=1
        print('small-town tax rows placed',sum(map(len,byc.values())),'not placed',tl)
    def jobs():
        for sid in sorted(only or set(G)|set(byc),key=lambda s:-len(G.get(s,()))):
            if sid==2610 and not only: continue
            t=load_tax(sid);yield sid,G.get(sid,[]),[x[2] for x in t]+(byc.get(sid,[]) if sid in byc else []) if t else byc.get(sid,[])
    RES={};SEN={};tot=collections.Counter()
    with Pool(3) as p:
        for sid,C,SE,res in p.imap_unordered(city,jobs()):
            RES[sid]=res;SEN[sid]=SE;tot.update(C)
            if only: print(sid,NM[sid].most_common(1)[0][0],C,'hoods',len(res));print(sorted(((en(h['h']),h['n'],h['m4']) for h in res),key=lambda x:-x[1])[:14])
    print(dict(tot),round(time.time()-t0),'s')
    if not only: pickle.dump((RES,SEN,NM,EG),open(HERE+'/res.pkl','wb'),-1)
