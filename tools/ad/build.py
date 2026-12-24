"""Every street and known house number in Israel, for the search on the map.
env: ST=streets.json SYN=syn.json BR7=br7.json (data.gov.il lists, from ds.py), GM=GovMap sales .parquet, OV=folder with segment.parquet and division.parquet (Overture Maps), SITE=site folder, OUT=out folder
names.json: {t:[[town id,he,en,lat,lon,sales]], n:[[he,en,[town number..],[highest known house number in each, 0 street only, -1 not placed]]]} · alt.json: [[other spelling, street number in n, [town number..]]] · files.json: town id -> file
<n>.json: {town id:{o:[lon,lat], h:[neighborhood ids], s:{street number:[[neighborhood number, house number, x, y, house number, dx, dy..]]}}}; house number 0 = the middle of the street"""
import json,os,sys,re,glob,collections,math,numpy as np,duckdb,shapely,pyarrow.parquet as pq
from scipy.spatial import cKDTree
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../il')
import names as N
E=os.environ;SITE,OUT=E['SITE'],E['OUT'];os.makedirs(OUT,exist_ok=True);J=lambda f:json.load(open(f))
sp=lambda s:re.sub(r'\s+',' ',(s or '').replace("''",'"').replace('״','"').replace('׳',"'")).strip()
hn=lambda s:re.sub(r"[^א-ת0-9a-z ]",'',re.sub(r"[-–/]",' ',sp(s).lower()));JUNK={'שדרות','שד','רחוב','רח','דרך','סמטת','סמ','סמטה','הרב','דר','כיכר','כבי','מעלה'}
hk=lambda s:' '.join(sorted(w for w in hn(s).split() if w not in JUNK)) or hn(s)
S=J(E['ST']);PL=J(SITE+'/places.json')['cities'];PR=J(SITE+'/prices.json');BS='beit-shemesh';cid=lambda x:BS if str(x)=='2610' else str(x)
TN={};off=collections.defaultdict(dict)
for r in S:
    c=cid(r['סמל_ישוב']);TN[c]=re.sub(r'\s*\)(.*)\($',r' (\1)',sp(r['שם_ישוב']))
    if r['סמל_רחוב']!=9000: off[c][sp(r['שם_רחוב'])]=r['סמל_רחוב']
KXc=lambda la:111320*math.cos(math.radians(la));T={}   # town id -> he,en,lat,lon,n
for c in PL: q=PR.get(c[0]);T[c[0]]=[c[2],c[1],q[0] if q else None,q[1] if q else None,c[3] or 0]
D=collections.defaultdict(list)
for d in pq.read_table(E['OV']+'/division.parquet').to_pylist():
    n=d['names'] or {};he=[n.get('primary') or '']+[v for k,v in (n.get('common') or []) if k=='he']+[x['value'] for x in (n.get('rules') or []) if x.get('value')]
    en=next((v for k,v in (n.get('common') or []) if k=='en'),'');g=shapely.from_wkb(d['geometry'])
    for h in {hk(x) for x in he if re.search('[א-ת]',x or '')}: D[h].append((d['subtype'],en,g.y,g.x))
lost=[]
for c,he in TN.items():
    if c in T and T[c][2]: continue
    o=[x for x in D.get(hk(he.replace('(שבט)','')),()) if x[0] in('locality','neighborhood','macrohood','localadmin','microhood')];ps={(round(x[2],1),round(x[3],1)) for x in o}
    if o and len(ps)<=2: T[c]=[he,o[0][1] or N.town(N.en(he)),o[0][2],o[0][3],0]
    else: lost.append(he)
print('towns',len(T),'no position',len(lost),lost[:12])
# ---- house numbers
A={}   # (town,street,number) -> [lat,lon,hood]
EN={};HP=collections.defaultdict(list)
for f in glob.glob(SITE+'/il/*.json'):
    d=J(f);EN.update({s:e for s,e in zip(d['st'],d['en']) if e})
    for h,v in d['h'].items():
        c,h=h.split('/')
        for i,n,la,lo in v['pts']: HP[c].append((la,lo,h));A[(c,sp(d['st'][i]),str(n))]=[la,lo,h]
