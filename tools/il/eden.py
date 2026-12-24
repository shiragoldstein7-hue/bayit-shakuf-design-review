# Givot Eden (Eden Hills), a new town south of Beit Shemesh. The sales lists file it under Neve Mikha'el, Jerusalem, Beit Shemesh or Vered Yeriho,
# so its sales are picked by land block (34506-34509) and moved to a page of their own. Run after assemble.py, on site/.
import build,csv,glob,json,os,pickle,re,statistics as st
S=os.path.abspath(build.HERE+'/../../site');BL={34506,34507,34508,34509};ID='1362'
in_=lambda k:str(k).split('-')[0].isdigit() and int(str(k).split('-')[0]) in BL
import duckdb,struct
q=duckdb.sql(f"select gushNum,parcelNum,subParcelNum,strftime(dealDate,'%Y-%m-%d'),dealAmount,streetNameHeb,streetNameEng,houseNum,floorNo,assetArea,assetRoomNum,propertyTypeDescription,dealNatureDescription,neighborhood,hex(geometry::BLOB) from '{build.GMF}' where gushNum in (34506,34507,34508,34509) and dealAmount>0 and dealDate<='{build.TO}'").fetchall()
G=[(*r[:14],*struct.unpack_from('<dd',bytes.fromhex(r[14]),14)) for r in q]
T=[]
for p in glob.glob(build.TAX+'/*.csv'): T+=[x[2] for x in build.load_tax(os.path.basename(p)[:-4]) if x[2][0] in BL]
_,C,SE,res=build.city((int(ID),G,T));print(C);assert len(res)==1
it=res[0];R=[list(r) for r in it['rows']];day=lambda d:build.dt.date(d//10000,d//100%100,d%100);par=lambda r:r[7].rsplit('-',1)[0]
# shares sold on one day that add up to a whole home are one sale at the full price
SH=build.collections.defaultdict(list)
for g,c,s,d,am,nn,po,yb,m,rm in T:
    if 0<po<.97: SH[(f'{g}-{c}',int(d.replace('-','')))].append((am,po))
for (k,d),v in SH.items():
    if len(v)>1 and .97<=sum(x[1] for x in v)<=1.03:
        w=[r for r in R if par(r)==k and abs((day(r[0])-day(d)).days)<2 and any(abs(r[5]-x[0])<2000 for x in v)]
        if w: w[0][5]=int(sum(x[0] for x in v));w[0][8]='';w[0][9]=0;R=[r for r in R if r is w[0] or r not in w]
# the same sale listed a day later by the tax file, with another size: keep the tax record. Each tax record stands for one sale.
used=set();keep=[]
for r in R:
    z=next((i for i,q in enumerate(R) if i not in used and q[14] and not r[14] and par(q)==par(r) and abs(q[5]-r[5])<=1000 and abs((day(q[0])-day(r[0])).days)<=1),None)
    if z is None: keep.append(r)
    else: used.add(z)
print('listed twice, merged',len(R)-len(keep));R=keep
for r in R:
    if r[4]==1: r[4]=0  # 1 m2 means that the size was not filled in
q=st.median(r[5]/r[4] for r in R if r[6] and r[4]>=20)
for r in R:
    if r[6] and r[4]>=20 and r[5]/r[4]<.4*q: r[6]=0;r[8]='Price per sqm looks off'
it['rows']=[tuple(r) for r in R];it['n']=n=len(R);jw=lambda p,d:json.dump(d,open(p,'w'),ensure_ascii=False,separators=(',',':'))
jw(f'{S}/il/eden.json',build.pack([{**it,'SE':SE,'key':ID+'/1'}]))
P=json.load(open(S+'/places.json'));gone={}
P['cities']=[c for c in P['cities'] if c[0]!=ID]
def drop(cid,hid,k):
    c=next(c for c in P['cities'] if c[0]==cid);h=next(h for h in c[4] if h[0]==hid);h[3]-=k;c[3]-=k
for p in glob.glob(S+'/il/*.json'):
    if p.endswith('/eden.json'): continue
    d=json.load(open(p));ch=0
    for key,h in d['h'].items():
        a=len(h['rows']);h['rows']=[r for r in h['rows'] if not in_(r[8])];k=a-len(h['rows'])
        if k: ch=1;gone[key]=k;drop(*key.split('/'),k)
    if ch: jw(p,d)
p=S+'/sales-other.json';d=json.load(open(p));a=d['rows'];d['rows']=[r for r in a if not in_(r[8])];k=len(a)-len(d['rows'])
if k: gone['beit-shemesh/other']=k;drop('beit-shemesh','other',k);jw(p,d)
nm=['Givot Eden','גבעות עדן'];P['cities'].append([ID,*nm,n,[['1',*nm,n,'eden',it['m4'],1]],1,1]);P['cities'].sort(key=lambda c:-c[3]);jw(S+'/places.json',P)
H={'Apartment','Residential (unspecified)','Cottage (semi-detached)','Cottage (single-family)','Garden apartment','Detached house','Penthouse','Cottage (terraced)'};o=[]
for k in(3,4,5,0):
    v=[(r[0],r[5]) for r in it['rows'] if r[2] in H and r[6] in(1,3) and not r[8] and (r[3]==k if k else 1)];o.append(next(([int(round(st.median(w),-4)),y] for y,m in((2025,8),(2023,8),(2020,5)) for w in[[p for d,p in v if d>=y*10000]] if len(w)>=m),0))
p=S+'/prices.json';d=json.load(open(p));d[ID]=[31.6606,35.0157,o,{}];jw(p,d)
p=S+'/ad/names.json';d=json.load(open(p));x=next(t for t in d['t'] if t[0]==ID);x[2]=nm[0];x[5]=n;jw(p,d)
print('sales',n,'moved from',gone,'prices',o)
for r in it['rows']: print(r)
