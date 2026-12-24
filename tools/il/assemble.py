# Packs the results into il/*.json and places.json
import pickle,json,os,glob,shutil,collections,statistics as st
from build import *
from pyproj import Transformer
AX=os.environ.get('AUX',os.path.dirname(os.path.abspath(__file__))+'/aux');SITE=os.environ.get('SITE',os.path.dirname(os.path.abspath(__file__))+'/../../site')
_l={str(x['סמל_ישוב']).strip():x['שם_ישוב_לועזי'].strip() for x in json.load(open(AX+'/loc.json'))['result']['records']}
MID={};_t=Transformer.from_crs(2039,4326,always_xy=True)
for x in json.load(open(AX+'/mid.json'))['result']['records']:
    if x['אורדינטה מזרחית'][:1].isdigit(): MID[x['סמל ישוב'].strip()]=_t.transform(float(x['אורדינטה מזרחית']),float(x['אורדינטה צפונית']))[::-1]
_pc=json.load(open(SITE+'/places.json'))['cities'];KEEP={c[0]:{h[2]:(h[0],h[4]) for h in c[4]} for c in _pc}  # neighborhood numbers and file names stay as they are
OLD={c[0]:c[1] for c in _pc}  # names already on the site stay as they are
ODD={'1187':'Ir Ovot','1702':'','3416':'Tira (area)','1762':'Ad Halom','3304':'Hizma','1729':'Hevel Modi\'in Industrial Park','1772':'Dead Sea Hotels','1709':'Dalton Industrial Park','1755':'Re\'em Industrial Area','1740':"Giv'at Haviva",'1763':'Sapirim Industrial Park','1746':'Airport City','1711':'Tzemah Industrial Area','1719':"Beit She'an Valley Industrial Area",'1705':"Koah Center",'2039':"Kiryat Ye'arim (institution)",'188':"Ashdot Ya'akov (Meuhad)",'173':"Giv'at Haim (Meuhad)",'89':'Ein Harod (Ihud)','97':'Merhavya (moshav)','497':'Tayibe (in the valley)','547':"Tamra (Jezreel)",'1130':"Zar'it",'1084':'Ben Shemen (youth village)','1346':'Tarabin as-Sani','1102':'Tzukei Yam','2016':'Revaya','540':'Rehaniya','512':'Kafr Misr','1059':'Kuseife','1248':'Aramsha','1246':'Aramsha','1348':'Bir Hadaj','4002':'Eliad','587':'Klahim'}
BYHE={'סנסנה':'Sansana','בית להיה':'Beit Lahia','תפרח':'Tifrah'}
def latin(sid,he):
    """English name of a small place from the official Latin spelling, in the everyday form (KEFAR HAYYIM -> Kfar Haim)"""
    v=_l.get(str(sid),'')
    if not v: return ''
    v=v.replace('(',' (').replace('  ',' ')
    if 'צ' in he and 'ז' not in he: v=v.replace('ZZ','Z').replace('Z','TZ')
    W={'KEFAR':'Kfar','BET':'Beit','EN':'Ein','BENE':'Bnei','GANNE':'Ganei','SEDE':'Sde','TALME':'Talmei','NEWE':'Neve','NEVE':'Neve','AVNE':'Avnei','HAYYIM':'Haim','KARME':'Karmei','KEREM':'Kerem','MA\'ALE':"Ma'ale",'HASIDIM':'Hasidim','GE\'ULE':"Ge'ulei",'SEDOT':'Sdot'}
    o=[]
    for w in v.split(' '):
        p='(' if w.startswith('(') else '';w=w.strip('(')
        o.append(p+(W.get(w) or w.replace('Q','K').replace('W','V').replace('YY','Y').capitalize()))
    return ' '.join(o)