for f in glob.glob(SITE+'/map-*.json')+[SITE+'/buildings.json']:
    h='alef' if 'buildings' in f else os.path.basename(f)[4:-5]
    for b in J(f)['buildings']:
        m=re.match(r'(.+) (\d+)\S*$',b['a']);HP[BS].append((b['lat'],b['lon'],h))
        if m: A.setdefault((BS,sp(m[1]),m[2]),[b['lat'],b['lon'],h])
for c in PL:
    if c[0] not in HP and PR.get(c[0]): HP[c[0]]=[(v[0],v[1],h) for h,v in PR[c[0]][3].items()] or [(PR[c[0]][0],PR[c[0]][1],c[4][0][0])]
site=len(A);C=duckdb.connect()
G=C.execute(f"select settlementId,streetNameHeb,streetNameEng,houseNum,geometry from '{E['GM']}' where streetNameHeb is not null and houseNum between 1 and 999 qualify row_number() over(partition by settlementId,streetNameHeb,houseNum order by dealDate desc)=1").fetchall()
pt=shapely.get_coordinates(shapely.centroid(shapely.from_wkb([g[4] for g in G])));ge=collections.defaultdict(collections.Counter)
for g,(lo,la) in zip(G,pt):
    c,s=cid(g[0]),sp(g[1]);ge[s][g[2] or '']+=1
    if c in T: A.setdefault((c,s,str(g[3])),[la,lo,None])
for r in J(E['BR7']): A.setdefault(('9000',sp(r['streetName']),str(r['HouseNuber'])),[r['lat'],r['lon'],None])
print('house numbers from the site',site,'with older sales and Beer Sheva list',len(A))
# ---- official street names: join other spellings
alt=collections.defaultdict(dict);byc=collections.defaultdict(dict)
for c,o in off.items():
    for s,k in o.items(): byc[c][k]=s
for r in J(E['SYN']):
    c,k,s=cid(r['city_code']),int(r['official_code']),sp(r['street_name'])
    if k!=9000 and k in byc[c] and s!=byc[c][k]: alt[c][s]=byc[c][k]
OK={c:{hk(s):s for s in reversed(list(o))} for c,o in off.items()};B=collections.defaultdict(dict);same=0
for (c,s,n),v in A.items():
    if c not in T: continue
    o=off.get(c,{});z=s if s in o else alt[c].get(s) or OK.get(c,{}).get(hk(s)) or s;same+=z in o;B[(c,z)].setdefault(n,v)
# the sales lists write names the way people say them (Yitzhak Sadeh, not Sadeh Yitzhak): show that one, keep the official one as another spelling
say=collections.defaultdict(collections.Counter)
for (c,s,n) in A:
    if c in T:
        o=off.get(c,{})
        if s not in o:
            z=alt[c].get(s) or OK.get(c,{}).get(hk(s))
            if z and hk(z)==hk(s): say[(c,z)][s]+=1
for (c,z),k in say.items():
    s=k.most_common(1)[0][0]
    if sum((c,z,n)==(c,z,n) and (c,z,n) in A for n in map(str,range(1,40)))>sum(k.values()): continue
    B[(c,s)]=B.pop((c,z));off[c][s]=off[c].pop(z)
    for a,t in list(alt[c].items()):
        if t==z: alt[c][a]=s
    alt[c].pop(s,None);alt[c][z]=s
print('numbers on an official street',same,'names shown as people say them',len(say))
# ---- middle of the streets that have no known number
sg=pq.read_table(E['OV']+'/segment.parquet',columns=['geometry','names']);nm=sg['names'].to_pylist();ix=[i for i,x in enumerate(nm) if x and re.search('[א-ת]',(x['primary'] or '')+''.join(v for _,v in x['common'] or []))]
g=shapely.from_wkb(sg['geometry'].take(ix).to_numpy(zero_copy_only=False));cc=shapely.get_coordinates(shapely.line_interpolate_point(g,.5,normalized=True));SG=collections.defaultdict(list)
for i,p in zip(ix,cc):
    x=nm[i]
    for w in {hk(v) for v in [x['primary'] or '']+[v for k,v in x['common'] or [] if k in('he','iw')] if re.search('[א-ת]',v)}: SG[w].append(p)