RES,SEN,NM,EG=pickle.load(open(HERE+'/res.pkl','rb'));shutil.rmtree(OUT,ignore_errors=True);os.makedirs(OUT+'/il')
def heb(sid): return re.sub(r'\s+',' ',NM[sid].most_common(1)[0][0].replace('""','"').replace(' -','-')).strip()
# --- rough prices for the country map: middle second-hand price of 3, 4 and 5 rooms, and of homes of any size
HOME={'Apartment','Residential (unspecified)','Cottage (semi-detached)','Cottage (single-family)','Garden apartment','Detached house','Penthouse','Cottage (terraced)','Vacation apartment','Moshav farm'}
def mids(rows):
    o=[]
    for k in(3,4,5,0):
        v=[(r[0],r[5]) for r in rows if r[2] in HOME and r[6] in(1,3) and not r[8] and r[5]>0 and (r[3]==k if k else 1)];a=0
        for y,m in((2025,8),(2023,8),(2020,5)):
            w=[p for d,p in v if d>=y*10000]
            if len(w)>=m: a=[int(round(st.median(w),-4)),y];break
        o.append(a)
    return o
def mid_of(pts):
    return [round(st.median(p[2] for p in pts),4),round(st.median(p[3] for p in pts),4)] if len(pts)>2 else None
PR={};OLDY={};FIX=collections.defaultdict(list)
cities=[];small=[];size=0;nf=0;MAXR=6000
def write(name,items):
    global size,nf
    p=f'{OUT}/il/{name}.json';json.dump(pack(items),open(p,'w'),ensure_ascii=False,separators=(',',':'));size+=os.path.getsize(p);nf+=1
for sid,res in sorted(RES.items(),key=lambda kv:-sum(h['n'] for h in kv[1])):
    n=sum(h['n'] for h in res)
    if sid not in NM: continue
    he=heb(sid);nm=NM[sid].most_common(1)[0][0];e=OLD.get(str(sid)) or BYHE.get(he) or ODD.get(str(sid)) or CITY.get(sid) or (not EG.get((sid,nm)) and latin(sid,he)) or town(fix(EG.get((sid,nm)) or next((v for (a,b),v in EG.items() if a==sid),None) or en(he)).replace('QAZIR','Katzir').replace('Ganne ','Ganei ').replace('Zur ','Tzur ').replace('Ziyyon','Zion'))
    hoods=[];items=[]
    for i,h in enumerate(sorted(res,key=lambda h:(h['h']=='-',-h['n']))):
        w=1 if h['h']=='*' else 2 if h['h']=='-' else 0
        if w==2 and h['n']<5: continue
        H=[str(i+1),e if w==1 else 'Other parts of '+e if w==2 else en(h['h']),he if w==1 else 'חלקים אחרים של '+he if w==2 else hk(h['h']).split(' - תכנון בעתיד')[0],h['n'],'',h['m4']]+([w] if w else [])
        hoods.append(H);items.append({**h,'SE':SEN[sid],'H':H})
    kp=KEEP.get(str(sid),{});nx=1+max([int(v[0]) for v in kp.values()]+[0])
    for H,it in zip(hoods,items):
        if kp: H[0],H[4]=kp[H[2]] if H[2] in kp else (str(nx),'')
        nx+=kp!={} and H[2] not in kp;it['key']=f'{sid}/{H[0]}'
    if kp: order=sorted(range(len(hoods)),key=lambda i:int(hoods[i][0]));hoods=[hoods[i] for i in order];items=[items[i] for i in order]
    dup=collections.Counter(H[1] for H in hoods)
    for H in hoods:
        if dup[H[1]]>1 and H[2]: H[1]+=f' ({H[2]})'
    if kp and all(H[4] for H in hoods):
        for it in items: FIX[it['H'][4]].append(it)
    elif n<2500: small.append((sid,n,items))
    else:
        bins=[];
        for it in items:
            b=next((b for b in bins if b[0]+it['n']<=MAXR),None)
            if not b: b=[0,[]];bins.append(b)
            b[0]+=it['n'];b[1].append(it)
        for j,(c,v) in enumerate(bins):
            f_=f'{sid}-{j+1}'
            for it in v: it['H'][4]=f_
            write(f_,v)
    OLDY[str(sid)]=int(min(r[0] for h in res for r in h['rows'])<20150101)
    cities.append([str(sid),e,he,sum(H[3] for H in hoods),hoods])
    pts=[p for h in res for p in h['pts']];c=mid_of(pts) or [round(x,4) for x in MID.get(str(sid),())]
    if c: PR[str(sid)]=[*c,mids([r for h in res for r in h['rows']]),{it['H'][0]:[*mid_of(it['pts']),mids(it['rows'])] for it in items if len(hoods)>1 and it['h'] not in('*','-') and mid_of(it['pts'])}]