towns=[c for c in T if T[c][2]];big={c:len(HP.get(c,())) for c in towns}
P=[(la,lo,c) for c in towns for la,lo,*_ in (HP.get(c) or [(T[c][2],T[c][3])])]+[(v[0],v[1],c) for (c,s),o in B.items() for v in o.values() if v[2] is None];XY=np.array([(a*111320,b*94500) for a,b,_ in P]);TR=cKDTree(XY);PC=[p[2] for p in P]
mid=0;none=0;noneT=collections.Counter()
for c,o in off.items():
    if c not in T: continue
    al=collections.defaultdict(list)
    for a,s in alt[c].items(): al[s].append(a)
    for s in o:
        if B.get((c,s)): continue
        q=[p for w in {hk(s),*(hk(a) for a in al[s])} for p in SG.get(w,())];q=[p for p in q if abs(p[1]-T[c][2])<.12 and abs(p[0]-T[c][3])<.12]
        if q:
            d,i=TR.query([(p[1]*111320,p[0]*94500) for p in q]);lim=700 if HP.get(c) else 1200;q=[p for p,dd,ii in zip(q,d,i) if PC[ii]==c and dd<lim]
        if q: m=np.median(np.array(q),axis=0);p=min(q,key=lambda p:math.hypot(p[0]-m[0],p[1]-m[1]));B[(c,s)]={'0':[p[1],p[0],None]};mid+=1
        else: B[(c,s)]={};none+=1;noneT[T[c][0]]+=1
# other spellings: letters vav and yod left out, or one name inside the other, when exactly one street in the town fits
JK={'ככר','שכ','ש','משעול','פרופ','גב','שביל','מבוא','הנשיא','שכונת'}|JUNK;vk=lambda w:re.sub('[וי]','',w) if len(w)>3 else w;tk=lambda x:frozenset(vk(w) for w in hn(x).split() if w not in JK)
near2=collections.defaultdict(dict);allp=[(w,p) for w,ps in SG.items() for p in ps];d,i=TR.query([(p[1]*111320,p[0]*94500) for _,p in allp])
for (w,p),dd,ii in zip(allp,d,i):
    if dd<(700 if HP.get(PC[ii]) else 1200): near2[PC[ii]].setdefault(tk(w),[]).append(p)
loose=0
for c,o in off.items():
    for s in o:
        if B.get((c,s))!={}: continue
        a=tk(s);m=near2.get(c,{})
        if not a or max(map(len,a))<3: continue
        z=[k for k in m if k==a] or [k for k in m if k and (k<a or a<k) and max(map(len,k&a))>=4 and (len(k&a)>1 or min(len(k),len(a))==1 and max(len(k),len(a))==2)]
        if len(z)==1: q=np.array(m[z[0]]);j=np.median(q,axis=0);p=min(m[z[0]],key=lambda p:math.hypot(p[0]-j[0],p[1]-j[1]));B[(c,s)]={'0':[p[1],p[0],None]};loose+=1;none-=1
print('placed by a close spelling',loose)
print('streets placed by the street map',mid,'not placed',none,noneT.most_common(12))
# ---- neighborhood of every point
HT={c:(cKDTree([(a*111320,b*94500) for a,b,_ in v]),[x[2] for x in v]) for c,v in HP.items()}
for (c,s),o in B.items():
    for n,v in o.items():
        if v[2] is None and c in HT: v[2]=HT[c][1][HT[c][0].query((v[0]*111320,v[1]*94500))[1]]
# ---- write
TL=sorted(T,key=lambda c:-T[c][4]);TI={c:i for i,c in enumerate(TL)};W=collections.defaultdict(list)
for (c,s) in B: W[s].append(TI[c])
AB={'רח':'Street','ככר':'Kikar','כיכר':'Kikar','שד':'Sderot','סמ':'Simtat','סמטת':'Simtat','ש':'Shchunat','שכ':'Shchunat','שכונת':'Shchunat','משעול':"Mish'ol",'דר':'Dr.','פרופ':'Prof.','שביל':'Shvil','מעלה':"Ma'ale",'כבי':'Kvish'}
def en(s):
    e=_en(s);w=s.replace("'",'').replace('"','').split()
    if len(w)>1 and w[0] in AB and s not in EN and not (s in ge and ge[s].most_common(1)[0][0]): e=AB[w[0]]+' '+N.fix(N.en(' '.join(s.split()[1:])))
    return e
def _en(s):
    e=EN.get(s) or next((x for x,_ in ge[s].most_common() if x),'') if s in ge or s in EN else '';e=e or N.en(s);return N.fix(e) if s not in EN else e
nl=sorted(W,key=lambda s:(-len(W[s]),s));NI={s:i for i,s in enumerate(nl)};dump=lambda o,f:(json.dump(o,open(f'{OUT}/{f}','w'),ensure_ascii=False,separators=(',',':')),os.path.getsize(f'{OUT}/{f}'))[1]
print('names.json',dump({'t':[[c,T[c][0],T[c][1],T[c][2] and round(T[c][2],4),T[c][3] and round(T[c][3],4),T[c][4]] for c in TL],'n':[[s,en(s),w:=sorted(W[s]),[max((int(n) for n in B[(TL[t],s)]),default=-1) for t in w]] for s in nl]},'names.json'),'names',len(nl),'street+town',sum(map(len,W.values())))
AL=collections.defaultdict(list)
for c,o in alt.items():
    if c in T:
        for a,s in o.items():
            if s in NI and not set(hn(a).split())<=set(hn(s).split()): AL[(a,NI[s])].append(TI[c])
print('alt.json',dump([[a,i,sorted(t)] for (a,i),t in sorted(AL.items())],'alt.json'),len(AL))
# how far off is a guess between two known numbers? leave each number out and guess it
er=[]
for (c,s),o in B.items():
    k=sorted(int(n) for n in o if n!='0')
    for n in k:
        l=[x for x in k if x<n and (n-x)%2==0];u=[x for x in k if x>n and (x-n)%2==0]
        if l and u:
            a,b=o[str(l[-1])],o[str(u[0])];f=(n-l[-1])/(u[0]-l[-1])
            if math.hypot((a[0]-b[0])*111320,(a[1]-b[1])*94500)<400: v=o[str(n)];er.append(math.hypot((a[0]+(b[0]-a[0])*f-v[0])*111320,(a[1]+(b[1]-a[1])*f-v[1])*94500))
print('guess error, metres: middle %.0f, 90%% within %.0f'%tuple(np.percentile(er,[50,90])),len(er))
Z={}
for c in TL:
    o=[round(T[c][3] or 35,5),round(T[c][2] or 32,5)];H={};s={}
    Z[c]={'o':o,'h':H,'s':s}
for (c,z),o in B.items():
    q=Z[c];g=collections.defaultdict(list)
    for n,v in o.items(): g[q['h'].setdefault(v[2] or '',len(q['h']))].append((int(n),round((v[1]-q['o'][0])*1e5),round((v[0]-q['o'][1])*1e5)))
    r=[]
    for h,l in g.items():
        px=py=0;a=[h]
        for n,x,y in sorted(l): a+=[n,x-px,y-py];px,py=x,y
        r.append(a)
    q['s'][NI[z]]=r
fi={};k=0;z=9e9;cur={}
def save():
    if cur: open(f'{OUT}/{k}.json','w').write('{'+','.join(f'{json.dumps(a)}:{b}' for a,b in cur.items())+'}')
tot=0;mx=0
for c in TL:
    q=Z[c];q['h']=list(q['h'])
    if not q['s']: continue
    j=json.dumps(q,separators=(',',':'))
    if z+len(j)>620000: save();k+=1;z=0;cur={}
    cur[c]=j;z+=len(j);fi[c]=k;tot+=len(j);mx=max(mx,len(j))
save();dump(fi,'files.json');print('files',k,'MB',tot/1e6,'biggest',mx)