for f_,v in FIX.items(): write(f_,v)
b=[0,[]];k=1+max([int(f_[1:]) for f_ in FIX if re.fullmatch(r's\d+',f_)]+[0])
for sid,n,items in small:
    if b[0]+n>MAXR and b[1]: write(f's{k}',b[1]);k+=1;b=[0,[]]
    for it in items: it['H'][4]=f's{k}'
    b[0]+=n;b[1]+=items
if b[1]: write(f's{k}',b[1])
bs=[];BH={};allr=[];allp=[]
for p in sorted(glob.glob(SITE+'/sales-*.json')):
    R=json.load(open(p))['rows'];q=[(r[0],0,'Apartment' if r[7] in(1,3) else '',r[4],0,r[6],r[7],0,'') for r in R];allr+=q;v=[r[6] for r in R if r[7] in(1,3) and r[4]==4 and r[0]>=20250101];h=os.path.basename(p)[6:-5];bs.append([h,'','',sum(r[0]>=20150101 for r in R),'',int(st.median(v)) if len(v)>=8 and h!='other' else 0])
for h in [b[0] for b in bs]:
    f1=SITE+('/buildings.json' if h=='alef' else f'/map-{h}.json')
    if h=='other' or not os.path.exists(f1): continue
    P=[(0,0,b['lat'],b['lon']) for b in json.load(open(f1))['buildings']];allp+=P
    R=json.load(open(SITE+f'/sales-{h}.json'))['rows'];BH[h]=[*mid_of(P),mids([(r[0],0,'Apartment' if r[7] in(1,3) else '',r[4],0,r[6],r[7],0,'') for r in R])]
PR['beit-shemesh']=[*mid_of(allp),mids(allr),BH]
cities.append(['beit-shemesh','Beit Shemesh','בית שמש',sum(x[3] for x in bs),bs]);cities.sort(key=lambda c:-c[3])
DI=json.load(open(os.path.dirname(os.path.abspath(__file__))+'/dist.json'))  # district (1-6) from tools/rents/build.py, for the rent averages
for c in cities: c+=[DI.get(c[0],0)]+([1] if OLDY.get(c[0]) else [])
json.dump({'_about':'Every town in the site. For each: id, English name, Hebrew name, number of sales, and its neighborhoods (id, English, Hebrew, sales, file under il/, typical 4-room second-hand price since January 2025 or 0, 1 = the whole town / 2 = sales with no known neighborhood), its district, and 1 if its sales go back to 1998 instead of 2015. Sources: GovMap sales list and the Israel Tax Authority list, both from the open archive over.org.il.','cities':cities},open(OUT+'/places.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(PR,open(OUT+'/prices.json','w'),ensure_ascii=False,separators=(',',':'))
print('towns',len(cities),'neighborhoods',sum(len(c[4]) for c in cities),'sales',sum(c[3] for c in cities),'files',nf,'MB',round(size/1e6,1),'largest KB',max(os.path.getsize(p) for p in glob.glob(OUT+'/il/*'))//1000,'places KB',os.path.getsize(OUT+'/places.json')//1000)
if __name__=='__main__':
    for c in cities[:9]: print(c[1],c[3],[(h[1],h[3],h[5]) for h in c[4][:6]])
    dn=collections.Counter(c[1] for c in cities);print('same English name',[k for k,v in dn.items() if v>1][:30]);print([c[1] for c in cities[60:220]])
